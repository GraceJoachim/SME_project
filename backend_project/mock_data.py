from typing import Any, Dict, List


lender_overview: Dict[str, Any] = {
    "stats": [
        {"label": "Total SMEs", "value": "1,248", "delta": "+62 this month"},
        {"label": "Low-risk SMEs", "value": "712", "delta": "57% of portfolio"},
        {"label": "Predicted defaults", "value": "49", "delta": "-8 vs last month"},
        {"label": "Average score", "value": "74.6", "delta": "+2.1 points"},
    ],
    "riskTrend": [
        {"month": "Oct", "low": 410, "medium": 220, "high": 96},
        {"month": "Nov", "low": 430, "medium": 218, "high": 92},
        {"month": "Dec", "low": 451, "medium": 223, "high": 86},
        {"month": "Jan", "low": 495, "medium": 210, "high": 74},
        {"month": "Feb", "low": 532, "medium": 204, "high": 61},
        {"month": "Mar", "low": 572, "medium": 199, "high": 49},
    ],
    "distribution": [
        {"name": "Low risk", "value": 57},
        {"name": "Medium risk", "value": 39},
        {"name": "High risk", "value": 4},
    ],
    "recommendations": [
        "Portfolio quality improved due to higher payment consistency across wholesale distributors.",
        "Three high-risk clusters in Dar es Salaam need manual review because transaction spikes look unusual.",
        "The current ML threshold would approve 84 more SMEs with limited increase in expected default exposure.",
    ],
}

lender_smes: List[Dict[str, Any]] = [
    {
        "id": "grace-supply-hub",
        "name": "Grace Supply Hub",
        "region": "Dar es Salaam",
        "sector": "Wholesale",
        "score": 81,
        "risk": "Low",
        "defaultProbability": "12%",
        "recommendation": "Approve",
    },
    {
        "id": "mwanzo-traders",
        "name": "Mwanzo Traders",
        "region": "Arusha",
        "sector": "Retail",
        "score": 66,
        "risk": "Medium",
        "defaultProbability": "26%",
        "recommendation": "Review",
    },
    {
        "id": "kilimo-link",
        "name": "Kilimo Link",
        "region": "Morogoro",
        "sector": "Agri supply",
        "score": 72,
        "risk": "Low",
        "defaultProbability": "19%",
        "recommendation": "Approve",
    },
    {
        "id": "upendo-distributors",
        "name": "Upendo Distributors",
        "region": "Mwanza",
        "sector": "Distribution",
        "score": 54,
        "risk": "High",
        "defaultProbability": "41%",
        "recommendation": "Reject",
    },
    {
        "id": "safi-stores",
        "name": "Safi Stores",
        "region": "Dodoma",
        "sector": "Retail",
        "score": 69,
        "risk": "Medium",
        "defaultProbability": "24%",
        "recommendation": "Review",
    },
]

lender_analytics: Dict[str, Any] = {
    "byRegion": [
        {"region": "Dar", "score": 78},
        {"region": "Arusha", "score": 72},
        {"region": "Mwanza", "score": 63},
        {"region": "Dodoma", "score": 68},
        {"region": "Morogoro", "score": 75},
    ],
    "behavioralClusters": [
        {"cluster": "Reliable suppliers", "count": 442},
        {"cluster": "Seasonal traders", "count": 289},
        {"cluster": "At-risk distributors", "count": 104},
        {"cluster": "Emerging growers", "count": 226},
    ],
    "anomalySignals": [
        {"name": "Fake transaction suspicion", "value": 12},
        {"name": "Unusual volume spikes", "value": 31},
        {"name": "Repeated payment delays", "value": 58},
    ],
}

lender_reports: List[Dict[str, Any]] = [
    {"title": "Monthly credit risk outlook", "date": "March 2026", "summary": "Default risk fell by 14% due to better payment patterns."},
    {"title": "Regional lending opportunity report", "date": "Q1 2026", "summary": "Dar and Morogoro show the strongest loan-readiness growth."},
    {"title": "Model explainability summary", "date": "March 2026", "summary": "Payment timeliness and transaction consistency remain the top approval drivers."},
]

sme_overview: Dict[str, Any] = {
    "ownerName": "Grace",
    "riskLevel": "Healthy",
    "eligibility": "Loan ready",
    "metrics": [
        {"label": "Payment timeliness", "value": "91%", "delta": "+4%"},
        {"label": "Score", "value": "82", "delta": "+3"},
        {"label": "Transaction growth", "value": "+18%", "delta": "vs last month"},
        {"label": "Delivery success", "value": "94%", "delta": "+2%"},
    ],
    "transactionTrend": [
        {"month": "Oct", "value": 24},
        {"month": "Nov", "value": 29},
        {"month": "Dec", "value": 31},
        {"month": "Jan", "value": 34},
        {"month": "Feb", "value": 38},
        {"month": "Mar", "value": 41},
    ],
    "paymentBehavior": [
        {"name": "On-time", "value": 72},
        {"name": "Late", "value": 18},
        {"name": "Pending", "value": 10},
    ],
    "aiInsights": [
        "Your payment discipline is strong, supporting higher credit limits.",
        "Delivery reliability is a key strength for your borrowers and suppliers.",
        "Reducing complaint rate further will boost your next credit score review.",
    ],
}

sme_credit_score: Dict[str, Any] = {
    "score": 82,
    "probabilityOfDefault": 0.12,
    "factors": [
        {"name": "Payment Timeliness", "value": 92},
        {"name": "Delivery Success", "value": 87},
        {"name": "Transaction Consistency", "value": 81},
        {"name": "Repeat Buyer Ratio", "value": 74},
    ],
    "history": [
        {"month": "Oct", "score": 73},
        {"month": "Nov", "score": 76},
        {"month": "Dec", "score": 78},
        {"month": "Jan", "score": 80},
        {"month": "Feb", "score": 81},
        {"month": "Mar", "score": 82},
    ],
}

sme_insights: List[Dict[str, Any]] = [
    {"title": "Delivery reliability remains above 90%"},
    {"title": "Stable cash flow enables stronger loan offers"},
    {"title": "Seasonal demand is normal for this sector"},
]

sme_eligibility: Dict[str, Any] = {
    "eligibility": "Eligible for working capital loan",
    "suggestion": "Increase payment consistency to access the next tier of credit." ,
}

sme_profile: Dict[str, Any] = {
    "businessName": "Grace Supply Hub",
    "industry": "Wholesale",
    "location": "Dar es Salaam",
    "yearsInBusiness": 4,
    "monthlyRevenue": "TZS 21.6M",
    "financeHealth": "Strong",
    "contact": {
        "name": "Grace",
        "email": "grace@gracesupplyhub.co.tz",
        "phone": "+255 654 123 789",
    },
}

transactions: List[Dict[str, Any]] = []


def get_lender_sme_detail(sme_id: str) -> Dict[str, Any]:
    target = next((item for item in lender_smes if item["id"] == sme_id), None)
    base = target or lender_smes[0]
    return {
        **base,
        "timeline": [
            {"month": "Oct", "score": 68, "transactions": 26},
            {"month": "Nov", "score": 70, "transactions": 31},
            {"month": "Dec", "score": 71, "transactions": 28},
            {"month": "Jan", "score": 75, "transactions": 36},
            {"month": "Feb", "score": 78, "transactions": 41},
            {"month": "Mar", "score": 81, "transactions": 47},
        ],
        "factors": [
            {"factor": "Payment Timeliness", "weight": 92},
            {"factor": "Transaction Consistency", "weight": 79},
            {"factor": "Delivery Success", "weight": 88},
            {"factor": "Repeat Buyer Ratio", "weight": 74},
        ],
        "explanation": "Risk is low because payments are mostly on time, delivery success is high, and transaction patterns are stable across recent months.",
        "activity": [
            {"label": "Recent transactions", "value": "47 this month"},
            {"label": "On-time payment rate", "value": "91%"},
            {"label": "Detected anomalies", "value": "1 minor flag"},
            {"label": "Decision confidence", "value": "88%"},
        ],
    }


def add_transaction(payload: Dict[str, Any]) -> Dict[str, Any]:
    transaction = {
        "id": len(transactions) + 1,
        "counterparty": payload.get("counterparty"),
        "amount": payload.get("amount"),
        "paymentDate": payload.get("paymentDate"),
        "orderType": payload.get("orderType"),
        "deliveryCompleted": payload.get("deliveryCompleted"),
        "notes": payload.get("notes"),
    }
    transactions.append(transaction)
    return {
        "ok": True,
        "message": "Transaction captured successfully.",
        "transaction": transaction,
    }
