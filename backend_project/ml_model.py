import io
import logging
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


def load_model(settings: Any) -> Tuple[Optional[Any], Optional[Any]]:
    if getattr(settings, "mock_mode", False):
        logger.warning("MOCK_MODE enabled; backend will use fallback scoring.")
        return None, None

    try:
        import joblib
    except ImportError as exc:
        logger.warning("Joblib is not installed; backend will use fallback scoring: %s", exc)
        return None, None

    model_path = Path(getattr(settings, "model_path", "credit_model_v2.pkl"))
    scaler_path = Path(getattr(settings, "scaler_path", "scaler.pkl"))

    if not model_path.exists() or not scaler_path.exists():
        logger.warning("Model or scaler file missing: %s, %s", model_path, scaler_path)
        return None, None

    try:
        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)
        return model, scaler
    except Exception as exc:
        logger.warning("Failed to load model assets: %s", exc)
        return None, None


def fallback_probability(payload: Dict[str, Any]) -> float:
    """Realistic default probability scoring using multiple weighted factors.
    
    Lower score = lower risk (better). Uses business fundamentals:
    - Payment delays: 0-30 days = low risk, 30+ days = high risk
    - Transaction consistency: how reliable the business is
    - Delivery success: proof of service completion
    - Frequency: more transactions = more data = more confidence
    - Complaint rate: customer satisfaction indicator
    - Regional risk: known economic factors
    """
    # Start with low baseline risk (5%)
    base_risk = 0.05
    
    # Payment delay impact (most important factor)
    delay_days = payload.get("payment_delay_days", 0)
    if delay_days <= 3:
        delay_factor = 0.0  # Excellent
    elif delay_days <= 7:
        delay_factor = 0.10  # Good
    elif delay_days <= 15:
        delay_factor = 0.20  # Fair
    elif delay_days <= 30:
        delay_factor = 0.35  # Concerning
    else:
        delay_factor = 0.50  # High risk
    
    # Transaction consistency (how regular are the amounts)
    consistency = payload.get("transaction_consistency", 1.0)
    if consistency >= 0.9:
        consistency_factor = 0.0  # Very stable
    elif consistency >= 0.7:
        consistency_factor = 0.08
    elif consistency >= 0.5:
        consistency_factor = 0.15
    else:
        consistency_factor = 0.25  # Erratic
    
    # Delivery success rate
    delivery = payload.get("delivery_success_rate", 1.0)
    delivery_factor = max(0.0, (1.0 - delivery) * 0.30)
    
    # Transaction frequency (more data = better assessment)
    frequency = payload.get("transaction_frequency", 0)
    if frequency >= 50:
        freq_factor = -0.05  # Bonus for lots of data
    elif frequency >= 20:
        freq_factor = -0.02
    elif frequency >= 10:
        freq_factor = 0.0
    elif frequency >= 5:
        freq_factor = 0.05
    else:
        freq_factor = 0.10  # Penalty for very few transactions
    
    # Complaint rate (inverted - higher complaints = higher risk)
    complaint = payload.get("complaint_rate", 0.0)
    complaint_factor = min(0.20, complaint * 0.50)
    
    # Regional risk level
    region_risk = payload.get("region_risk_level", 1)
    region_factor = max(0.0, (region_risk - 1) * 0.03)
    
    # Calculate final probability
    prob = base_risk + delay_factor + consistency_factor + delivery_factor + freq_factor + complaint_factor + region_factor
    
    return float(max(0.01, min(0.95, prob)))


def format_prediction(score: int, prob: float) -> Dict[str, Any]:
    if score > 70:
        risk = "Low"
        decision = "Approve"
    elif score > 50:
        risk = "Medium"
        decision = "Review"
    else:
        risk = "High"
        decision = "Reject"

    return {
        "credit_score": score,
        "risk_level": risk,
        "default_probability": float(prob),
        "decision": decision,
        "top_factors": [
            "payment_delay_days",
            "transaction_consistency",
            "delivery_success_rate",
        ],
    }


def predict_risk(payload: Dict[str, Any], model: Optional[Any] = None, scaler: Optional[Any] = None) -> Dict[str, Any]:
    if model is not None and scaler is not None:
        try:
            import numpy as np
        except ImportError:
            logger.warning("NumPy is not installed; using fallback scoring.")
            prob = fallback_probability(payload)
        else:
            features = np.array([
                [
                    payload["payment_delay_days"],
                    payload["transaction_consistency"],
                    payload["delivery_success_rate"],
                    payload["avg_transaction_value"],
                    payload["transaction_frequency"],
                    payload["complaint_rate"],
                    payload["repeat_customer_ratio"],
                    payload["region_risk_level"],
                ]
            ], dtype=float)

            try:
                features = scaler.transform(features)
                prob = float(model.predict_proba(features)[0][1])
            except Exception as exc:
                logger.warning("Model prediction failure, using fallback logic: %s", exc)
                prob = fallback_probability(payload)
    else:
        prob = fallback_probability(payload)

    score = int(max(0, min(100, (1.0 - prob) * 100)))
    return format_prediction(score, prob)


def train_model(csv_bytes: bytes, settings: Any, target_col: str = "default") -> Dict[str, Any]:
    """Train a simple classifier from CSV data and save model+scaler to configured paths.

    CSV must include the feature columns:
      payment_delay_days, transaction_consistency, delivery_success_rate,
      avg_transaction_value, transaction_frequency, complaint_rate,
      repeat_customer_ratio, region_risk_level
    And a binary `default` target column (0/1) by default.
    """
    try:
        import pandas as pd
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import accuracy_score
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        return {"ok": False, "message": f"ML training dependencies are not installed: {exc}"}

    try:
        df = pd.read_csv(io.BytesIO(csv_bytes))
    except Exception as exc:
        return {"ok": False, "message": f"Failed to read CSV: {exc}"}

    required = [
        "payment_delay_days",
        "transaction_consistency",
        "delivery_success_rate",
        "avg_transaction_value",
        "transaction_frequency",
        "complaint_rate",
        "repeat_customer_ratio",
        "region_risk_level",
    ]

    missing = [c for c in required + [target_col] if c not in df.columns]
    if missing:
        return {"ok": False, "message": f"Missing columns in CSV: {missing}"}

    X = df[required].astype(float).values
    y = df[target_col].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    # try a simple classifier
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_train_s, y_train)

    preds = clf.predict(X_test_s)
    acc = float(accuracy_score(y_test, preds))

    # persist assets
    model_path = Path(getattr(settings, "model_path", "credit_model_v2.pkl"))
    scaler_path = Path(getattr(settings, "scaler_path", "scaler.pkl"))

    try:
        joblib.dump(clf, model_path)
        joblib.dump(scaler, scaler_path)
    except Exception as exc:
        return {"ok": False, "message": f"Failed to save model assets: {exc}"}

    return {"ok": True, "message": "Model trained", "accuracy": acc, "model_path": str(model_path), "scaler_path": str(scaler_path)}
