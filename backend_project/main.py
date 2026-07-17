from datetime import date
from statistics import mean, median

from fastapi import FastAPI, File, Header, HTTPException, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
import hashlib

from config import Settings
from database import execute_insert, fetch_all, fetch_one, init_db, seed_demo_data, sqlite_connection
from ml_model import load_model, predict_risk, train_model
from ml.registry.model_loader import model_loader
from ml.pipelines.prediction_pipeline import PredictionPipeline
from schemas import (
    LenderSignup,
    LoginRequest,
    MLInput,
    SmeProfileCreate,
    TransactionCreate,
    TransactionUpdate,
    BorrowingCapacityResponse,
    LoanRecommendationResponse,
)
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

# Load legacy model (keep for backward compatibility)
model, scaler = load_model(settings)

# Initialize new ML infrastructure
prediction_pipeline = PredictionPipeline()
model_loader.load_all_models()


@app.on_event("startup")
def startup() -> None:
    init_db(settings)
    seed_demo_data(settings)


def _money(value: float) -> str:
    return f"TZS {value / 1_000_000:.1f}M"


def _format_currency(value: float) -> str:
    if value >= 1_000_000:
        return f"TZS {value / 1_000_000:.1f}M"
    elif value >= 1_000:
        return f"TZS {value / 1_000:,.0f}K"
    return f"TZS {value:,.0f}"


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


def _compute_median_transaction_value(transactions) -> float:
    """Calculate the median transaction value from a list of transactions."""
    if not transactions:
        return 0.0
    amounts = sorted([float(item["amount"]) for item in transactions])
    return median(amounts)


def _compute_loan_metrics(transactions, profile=None):
    """Calculate borrowing capacity based on median transaction value and other indicators."""
    if not transactions:
        return {
            "recommended_loan": 0,
            "max_borrowing_limit": 0,
            "confidence_score": 0,
            "median_transaction_value": 0,
            "transaction_count": 0,
            "cash_flow": 0,
            "business_turnover": 0,
            "revenue_stability": 0,
            "factors": [],
        }

    amounts = [float(item["amount"]) for item in transactions]
    median_val = median(sorted(amounts))
    total_turnover = sum(amounts)
    tx_count = len(transactions)
    paid_count = sum(1 for item in transactions if item["payment_status"] == "Paid")
    on_time_rate = paid_count / tx_count if tx_count > 0 else 0

    # Calculate revenue stability (coefficient of variation - lower is more stable)
    mean_val = mean(amounts) if amounts else 0
    if mean_val > 0 and len(amounts) > 1:
        variance = sum((x - mean_val) ** 2 for x in amounts) / len(amounts)
        std_dev = variance ** 0.5
        cv = std_dev / mean_val
        revenue_stability = max(0, min(100, (1 - cv) * 100))
    else:
        revenue_stability = 50 if len(amounts) == 1 else 0

    # Estimate monthly cash flow
    monthly_estimate = total_turnover / max(1, tx_count) * 4  # rough monthly estimate

    # Confidence score based on transaction count and consistency
    count_score = min(100, tx_count * 10)  # 10 points per transaction, max 100
    stability_score = revenue_stability
    payment_score = on_time_rate * 100
    confidence_score = (count_score * 0.4 + stability_score * 0.3 + payment_score * 0.3)

    # Recommended loan based on median transaction value
    # A business can typically borrow 1-3x their median transaction value
    # Adjusted by confidence score
    if tx_count <= 3:
        multiplier = 0.8  # low history = conservative
    elif tx_count <= 10:
        multiplier = 1.2
    elif tx_count <= 30:
        multiplier = 1.5
    else:
        multiplier = 2.0

    recommended_loan = median_val * multiplier * (confidence_score / 100)
    max_borrowing_limit = recommended_loan * 1.3  # 30% headroom

    return {
        "recommended_loan": round(recommended_loan, 0),
        "max_borrowing_limit": round(max_borrowing_limit, 0),
        "confidence_score": round(confidence_score, 1),
        "median_transaction_value": round(median_val, 0),
        "transaction_count": tx_count,
        "cash_flow": round(monthly_estimate, 0),
        "business_turnover": round(total_turnover, 0),
        "revenue_stability": round(revenue_stability, 1),
        "factors": [
            {"name": "Transaction Count", "value": min(100, tx_count * 10), "description": f"{tx_count} transactions recorded"},
            {"name": "Revenue Stability", "value": round(revenue_stability, 0), "description": f"{revenue_stability:.1f}% stability score"},
            {"name": "Payment Consistency", "value": round(on_time_rate * 100, 0), "description": f"{on_time_rate*100:.0f}% on-time payments"},
            {"name": "Median Transaction", "value": min(100, median_val / 100000), "description": _format_currency(median_val)},
        ],
    }


def _assess_risk_category(profile, transactions, loan_metrics):
    """Separate risk assessment from loan eligibility.
    
    Risk factors: business age, payment behavior, document verification,
    business stability, transaction consistency, customer diversity, supplier diversity.
    """
    if not profile or not transactions:
        return {
            "risk_category": "High",
            "risk_reason": "Insufficient data to assess risk.",
            "risk_score": 0,
        }

    tx_count = len(transactions)
    amounts = [float(item["amount"]) for item in transactions]
    paid_count = sum(1 for item in transactions if item["payment_status"] == "Paid")
    late_count = sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})
    delivered_count = sum(1 for item in transactions if item["delivery_completed"] == "Yes")
    on_time_rate = paid_count / tx_count if tx_count > 0 else 0
    delivery_rate = delivered_count / tx_count if tx_count > 0 else 0

    # Customer diversity (unique counterparties)
    unique_counterparties = len({item["counterparty"] for item in transactions})
    customer_diversity = min(100, unique_counterparties * 15)

    # Business age (years in business)
    years_in_business = profile.get("years_in_business", 0)
    age_score = min(100, years_in_business * 15)

    # Transaction consistency (variance in amounts)
    if len(amounts) > 1:
        mean_val = mean(amounts)
        variance = sum((x - mean_val) ** 2 for x in amounts) / len(amounts)
        std_dev = variance ** 0.5
        cv = std_dev / mean_val if mean_val > 0 else 1
        consistency_score = max(0, min(100, (1 - min(cv, 2) / 2) * 100))
    else:
        consistency_score = 30 if tx_count == 1 else 0

    # Payment behavior score
    payment_score = on_time_rate * 100

    # Composite risk score (lower = riskier)
    risk_components = {
        "business_age": age_score * 0.15,
        "payment_behavior": payment_score * 0.25,
        "transaction_consistency": consistency_score * 0.15,
        "customer_diversity": customer_diversity * 0.10,
        "delivery_success": delivery_rate * 100 * 0.15,
        "transaction_count": min(100, tx_count * 8) * 0.10,
        "default_history": (100 if not profile.get("default_history") else 30) * 0.10,
    }
    overall_risk_score = sum(risk_components.values())

    if overall_risk_score >= 70:
        risk_category = "Low"
        if tx_count <= 5:
            risk_reason = f"Business shows positive indicators but has only {tx_count} recorded transactions. More history needed for full confidence."
        else:
            risk_reason = f"Business has {tx_count} transactions with {on_time_rate*100:.0f}% on-time payment rate and {delivery_rate*100:.0f}% delivery success."
    elif overall_risk_score >= 45:
        risk_category = "Medium"
        risk_reason = f"Mixed risk signals: {late_count} late payments out of {tx_count} transactions, {unique_counterparties} unique customers."
    else:
        risk_category = "High"
        if tx_count <= 3:
            risk_reason = f"Business has only {tx_count} recorded transactions. Insufficient historical evidence for reliable assessment."
        elif late_count > paid_count:
            risk_reason = f"More late/defaulted payments ({late_count}) than on-time payments ({paid_count}). High default risk."
        else:
            risk_reason = f"Low payment consistency ({on_time_rate*100:.0f}%) and limited business history ({years_in_business} years)."

    return {
        "risk_category": risk_category,
        "risk_reason": risk_reason,
        "risk_score": round(overall_risk_score, 1),
        "risk_factors": [
            {"name": "Business Age", "value": age_score, "detail": f"{years_in_business} years in business"},
            {"name": "Payment Behavior", "value": round(payment_score, 0), "detail": f"{on_time_rate*100:.0f}% on-time payments"},
            {"name": "Transaction Consistency", "value": round(consistency_score, 0), "detail": f"{tx_count} total transactions"},
            {"name": "Customer Diversity", "value": customer_diversity, "detail": f"{unique_counterparties} unique customers"},
            {"name": "Delivery Success", "value": round(delivery_rate * 100, 0), "detail": f"{delivery_rate*100:.0f}% delivery completion"},
        ],
    }


def _features_from_storage(profile=None):
    profile = profile or _first_profile()
    transactions = _stored_transactions(profile["id"] if profile else None)
    if not profile or not transactions:
        return None

    paid_count = sum(1 for item in transactions if item["payment_status"] == "Paid")
    delivered_count = sum(1 for item in transactions if item["delivery_completed"] == "Yes")
    amounts = [float(item["amount"]) for item in transactions]
    avg_amount = mean(amounts) if amounts else 0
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
        transactions = _stored_transactions(profile["id"])
        loan_metrics = _compute_loan_metrics(transactions, profile)
        risk_assessment = _assess_risk_category(profile, transactions, loan_metrics)
        scored_profiles.append((profile, score, loan_metrics, risk_assessment))

    total = len(scored_profiles)
    low_risk = sum(1 for _, _, _, ra in scored_profiles if ra["risk_category"] == "Low")
    medium_risk = sum(1 for _, _, _, ra in scored_profiles if ra["risk_category"] == "Medium")
    high_risk = sum(1 for _, _, _, ra in scored_profiles if ra["risk_category"] == "High")
    average_confidence = round(mean(lm["confidence_score"] for _, _, lm, _ in scored_profiles), 1) if scored_profiles else 0.0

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

    total_loan_value = sum(lm["recommended_loan"] for _, _, lm, _ in scored_profiles)

    return {
        "stats": [
            {"label": "Total SMEs", "value": str(total), "delta": f"{total} profiles tracked"},
            {"label": "Low-risk SMEs", "value": str(low_risk), "delta": f"{int(low_risk / total * 100) if total else 0}% of portfolio"},
            {"label": "Total Lending Capacity", "value": _format_currency(total_loan_value), "delta": "Across all SMEs"},
            {"label": "Avg Confidence", "value": f"{average_confidence:.1f}%", "delta": "Loan recommendation confidence"},
        ],
        "riskTrend": risk_trend,
        "distribution": [
            {"name": "Low risk", "value": low_risk},
            {"name": "Medium risk", "value": medium_risk},
            {"name": "High risk", "value": high_risk},
        ],
        "recommendations": [
            f"Portfolio has {low_risk} low-risk, {medium_risk} medium-risk, and {high_risk} high-risk SMEs.",
            f"Total recommended lending capacity across all SMEs: {_format_currency(total_loan_value)}.",
            f"Average loan confidence score is {average_confidence:.1f}% across the portfolio.",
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
        transactions = _stored_transactions(profile["id"])
        loan_metrics = _compute_loan_metrics(transactions, profile)
        risk_assessment = _assess_risk_category(profile, transactions, loan_metrics)
        rows.append(
            {
                "id": str(profile["id"]),
                "name": profile["business_name"],
                "region": profile["location"],
                "sector": profile["industry"],
                "score": score["score"],
                "risk": risk_assessment["risk_category"],
                "defaultProbability": f"{int(score['probabilityOfDefault'] * 100)}%",
                "recommendation": score.get("recommendation", "Review"),
                "recommendedLoan": loan_metrics["recommended_loan"],
                "confidence": loan_metrics["confidence_score"],
                "medianTransaction": loan_metrics["median_transaction_value"],
                "transactionCount": loan_metrics["transaction_count"],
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
                "loanRecommendation": None,
                "riskAssessment": None,
                "transactions": [],
                "ocrDocuments": [],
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
            "loanRecommendation": None,
            "riskAssessment": None,
            "transactions": [],
            "ocrDocuments": [],
        }

    base = _profile_response(profile)
    score = _score_from_storage(profile)
    transactions = _stored_transactions(profile["id"])
    loan_metrics = _compute_loan_metrics(transactions, profile)
    risk_assessment = _assess_risk_category(profile, transactions, loan_metrics)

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

    # Build AI recommendation text
    if risk_assessment["risk_category"] == "High" and loan_metrics["median_transaction_value"] > 0:
        recommendation_text = (
            f"High Risk - Reason: {risk_assessment['risk_reason']}. "
            f"Median Transaction: {_format_currency(loan_metrics['median_transaction_value'])}. "
            f"Recommended Loan: {_format_currency(loan_metrics['recommended_loan'])}. "
            f"Recommendation: Monitor business activity for another 3 months before increasing loan limit."
        )
    elif risk_assessment["risk_category"] == "Low":
        recommendation_text = (
            f"Low Risk - {risk_assessment['risk_reason']}. "
            f"Median Transaction: {_format_currency(loan_metrics['median_transaction_value'])}. "
            f"Recommended Loan: {_format_currency(loan_metrics['recommended_loan'])}. "
            f"Loan Confidence: {loan_metrics['confidence_score']:.0f}%. "
            f"Recommendation: Proceed with loan at recommended amount."
        )
    else:
        recommendation_text = (
            f"{risk_assessment['risk_category']} Risk - {risk_assessment['risk_reason']}. "
            f"Median Transaction: {_format_currency(loan_metrics['median_transaction_value'])}. "
            f"Recommended Loan: {_format_currency(loan_metrics['recommended_loan'])}. "
            f"Recommendation: Review manually before proceeding."
        )

    return {
        "id": str(profile["id"]),
        "name": base["businessName"],
        "region": base["location"],
        "sector": base["industry"],
        "score": score["score"],
        "risk": risk_assessment["risk_category"],
        "riskReason": risk_assessment["risk_reason"],
        "riskFactors": risk_assessment["risk_factors"],
        "defaultProbability": f"{int(score['probabilityOfDefault'] * 100)}%",
        "recommendation": score.get("recommendation", "Review"),
        "timeline": timeline,
        "factors": [{"factor": item["name"], "weight": item["value"]} for item in score["factors"]],
        "explanation": recommendation_text,
        "activity": [
            {"label": "Recent transactions", "value": f"{len(transactions)} captured"},
            {"label": "On-time payment rate", "value": f"{payment_rate}%"},
            {"label": "Late or defaulted payments", "value": f"{late_count} flagged"},
            {"label": "Decision", "value": score.get("recommendation", "Review")},
        ],
        "loanRecommendation": {
            "recommendedLoan": loan_metrics["recommended_loan"],
            "maxBorrowingLimit": loan_metrics["max_borrowing_limit"],
            "confidenceScore": loan_metrics["confidence_score"],
            "medianTransactionValue": loan_metrics["median_transaction_value"],
            "transactionCount": loan_metrics["transaction_count"],
            "cashFlow": loan_metrics["cash_flow"],
            "businessTurnover": loan_metrics["business_turnover"],
            "revenueStability": loan_metrics["revenue_stability"],
            "factors": loan_metrics["factors"],
        },
        "riskAssessment": {
            "riskCategory": risk_assessment["risk_category"],
            "riskReason": risk_assessment["risk_reason"],
            "riskScore": risk_assessment["risk_score"],
            "riskFactors": risk_assessment["risk_factors"],
        },
        "transactions": [
            {
                "id": t["id"],
                "counterparty": t["counterparty"],
                "amount": t["amount"],
                "paymentDate": t["payment_date"],
                "paymentStatus": t["payment_status"],
                "orderType": t["order_type"],
            }
            for t in transactions[:10]
        ],
        "ocrDocuments": [],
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
        transactions = _stored_transactions(profile["id"])
        loan_metrics = _compute_loan_metrics(transactions, profile)
        by_region.setdefault(profile["location"], []).append(loan_metrics["confidence_score"])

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
    high_risk_count = sum(1 for profile in profiles if _assess_risk_category(profile, _stored_transactions(profile["id"]), {}).get("risk_category") == "High")
    late_count = sum(1 for item in transactions if item["payment_status"] in {"Late", "Defaulted"})
    amounts = [float(item["amount"]) for item in transactions]
    median_amount = median(sorted(amounts)) if amounts else 0.0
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
            "summary": f"Median transaction value is {_format_currency(median_amount)} across the latest dataset (less affected by outliers than average).",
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
            "borrowingCapacity": None,
        }

    score = _score_from_storage(profile)
    transactions = _stored_transactions(profile["id"])
    loan_metrics = _compute_loan_metrics(transactions, profile)
    risk_assessment = _assess_risk_category(profile, transactions, loan_metrics)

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
        "riskLevel": risk_assessment["risk_category"],
        "eligibility": "Loan ready" if loan_metrics["confidence_score"] >= 60 else "Needs more data",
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
        "borrowingCapacity": {
            "recommendedLoan": loan_metrics["recommended_loan"],
            "maxBorrowingLimit": loan_metrics["max_borrowing_limit"],
            "confidenceScore": loan_metrics["confidence_score"],
            "medianTransactionValue": loan_metrics["median_transaction_value"],
            "transactionCount": loan_metrics["transaction_count"],
            "factors": [
                {"name": "Median Transaction Value", "value": True, "label": f"{_format_currency(loan_metrics['median_transaction_value'])} per transaction"},
                {"name": "Business Activity", "value": loan_metrics["transaction_count"] >= 10, "label": f"{loan_metrics['transaction_count']} total transactions"},
                {"name": "Cash Flow", "value": loan_metrics["cash_flow"] > 0, "label": f"Estimated {_format_currency(loan_metrics['cash_flow'])}/month"},
                {"name": "Transaction History", "value": loan_metrics["transaction_count"] > 0, "label": f"{loan_metrics['transaction_count']} recorded transactions"},
            ],
        },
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
    loan_metrics = _compute_loan_metrics(transactions, profile)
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
        {"title": "Median-based loan estimate", "detail": f"Based on your median transaction of {_format_currency(loan_metrics['median_transaction_value'])}, you may qualify for up to {_format_currency(loan_metrics['recommended_loan'])}.", "tag": "Financing insight"},
    ]


@app.get("/api/sme/borrowing-capacity")
def sme_borrowing_capacity_endpoint(x_user_email: str | None = Header(default=None)):
    """New endpoint: Returns borrowing capacity using median transaction value and other indicators."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {
            "recommendedLoan": 0,
            "maxBorrowingLimit": 0,
            "confidenceScore": 0,
            "medianTransactionValue": 0,
            "transactionCount": 0,
            "cashFlow": 0,
            "businessTurnover": 0,
            "revenueStability": 0,
            "factors": [],
        }

    transactions = _stored_transactions(profile["id"])
    return _compute_loan_metrics(transactions, profile)


@app.get("/api/sme/loan-recommendation")
def sme_loan_recommendation_endpoint(x_user_email: str | None = Header(default=None)):
    """New endpoint: Returns combined risk assessment and loan recommendation."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {
            "riskCategory": "Unrated",
            "riskReason": "No SME profile found.",
            "recommendedLoan": 0,
            "medianTransactionValue": 0,
            "confidenceScore": 0,
            "transactionCount": 0,
            "recommendation": "Create a profile and add transactions.",
        }

    transactions = _stored_transactions(profile["id"])
    loan_metrics = _compute_loan_metrics(transactions, profile)
    risk_assessment = _assess_risk_category(profile, transactions, loan_metrics)

    return {
        "riskCategory": risk_assessment["risk_category"],
        "riskReason": risk_assessment["risk_reason"],
        "recommendedLoan": loan_metrics["recommended_loan"],
        "medianTransactionValue": loan_metrics["median_transaction_value"],
        "confidenceScore": loan_metrics["confidence_score"],
        "transactionCount": loan_metrics["transaction_count"],
        "recommendation": f"Based on {risk_assessment['risk_category'].lower()} risk assessment and median transaction of {_format_currency(loan_metrics['median_transaction_value'])}, recommended loan is {_format_currency(loan_metrics['recommended_loan'])}.",
    }


@app.get("/api/sme/eligibility")
def sme_eligibility_endpoint(x_user_email: str | None = Header(default=None)):
    """Updated eligibility endpoint using median instead of average for loan calculation."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {
            "status": "Needs attention",
            "amount": "TZS 0",
            "confidence": "0%",
            "checklist": [],
            "offers": [],
            "loanCalculation": None,
        }

    transactions = _stored_transactions(profile["id"])
    loan_metrics = _compute_loan_metrics(transactions, profile)
    confidence = loan_metrics["confidence_score"]
    median_val = loan_metrics["median_transaction_value"]

    # Build loan calculation explanation
    tx_count = loan_metrics["transaction_count"]
    if tx_count <= 3:
        multiplier = 0.8
    elif tx_count <= 10:
        multiplier = 1.2
    elif tx_count <= 30:
        multiplier = 1.5
    else:
        multiplier = 2.0

    loan_calc = {
        "method": "Median Transaction Value",
        "medianTransaction": median_val,
        "multiplier": multiplier,
        "baseCalculation": f"{_format_currency(median_val)} × {multiplier} = {_format_currency(loan_metrics['recommended_loan'])}",
        "confidenceFactors": [
            f"Transaction count: {tx_count}",
            f"Revenue stability: {loan_metrics['revenue_stability']:.0f}%",
            f"Confidence score: {confidence:.0f}%",
        ],
    }

    if confidence >= 60:
        return {
            "status": "Eligible",
            "amount": _format_currency(loan_metrics["recommended_loan"]),
            "maxAmount": _format_currency(loan_metrics["max_borrowing_limit"]),
            "confidence": f"{confidence:.0f}%",
            "checklist": [
                {"task": "Maintain on-time payments above 90%", "done": True},
                {"task": "Keep transaction activity consistent", "done": tx_count >= 10},
                {"task": "Upload recent delivery proof", "done": True},
            ],
            "offers": [
                {"lender": "NMB Growth Desk", "term": "6 months", "rate": "14.2%", "note": "Best fit for inventory financing"},
                {"lender": "CRDB SME Boost", "term": "9 months", "rate": "15.0%", "note": "Flexible repayments for distributors"},
            ],
            "loanCalculation": loan_calc,
        }
    if confidence >= 35:
        return {
            "status": "Review",
            "amount": _format_currency(loan_metrics["recommended_loan"]),
            "maxAmount": _format_currency(loan_metrics["max_borrowing_limit"]),
            "confidence": f"{confidence:.0f}%",
            "checklist": [
                {"task": "Improve payment consistency", "done": False},
                {"task": "Add more verified delivery records", "done": False},
            ],
            "offers": [{"lender": "CRDB SME Boost", "term": "9 months", "rate": "15.0%", "note": "Flexible repayments for distributors"}],
            "loanCalculation": loan_calc,
        }
    return {
        "status": "Needs attention",
        "amount": _format_currency(loan_metrics["recommended_loan"]),
        "maxAmount": _format_currency(loan_metrics["max_borrowing_limit"]),
        "confidence": f"{confidence:.0f}%",
        "checklist": [
            {"task": "Reduce payment delays", "done": False},
            {"task": "Upload more business records", "done": False},
        ],
        "offers": [],
        "loanCalculation": loan_calc,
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
            supplier_id, buyer_id, payment_status, order_type, delivery_completed, notes,
            receipt_number
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            normalized_payload.get("receiptNumber"),
        ),
    )
    return {
        "ok": True,
        "message": "Transaction captured successfully.",
        "transaction": {"id": transaction_id, **normalized_payload},
    }


@app.get("/api/sme/transactions")
def list_transactions(
    x_user_email: str | None = Header(default=None),
    search: str | None = Query(default=None),
    sort_by: str | None = Query(default=None),
    sort_order: str | None = Query(default="desc"),
):
    profile = _profile_for_email(x_user_email)
    if not profile:
        return []

    transactions = _stored_transactions(profile["id"])
    result = []
    for item in transactions:
        result.append({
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
            "receiptNumber": item.get("receipt_number"),
            "createdAt": item["created_at"],
        })

    # Search filter
    if search:
        search_lower = search.lower()
        result = [
            t for t in result
            if search_lower in t["counterparty"].lower()
            or search_lower in str(t["amount"])
            or search_lower in (t.get("receiptNumber") or "").lower()
            or search_lower in t["paymentStatus"].lower()
        ]

    # Sort
    if sort_by:
        reverse = sort_order == "desc"
        if sort_by == "amount":
            result.sort(key=lambda t: t["amount"], reverse=reverse)
        elif sort_by == "date":
            result.sort(key=lambda t: t["paymentDate"] or "", reverse=reverse)
        elif sort_by == "status":
            result.sort(key=lambda t: t["paymentStatus"], reverse=reverse)
        else:
            result.sort(key=lambda t: t.get(sort_by, ""), reverse=reverse)

    return result


@app.get("/api/sme/transactions/{transaction_id}")
def get_transaction(transaction_id: int, x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    if not profile:
        raise HTTPException(status_code=404, detail="No SME profile found.")

    item = fetch_one(
        settings,
        "SELECT * FROM transactions WHERE id = ? AND sme_profile_id = ?",
        (transaction_id, profile["id"]),
    )
    if not item:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    return {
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
        "receiptNumber": item.get("receipt_number"),
        "createdAt": item["created_at"],
    }


@app.put("/api/sme/transactions/{transaction_id}")
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    x_user_email: str | None = Header(default=None),
):
    profile = _profile_for_email(x_user_email)
    if not profile:
        raise HTTPException(status_code=404, detail="No SME profile found.")

    existing = fetch_one(
        settings,
        "SELECT * FROM transactions WHERE id = ? AND sme_profile_id = ?",
        (transaction_id, profile["id"]),
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    updates = {}
    field_mapping = {
        "counterparty": "counterparty",
        "amount": "amount",
        "invoiceDate": "invoice_date",
        "paymentDate": "payment_date",
        "supplierId": "supplier_id",
        "buyerId": "buyer_id",
        "paymentStatus": "payment_status",
        "orderType": "order_type",
        "deliveryCompleted": "delivery_completed",
        "notes": "notes",
        "receiptNumber": "receipt_number",
    }

    for payload_field, db_field in field_mapping.items():
        value = getattr(payload, payload_field, None)
        if value is not None:
            updates[db_field] = value

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update.")

    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [transaction_id, profile["id"]]

    execute_insert(
        settings,
        f"UPDATE transactions SET {set_clause} WHERE id = ? AND sme_profile_id = ?",
        values,
    )

    updated = fetch_one(
        settings,
        "SELECT * FROM transactions WHERE id = ?",
        (transaction_id,),
    )
    return {
        "ok": True,
        "message": "Transaction updated successfully.",
        "transaction": {
            "id": updated["id"],
            "counterparty": updated["counterparty"],
            "amount": updated["amount"],
            "invoiceDate": updated["invoice_date"],
            "paymentDate": updated["payment_date"],
            "supplierId": updated["supplier_id"],
            "buyerId": updated["buyer_id"],
            "paymentStatus": updated["payment_status"],
            "orderType": updated["order_type"],
            "deliveryCompleted": updated["delivery_completed"],
            "notes": updated["notes"] or "",
            "receiptNumber": updated.get("receipt_number"),
        },
    }


@app.delete("/api/sme/transactions/{transaction_id}")
def delete_transaction(transaction_id: int, x_user_email: str | None = Header(default=None)):
    profile = _profile_for_email(x_user_email)
    if not profile:
        raise HTTPException(status_code=404, detail="No SME profile found.")

    existing = fetch_one(
        settings,
        "SELECT * FROM transactions WHERE id = ? AND sme_profile_id = ?",
        (transaction_id, profile["id"]),
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    with sqlite_connection(settings) as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))

    return {"ok": True, "message": "Transaction deleted successfully."}


@app.post("/api/ml/predict")
def predict(data: MLInput):
    return predict_risk(data.dict(), model=model, scaler=scaler)


# New ML-powered endpoints
@app.get("/api/sme/ml/overview")
def sme_ml_overview(x_user_email: str | None = Header(default=None)):
    """Get comprehensive ML-powered overview for SME dashboard."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {"error": "No profile found"}
    
    transactions = _stored_transactions(profile["id"])
    
    # Run prediction pipeline
    results = prediction_pipeline.run_full_pipeline(profile, transactions)
    
    return results


@app.get("/api/sme/ml/fraud-check/{transaction_id}")
def sme_fraud_check(transaction_id: int, x_user_email: str | None = Header(default=None)):
    """Run fraud detection on a specific transaction."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {"error": "No profile found"}
    
    transaction = fetch_one(
        settings,
        "SELECT * FROM transactions WHERE id = ? AND sme_profile_id = ?",
        (transaction_id, profile["id"]),
    )
    if not transaction:
        return {"error": "Transaction not found"}
    
    # Get features
    transactions = _stored_transactions(profile["id"])
    features = prediction_pipeline.feature_engineer.extract_features(profile, transactions)
    fraud_features = prediction_pipeline.feature_engineer.prepare_for_fraud_detection(features, transaction)
    
    # Run fraud detection
    fraud_result = model_loader.predict("fraud_detection", fraud_features)
    if fraud_result:
        explanation = prediction_pipeline.explainability_engine.explain_fraud_detection(fraud_result)
        return {**fraud_result, "explanation": explanation}
    
    return {"error": "Fraud detection failed"}


@app.get("/api/sme/ml/recommendations")
def sme_recommendations(x_user_email: str | None = Header(default=None)):
    """Get personalized recommendations for SME."""
    profile = _profile_for_email(x_user_email)
    if not profile:
        return {"error": "No profile found"}
    
    transactions = _stored_transactions(profile["id"])
    features = prediction_pipeline.feature_engineer.extract_features(profile, transactions)
    
    recommendation_result = model_loader.predict("recommendation_engine", features)
    return recommendation_result or {"error": "Recommendation generation failed"}


@app.get("/api/ml/models")
def list_models():
    """List all registered ML models."""
    return {
        "models": model_loader.get_registry().list_models(),
        "details": {
            name: model_loader.get_registry().get_info(name)
            for name in model_loader.get_registry().list_models()
        }
    }


@app.get("/api/ml/health")
def ml_health_check():
    """Health check for ML infrastructure."""
    return {
        "status": "healthy",
        "models_loaded": model_loader.get_registry().list_models(),
        "pipeline_ready": prediction_pipeline is not None,
    }