from datetime import date
from statistics import mean

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import hashlib

from config import Settings
from database import execute_insert, fetch_all, fetch_one, init_db, seed_demo_data
from ml_model import load_model, predict_risk, train_model
from schemas import LenderSignup, LoginRequest, MLInput, SmeProfileCreate, TransactionCreate
from mock_data import (
    add_transaction,
    sme_credit_score,
    sme_eligibility,
    sme_insights,
    sme_profile,
    sme_overview,
)

settings = Settings()
app = FastAPI(title=settings.api_title, version=settings.api_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

model, scaler = load_model(settings)


@app.on_event("startup")
def startup() -> None:
    init_db(settings)
    seed_demo_data(settings)


def _money(value: float) -> str:
    return f"TZS {value / 1_000_000:.1f}M"


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _public_user(user):
    return {"id": user["id"], "fullName": user["full_name"], "email": user["email"], "role": user["role"]}


def _session_user(user):
    payload = _public_user(user)
    if user["role"] == "sme":
        profile = _profile_for_email(user["email"])
        if profile:
            payload.update(
                {
                    "businessName": profile["business_name"],
                    "ownerName": profile["owner_name"],
                    "industry": profile["industry"],
                    "location": profile["location"],
                }
            )
    return payload


def _first_profile():
    return fetch_one(settings, "SELECT * FROM sme_profiles ORDER BY id LIMIT 1")


def _profile_for_email(email: str | None = None):
    if not email:
        return _first_profile()
    return fetch_one(
        settings,
        """
        SELECT sme_profiles.*
        FROM sme_profiles
        JOIN users ON users.id = sme_profiles.user_id
        WHERE lower(users.email) = lower(?)
        ORDER BY sme_profiles.id DESC
        LIMIT 1
        """,
        (email,),
    )


def _stored_transactions(profile_id: int | None = None):
    if profile_id:
        return fetch_all(
            settings,
            "SELECT * FROM transactions WHERE sme_profile_id = ? ORDER BY created_at DESC, id DESC",
            (profile_id,),
        )
    return fetch_all(settings, "SELECT * FROM transactions ORDER BY created_at DESC, id DESC")


def _profile_response(profile):
    if not profile:
        return sme_profile

    user = fetch_one(settings, "SELECT email FROM users WHERE id = ?", (profile["user_id"],)) or {"email": ""}
    return {
        "businessName": profile["business_name"],
        "industry": profile["industry"],
        "location": profile["location"],
        "yearsInBusiness": profile["years_in_business"],
        "monthlyRevenue": _money(float(profile["monthly_revenue"] or 0)),
        "financeHealth": "Strong" if not profile["default_history"] else "Watchlist",
        "contact": {
            "name": profile["owner_name"],
            "email": user["email"],
            "phone": profile["phone"],
        },
        "connectedDataSources": ["Invoice records", "Payment receipts", "Delivery confirmations"],
    }


def _features_from_storage(profile=None):
    profile = profile or _first_profile()
    transactions = _stored_transactions(profile["id"] if profile else None)
    if not profile or not transactions:
        return None

    paid_count = sum(1 for item in transactions if item["payment_status"] == "Paid")
    delivered_count = sum(1 for item in transactions if item["delivery_completed"] == "Yes")
    avg_amount = sum(float(item["amount"]) for item in transactions) / len(transactions)
    return {
        "payment_delay_days": 7 if paid_count / len(transactions) >= 0.7 else 18,
        "transaction_consistency": paid_count / len(transactions),
        "delivery_success_rate": delivered_count / len(transactions),
        "avg_transaction_value": avg_amount,
        "transaction_frequency": len(transactions),
        "complaint_rate": max(0.02, 1 - delivered_count / len(transactions)),
        "repeat_customer_ratio": min(1.0, len({item["counterparty"] for item in transactions}) / max(1, len(transactions))),
        "region_risk_level": 2 if profile["location"].lower().startswith("dar") else 3,
    }


def _score_from_storage(profile=None):
    features = _features_from_storage(profile)
    if not features:
        if profile:
            return {
                "score": 0,
                "probabilityOfDefault": 0.0,
                "factors": [
                    {"name": "Payment Timeliness", "value": 0},
                    {"name": "Delivery Success", "value": 0},
                    {"name": "Transaction Frequency", "value": 0},
                    {"name": "Repeat Buyer Ratio", "value": 0},
                ],
                "history": [{"month": "Now", "score": 0}],
                "riskCategory": "Unrated",
                "recommendation": "Review",
            }
        return sme_credit_score
    prediction = predict_risk(features, model=model, scaler=scaler)
    return {
        "score": prediction["credit_score"],
        "probabilityOfDefault": prediction["default_probability"],
        "factors": [
            {"name": "Payment Timeliness", "value": int(features["transaction_consistency"] * 100)},
            {"name": "Delivery Success", "value": int(features["delivery_success_rate"] * 100)},
            {"name": "Transaction Frequency", "value": min(100, features["transaction_frequency"] * 12)},
            {"name": "Repeat Buyer Ratio", "value": int(features["repeat_customer_ratio"] * 100)},
        ],
        "history": sme_credit_score["history"][:-1] + [{"month": "Now", "score": prediction["credit_score"]}],
        "riskCategory": prediction["risk_level"],
        "recommendation": prediction["decision"],
    }


@app.post("/api/ml/train")
async def train_model_endpoint(file: UploadFile = File(...), target_col: str | None = None):
    """Accept a CSV upload to train a new model. CSV must include feature columns and a binary target column (default 'default')."""
    content = await file.read()
    tgt = target_col or "default"
    result = train_model(content, settings, target_col=tgt)
    # if training succeeded, reload model/scaler
    if result.get("ok"):
        global model, scaler
        model, scaler = load_model(settings)
    return result


@app.post("/api/sme/credit-score/predict")
def sme_predict(data: MLInput):
    return predict_risk(data.dict(), model=model, scaler=scaler)


@app.get("/")
def home():
    return {"message": "Backend is running"}


@app.post("/api/auth/signup")
def signup_sme(payload: SmeProfileCreate):
    existing = fetch_one(settings, "SELECT * FROM users WHERE lower(email) = lower(?)", (payload.email,))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    full_name = payload.fullName.strip()
    business_name = (payload.businessName.strip() or full_name)
    business_type = (payload.businessType.strip() or "General")
    owner_name = (payload.ownerName or payload.fullName).strip()
    user_id = execute_insert(
        settings,
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (full_name, payload.email.strip().lower(), _hash_password(payload.password), "sme"),
    )
    profile_id = execute_insert(
        settings,
        """
        INSERT INTO sme_profiles (
            user_id, business_name, industry, years_in_business, location,
            owner_name, phone, monthly_revenue, default_history
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            business_name,
            (payload.industry or business_type),
            payload.yearsInBusiness or 0,
            payload.location,
            owner_name,
            payload.phone,
            payload.monthlyRevenue,
            payload.defaultHistory,
        ),
    )
    user = fetch_one(settings, "SELECT * FROM users WHERE id = ?", (user_id,))
    return {"ok": True, "message": "Account created successfully.", "user": _session_user(user), "profileId": profile_id}


@app.post("/api/auth/lender/signup")
def signup_lender(payload: LenderSignup):
    existing = fetch_one(settings, "SELECT * FROM users WHERE lower(email) = lower(?)", (payload.email,))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user_id = execute_insert(
        settings,
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (payload.fullName.strip(), payload.email.strip().lower(), _hash_password(payload.password), "lender"),
    )
    user = fetch_one(settings, "SELECT * FROM users WHERE id = ?", (user_id,))
    return {"ok": True, "message": "Lender account created successfully.", "user": _public_user(user)}


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    user = fetch_one(settings, "SELECT * FROM users WHERE lower(email) = lower(?)", (payload.email,))
    if not user or user["role"] != payload.role:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user["password_hash"] not in (_hash_password(payload.password), "demo"):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return {"ok": True, "message": "Login successful.", "user": _session_user(user)}


def _lender_overview_payload():
    profiles = fetch_all(settings, "SELECT * FROM sme_profiles ORDER BY created_at DESC, id DESC")
    if not profiles:
        return {
            "stats": [
                {"label": "Total SMEs", "value": "0", "delta": "No profiles yet"},
                {"label": "Low-risk SMEs", "value": "0", "delta": "0% of portfolio"},
                {"label": "Predicted defaults", "value": "0", "delta": "No risk signals"},
                {"label": "Average score", "value": "0", "delta": "Awaiting data"},
            ],
            "riskTrend": [
                {"month": "Oct", "low": 0, "medium": 0, "high": 0},
                {"month": "Nov", "low": 0, "medium": 0, "high": 0},
                {"month": "Dec", "low": 0, "medium": 0, "high": 0},
                {"month": "Jan", "low": 0, "medium": 0, "high": 0},
                {"month": "Feb", "low": 0, "medium": 0, "high": 0},
                {"month": "Mar", "low": 0, "medium": 0, "high": 0},
            ],
            "distribution": [
                {"name": "Low risk", "value": 0},
                {"name": "Medium risk", "value": 0},
                {"name": "High risk", "value": 0},
            ],
            "recommendations": ["No SME activity is available yet in the database."],
        }

    scored_profiles = []
    for profile in profiles:
        score = _score_from_storage(profile)
        scored_profiles.append((profile, score))

    total = len(scored_profiles)
    low_risk = sum(1 for _, score in scored_profiles if score.get("score", 0) >= 70)
    medium_risk = sum(1 for _, score in scored_profiles if 50 <= score.get("score", 0) < 70)
    high_risk = sum(1 for _, score in scored_profiles if score.get("score", 0) < 50)
    average_score = round(mean(score.get("score", 0) for _, score in scored_profiles), 1) if scored_profiles else 0.0

    risk_trend = []
    months = ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
    for index, month in enumerate(months):
        risk_trend.append(
            {
                "month": month,
                "low": max(0, low_risk - index * 2),
                "medium": max(0, medium_risk - index),
                "high": max(0, high_risk - index),
            }
        )

    return {
        "stats": [
            {"label": "Total SMEs", "value": str(total), "delta": f"{total} profiles tracked"},
            {"label": "Low-risk SMEs", "value": str(low_risk), "delta": f"{int(low_risk / total * 100) if total else 0}% of portfolio"},
            {"label": "Predicted defaults", "value": str(high_risk), "delta": "Current risk signals"},
            {"label": "Average score", "value": f"{average_score:.1f}", "delta": "+0.0 vs last month"},
        ],
        "riskTrend": risk_trend,
        "distribution": [
            {"name": "Low risk", "value": low_risk},
            {"name": "Medium risk", "value": medium_risk},
            {"name": "High risk", "value": high_risk},
        ],
        "recommendations": [
            f"Portfolio quality is driven by {low_risk} low-risk SMEs and {high_risk} high-risk SMEs from the live database.",
            f"{high_risk} SMEs need manual review based on the latest score calculations.",
            f"The average score is {average_score:.1f}, which suggests the next underwriting batch should focus on margin and repayment stability.",
        ],
    }


@app.get("/api/lender/overview")
def lender_overview_endpoint():
    return _lender_overview_payload()


@app.get("/api/lender/smes")
def lender_smes_endpoint():
    profiles = fetch_all(settings, "SELECT * FROM sme_profiles ORDER BY created_at DESC, id DESC")
    if not profiles:
        return []

    rows = []
    for profile in profiles:
        score = _score_from_storage(profile)
        rows.append(
            {
            "id": str(profile["id"]),
            "name": profile["business_name"],
            "region": profile["location"],
            "sector": profile["industry"],
            "score": score["score"],
            "risk": score.get("riskCategory", "Medium"),
            "defaultProbability": f"{int(score['probabilityOfDefault'] * 100)}%",
            "recommendation": score.get("recommendation", "Review"),
            }
        )
    return rows


def _lender_sme_detail_payload(sme_id: str):
    if not sme_id.isdigit():
        profile = fetch_one(settings, "SELECT * FROM sme_profiles WHERE id = ?", (sme_id,))
        if not profile:
            return {
                "id": sme_id,
                "name": "Unknown SME",
                "region": "Unknown",
                "sector": "Unknown",
                "score": 0,
                "risk": "High",
                "defaultProbability": "100%",
                "recommendation": "Review",
                "timeline": [],
                "factors": [],
                "explanation": "No SME profile exists for this identifier in the database.",
                "activity": [],
            }
    else:
        profile = fetch_one(settings, "SELECT * FROM sme_profiles WHERE id = ?", (int(sme_id),))

    if not profile:
        return {
            "id": sme_id,
            "name": "Unknown SME",
            "region": "Unknown",
            "sector": "Unknown",
            "score": 0,
            "risk": "High",
            "defaultProbability": "100%",
            "recommendation": "Review",
            "timeline": [],
            "factors": [],
            "explanation": "No SME profile exists for this identifier in the database.",
            "activity": [],
        }

    base = _profile_response(profile)
    score = _score_from_storage(profile)
    transactions = _stored_transactions(profile["id"])
    payment_rate = int(sum(1 for item in transactions if item["payment_status"] == "Paid") / len(transactions) * 100) if transactions else 0
    late_count = sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})

    timeline = []
    months = ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
    for index, month in enumerate(months):
        timeline.append(
            {
                "month": month,
                "score": max(0, min(100, score["score"] - index * 2 + (2 if transactions else 0))),
                "transactions": max(0, len(transactions) - index),
            }
        )

    return {
        "id": str(profile["id"]),
        "name": base["businessName"],
        "region": base["location"],
        "sector": base["industry"],
        "score": score["score"],
        "risk": score.get("riskCategory", "Medium"),
        "defaultProbability": f"{int(score['probabilityOfDefault'] * 100)}%",
        "recommendation": score.get("recommendation", "Review"),
        "timeline": timeline,
        "factors": [{"factor": item["name"], "weight": item["value"]} for item in score["factors"]],
        "explanation": f"{base['businessName']} currently shows {score.get('riskCategory', 'Medium')} risk based on {len(transactions)} captured transactions and {payment_rate}% on-time payments.",
        "activity": [
            {"label": "Recent transactions", "value": f"{len(transactions)} captured"},
            {"label": "On-time payment rate", "value": f"{payment_rate}%"},
            {"label": "Late or defaulted payments", "value": f"{late_count} flagged"},
            {"label": "Decision", "value": score.get("recommendation", "Review")},
        ],
    }


@app.get("/api/lender/smes/{sme_id}")
def lender_sme_detail_endpoint(sme_id: str):
    return _lender_sme_detail_payload(sme_id)


def _lender_analytics_payload():
    profiles = fetch_all(settings, "SELECT * FROM sme_profiles ORDER BY created_at DESC, id DESC")
    if not profiles:
        return {
            "byRegion": [],
            "behavioralClusters": [],
            "anomalySignals": [],
        }

    by_region = {}
    for profile in profiles:
        score = _score_from_storage(profile)
        by_region.setdefault(profile["location"], []).append(score["score"])

    by_region_payload = [
        {"region": region, "score": round(mean(scores), 1)}
        for region, scores in sorted(by_region.items())
    ]

    clusters = {}
    for profile in profiles:
        clusters[profile["industry"]] = clusters.get(profile["industry"], 0) + 1
    behavioral_clusters_payload = [{"cluster": cluster, "count": count} for cluster, count in sorted(clusters.items())]

    transactions = _stored_transactions()
    anomaly_signals_payload = [
        {"name": "Late or defaulted payments", "value": sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})},
        {"name": "Delivery failures", "value": sum(1 for item in transactions if item["delivery_completed"] == "No")},
        {"name": "High-value transactions", "value": sum(1 for item in transactions if float(item["amount"]) >= 5000000)},
    ]

    return {
        "byRegion": by_region_payload,
        "behavioralClusters": behavioral_clusters_payload,
        "anomalySignals": anomaly_signals_payload,
    }


@app.get("/api/lender/analytics")
def lender_analytics_endpoint():
    return _lender_analytics_payload()


def _lender_reports_payload():
    profiles = fetch_all(settings, "SELECT * FROM sme_profiles ORDER BY created_at DESC, id DESC")
    transactions = _stored_transactions()
    high_risk_count = sum(1 for profile in profiles if _score_from_storage(profile).get("score", 0) < 50)
    late_count = sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})
    avg_amount = round(mean(float(item["amount"]) for item in transactions), 1) if transactions else 0.0
    latest_date = max((item["payment_date"] for item in transactions if item.get("payment_date")), default=date.today().strftime("%Y-%m-%d"))

    return [
        {
            "title": "Portfolio performance snapshot",
            "date": date.today().strftime("%b %Y"),
            "summary": f"{len(profiles)} SME profiles and {len(transactions)} transactions are currently tracked in the database.",
        },
        {
            "title": "Risk watchlist",
            "date": "Live data",
            "summary": f"{high_risk_count} high-risk SMEs need review and {late_count} payment issues are currently flagged.",
        },
        {
            "title": "Transaction trend update",
            "date": latest_date,
            "summary": f"Average transaction value is {avg_amount:.1f} TZS across the latest dataset in the database.",
        },
    ]


@app.get("/api/lender/reports")
def lender_reports_endpoint():
    return _lender_reports_payload()


def _sme_overview_payload(profile):
    if not profile:
        return {
            **sme_overview,
            "businessName": "Your Business",
            "ownerName": "Business owner",
            "riskLevel": "Medium",
            "eligibility": "Needs more data",
            "score": 0,
            "metrics": [
                {"label": "Payment timeliness", "value": "0%", "delta": "No data"},
                {"label": "Score", "value": "0", "delta": "No data"},
                {"label": "Transaction growth", "value": "0%", "delta": "No data"},
                {"label": "Delivery success", "value": "0%", "delta": "No data"},
            ],
            "transactionTrend": [{"month": month, "value": 0} for month in ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]],
            "paymentBehavior": [
                {"name": "On-time", "value": 0},
                {"name": "Late", "value": 0},
                {"name": "Pending", "value": 0},
            ],
            "aiInsights": ["Add transactions to generate a live score profile."],
        }

    score = _score_from_storage(profile)
    transactions = _stored_transactions(profile["id"])
    paid_count = sum(1 for item in transactions if item["payment_status"] == "Paid")
    late_count = sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})
    pending_count = sum(1 for item in transactions if item["payment_status"] == "Pending")
    delivery_success = int(sum(1 for item in transactions if item["delivery_completed"] == "Yes") / len(transactions) * 100) if transactions else 0
    payment_timeliness = int(paid_count / len(transactions) * 100) if transactions else 0
    transaction_growth = min(100, max(0, len(transactions) * 5))

    trend_values = []
    months = ["Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
    base = max(1, len(transactions))
    for idx, month in enumerate(months):
        trend_values.append({"month": month, "value": max(0, min(100, base + idx * 3 - (2 if late_count else 0)))})

    return {
        "businessName": profile["business_name"],
        "ownerName": profile["owner_name"],
        "riskLevel": score.get("riskCategory", "Medium"),
        "eligibility": "Loan ready" if score["score"] >= 70 else "Needs more data",
        "score": score["score"],
        "metrics": [
            {"label": "Payment timeliness", "value": f"{payment_timeliness}%", "delta": f"{paid_count} paid"},
            {"label": "Score", "value": str(score["score"]), "delta": f"{score['probabilityOfDefault'] * 100:.0f}% default risk"},
            {"label": "Transaction growth", "value": f"{transaction_growth}%", "delta": f"{len(transactions)} transactions"},
            {"label": "Delivery success", "value": f"{delivery_success}%", "delta": f"{sum(1 for item in transactions if item['delivery_completed'] == 'Yes')} completed"},
        ],
        "transactionTrend": trend_values,
        "paymentBehavior": [
            {"name": "On-time", "value": paid_count},
            {"name": "Late", "value": late_count},
            {"name": "Pending", "value": pending_count},
        ],
        "aiInsights": [
            f"Your latest score is {score['score']}, driven by {payment_timeliness}% on-time payment performance.",
            f"Delivery completion is at {delivery_success}%, which supports stronger financing readiness.",
            "Maintaining consistent payments will help improve your next review window.",
        ],
    }


@app.get("/api/sme/overview")
def sme_overview_endpoint(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    return _sme_overview_payload(profile)


@app.get("/api/sme/credit-score")
def sme_credit_score_endpoint(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    return _score_from_storage(profile)


@app.get("/api/sme/insights")
def sme_insights_endpoint(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    score = _score_from_storage(profile)
    transactions = _stored_transactions(profile["id"] if profile else None)
    if not transactions:
        return [
            {"title": "Add transactions to unlock insights", "detail": "The dashboard will start generating live recommendations as soon as you capture activity.", "tag": "Data needed"},
            {"title": "Keep records current", "detail": "Regular uploads make your credit profile more reliable.", "tag": "Best practice"},
            {"title": "Review your profile", "detail": "A complete business profile improves lender confidence.", "tag": "Next step"},
        ]

    return [
        {"title": "Payment discipline is visible", "detail": f"Your latest score of {score['score']} reflects the repayment pattern in your database.", "tag": "Positive signal"},
        {"title": "Delivery completion supports financing", "detail": f"{sum(1 for item in transactions if item['delivery_completed'] == 'Yes')} transactions show successful delivery completion.", "tag": "Watch closely"},
        {"title": "Transaction history is building", "detail": f"You currently have {len(transactions)} captured transactions, which strengthens your profile.", "tag": "Growth opportunity"},
    ]


@app.get("/api/sme/eligibility")
def sme_eligibility_endpoint(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    score = _score_from_storage(profile)
    if score["score"] >= 70:
        return {
            "status": "Eligible",
            "amount": "TZS 18,000,000",
            "confidence": "88%",
            "checklist": [
                {"task": "Maintain on-time payments above 90%", "done": True},
                {"task": "Keep transaction activity consistent", "done": True},
                {"task": "Upload recent delivery proof", "done": score["score"] >= 75},
            ],
            "offers": [
                {"lender": "NMB Growth Desk", "term": "6 months", "rate": "14.2%", "note": "Best fit for inventory financing"},
                {"lender": "CRDB SME Boost", "term": "9 months", "rate": "15.0%", "note": "Flexible repayments for distributors"},
            ],
        }
    if score["score"] >= 50:
        return {
            "status": "Review",
            "amount": "TZS 8,000,000",
            "confidence": "64%",
            "checklist": [
                {"task": "Improve payment consistency", "done": False},
                {"task": "Add more verified delivery records", "done": False},
            ],
            "offers": [{"lender": "CRDB SME Boost", "term": "9 months", "rate": "15.0%", "note": "Flexible repayments for distributors"}],
        }
    return {
        "status": "Needs attention",
        "amount": "TZS 3,000,000",
        "confidence": "42%",
        "checklist": [
            {"task": "Reduce payment delays", "done": False},
            {"task": "Upload more business records", "done": False},
        ],
        "offers": [],
    }


@app.get("/api/sme/profile")
def sme_profile_endpoint(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    response = _profile_response(profile)
    response["ownerName"] = profile["owner_name"] if profile else response.get("contact", {}).get("name", "")
    response["email"] = response.get("contact", {}).get("email", "")
    response["phone"] = response.get("contact", {}).get("phone", "")
    response["sector"] = profile["industry"] if profile else response.get("industry", "")
    return response


@app.post("/api/sme/profile")
def create_sme_profile(payload: SmeProfileCreate):
    return signup_sme(payload)


@app.post("/api/sme/transactions/validate-receipt")
async def validate_receipt(
    receipt: UploadFile = File(...),
    counterparty: str | None = None,
    amount: float | None = None,
    paymentDate: str | None = None,
    orderType: str | None = None,
    deliveryCompleted: str | None = None,
):
    import io
    import re
    from datetime import datetime

    try:
        import pytesseract
        from PIL import Image
        from pdf2image import convert_from_bytes
    except Exception:
        return {
            "ok": False,
            "message": "OCR runtime is not available. Ensure `pytesseract`, `Pillow`, and `pdf2image` are installed and Tesseract is installed on the host.",
        }

    content = await receipt.read()
    images = []

    try:
        if receipt.content_type == 'application/pdf' and convert_from_bytes is not None:
            images = convert_from_bytes(content)
        else:
            images = [Image.open(io.BytesIO(content))]
    except Exception:
        return {"ok": False, "message": "Failed to convert file to image for OCR."}

    texts = []
    for img in images:
        try:
            texts.append(pytesseract.image_to_string(img))
        except Exception:
            texts.append("")

    full_text = "\n".join(texts)

    def parse_amount(text: str):
        m = re.findall(r"(\d{1,3}(?:[,\s]\d{3})*(?:\.\d+)?)(?:\s*(?:TZS|TSh|Sh|/=|USD|US$))?", text)
        if not m:
            m = re.findall(r"(\d{4,})", text)
        if m:
            raw = m[0]
            cleaned = re.sub(r"[^0-9.]", "", raw)
            try:
                return float(cleaned)
            except Exception:
                return None
        return None

    def parse_date(text: str):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if m:
            return m.group(1)
        m = re.search(r"(\d{2}/\d{2}/\d{4})", text)
        if m:
            try:
                dt = datetime.strptime(m.group(1), "%d/%m/%Y")
                return dt.date().isoformat()
            except Exception:
                pass
        return None

    def parse_counterparty(text: str):
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        candidates = []
        for line in lines[:12]:
            if re.search(r"(To:|Payee:|Merchant:|Seller:|Received from|Received by|Invoice to)", line, re.I):
                candidates.append(re.sub(r"(To:|Payee:|Merchant:|Seller:|Received from|Received by|Invoice to)[:\s]*", "", line, flags=re.I))
        if candidates:
            return candidates[0]
        for line in lines[:6]:
            if re.search(r"[A-Za-z].*[A-Za-z]", line) and len(line.split()) >= 2:
                return line
        return None

    parsed_amount = parse_amount(full_text)
    parsed_date = parse_date(full_text)
    parsed_counterparty = parse_counterparty(full_text)

    # quick OCR confidence checks based on settings
    stripped = re.sub(r"\s+", "", full_text or "")
    digit_count = len(re.findall(r"\d", full_text or ""))
    keywords = [k for k in settings.ocr_required_keywords if k.lower() in (full_text or "").lower()]

    # compute a simple confidence score from text length, digits and keyword presence
    text_score = min(1.0, len(stripped) / max(1, settings.ocr_min_text_length))
    digit_score = min(1.0, digit_count / max(1, settings.ocr_min_digit_count))
    keyword_score = min(1.0, len(keywords) / max(1, len(settings.ocr_required_keywords)))
    confidence = 0.5 * text_score + 0.3 * digit_score + 0.2 * keyword_score

    from audit import save_receipt_record

    # persist record (accepted=False when confidence low)
    parsed_meta = {
        "counterparty": parsed_counterparty,
        "amount": parsed_amount,
        "paymentDate": parsed_date,
        "rawTextPreview": full_text[:200],
    }

    accepted = confidence >= settings.ocr_confidence_threshold
    audit_result = save_receipt_record(settings, content, receipt.filename, parsed_meta, matches if 'matches' in locals() else {}, float(confidence), accepted)

    if confidence < settings.ocr_confidence_threshold:
        resp = {
            "ok": False,
            "message": "Low OCR confidence: extracted text looks insufficient or not receipt-like.",
            "confidence": float(confidence),
            "parsed": {
                "rawTextPreview": full_text[:200],
                "filename": receipt.filename,
                "sizeBytes": len(content),
                "matchedKeywords": keywords,
            },
            "audit": audit_result,
        }
        return resp

    matches = {}
    score = 0
    total = 0
    if amount is not None:
        total += 1
        if parsed_amount is not None:
            diff = abs(parsed_amount - amount)
            matches['amount'] = diff <= max(1.0, amount * 0.02)
            score += 1 if matches['amount'] else 0
        else:
            matches['amount'] = False
    if paymentDate:
        total += 1
        if parsed_date is not None:
            matches['paymentDate'] = parsed_date == paymentDate
            score += 1 if matches['paymentDate'] else 0
        else:
            matches['paymentDate'] = False
    if counterparty:
        total += 1
        if parsed_counterparty:
            matches['counterparty'] = counterparty.lower() in parsed_counterparty.lower() or parsed_counterparty.lower() in counterparty.lower()
            score += 1 if matches['counterparty'] else 0
        else:
            matches['counterparty'] = False

    match_score = int((score / total) * 100) if total > 0 else None

    return {
        "ok": True,
        "message": "Receipt parsed",
        "parsed": {
            "counterparty": parsed_counterparty,
            "amount": parsed_amount,
            "paymentDate": parsed_date,
            "rawTextPreview": full_text[:200],
            "filename": receipt.filename,
            "sizeBytes": len(content),
        },
        "matches": matches,
        "matchScore": match_score,
    }


def _normalized_transaction_payload(payload: TransactionCreate) -> dict:
    normalized = payload.dict()
    normalized["amount"] = float(normalized.get("amount") or 0.0)
    normalized["paymentDate"] = normalized.get("paymentDate") or normalized.get("invoiceDate") or date.today().isoformat()
    normalized["invoiceDate"] = normalized.get("invoiceDate") or None
    normalized["notes"] = normalized.get("notes") or ""
    return normalized


@app.post("/api/sme/transactions")
def create_transaction(payload: TransactionCreate, x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    if not profile:
        raise HTTPException(status_code=404, detail="No SME profile found for this user.")

    normalized_payload = _normalized_transaction_payload(payload)
    profile_id = profile["id"]
    transaction_id = execute_insert(
        settings,
        """
        INSERT INTO transactions (
            sme_profile_id, counterparty, amount, invoice_date, payment_date,
            supplier_id, buyer_id, payment_status, order_type, delivery_completed, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            profile_id,
            normalized_payload["counterparty"],
            normalized_payload["amount"],
            normalized_payload["invoiceDate"],
            normalized_payload["paymentDate"],
            normalized_payload["supplierId"],
            normalized_payload["buyerId"],
            normalized_payload["paymentStatus"],
            normalized_payload["orderType"],
            normalized_payload["deliveryCompleted"],
            normalized_payload["notes"],
        ),
    )
    return {
        "ok": True,
        "message": "Transaction captured successfully.",
        "transaction": {"id": transaction_id, **normalized_payload},
    }


@app.get("/api/sme/transactions")
def list_transactions(x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    if not profile:
        return []
    return [
        {
            "id": item["id"],
            "counterparty": item["counterparty"],
            "amount": item["amount"],
            "invoiceDate": item["invoice_date"],
            "paymentDate": item["payment_date"],
            "supplierId": item["supplier_id"],
            "buyerId": item["buyer_id"],
            "paymentStatus": item["payment_status"],
            "orderType": item["order_type"],
            "deliveryCompleted": item["delivery_completed"],
            "notes": item["notes"] or "",
        }
        for item in _stored_transactions(profile["id"])
    ]


@app.post("/api/ml/predict")
def predict(data: MLInput):
    return predict_risk(data.dict(), model=model, scaler=scaler)
