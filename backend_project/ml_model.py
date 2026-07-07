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
    score = 0.35
    if payload.get("payment_delay_days", 0) > 10:
        score += 0.15
    if payload.get("transaction_consistency", 1.0) < 0.5:
        score += 0.15
    if payload.get("delivery_success_rate", 1.0) < 0.7:
        score += 0.1
    score += max(0.0, min(0.15, (payload.get("region_risk_level", 1) - 1) * 0.02))
    return float(min(0.95, max(0.05, score)))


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
