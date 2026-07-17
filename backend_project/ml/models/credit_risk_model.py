from typing import Dict, Any, Optional
import logging
import numpy as np
from pathlib import Path

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class CreditRiskModel(BaseModel):
    """Credit risk prediction model using Random Forest."""
    
    def __init__(self, model_path: Optional[str] = None, scaler_path: Optional[str] = None):
        self.model = None
        self.scaler = None
        self.model_path = model_path or "trained_models/credit_risk.pkl"
        self.scaler_path = scaler_path or "trained_models/scaler.pkl"
        self._load_model()
    
    def _load_model(self):
        """Load model and scaler from disk."""
        try:
            import joblib
            model_file = Path(self.model_path)
            scaler_file = Path(self.scaler_path)
            
            if model_file.exists() and scaler_file.exists():
                self.model = joblib.load(model_file)
                self.scaler = joblib.load(scaler_file)
                logger.info("Credit risk model loaded successfully")
            else:
                logger.warning("Model files not found, using fallback mode")
        except Exception as e:
            logger.error(f"Failed to load credit risk model: {e}")
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate required features are present."""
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
        return all(feature in features for feature in required)
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Predict credit risk."""
        if not self.model or not self.scaler:
            return self._fallback_prediction(features)
        
        try:
            # Prepare feature array
            feature_array = np.array([[
                features["payment_delay_days"],
                features["transaction_consistency"],
                features["delivery_success_rate"],
                features["avg_transaction_value"],
                features["transaction_frequency"],
                features["complaint_rate"],
                features["repeat_customer_ratio"],
                features["region_risk_level"],
            ]], dtype=float)
            
            # Scale features
            scaled_features = self.scaler.transform(feature_array)
            
            # Predict probability of default
            prob_default = float(self.model.predict_proba(scaled_features)[0][1])
            
            # Calculate credit score (inverse of default probability)
            credit_score = int(max(0, min(100, (1.0 - prob_default) * 100)))
            
            # Determine risk category
            if credit_score > 70:
                risk_category = "Low"
                decision = "Approve"
            elif credit_score > 50:
                risk_category = "Medium"
                decision = "Review"
            else:
                risk_category = "High"
                decision = "Reject"
            
            return {
                "credit_score": credit_score,
                "probability_of_default": round(prob_default, 4),
                "risk_category": risk_category,
                "decision": decision,
                "model_confidence": 0.85,  # Placeholder for actual confidence
                "top_factors": self._get_top_factors(features),
            }
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return self._fallback_prediction(features)
    
    def _fallback_prediction(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback prediction when model is not available."""
        # Simple rule-based scoring
        score = 50  # Base score
        
        # Adjust based on features
        if features.get("payment_delay_days", 0) <= 7:
            score += 20
        elif features.get("payment_delay_days", 0) <= 30:
            score += 5
        else:
            score -= 20
        
        if features.get("delivery_success_rate", 0) >= 0.9:
            score += 15
        elif features.get("delivery_success_rate", 0) >= 0.7:
            score += 5
        
        if features.get("transaction_frequency", 0) >= 20:
            score += 10
        elif features.get("transaction_frequency", 0) >= 10:
            score += 5
        
        score = max(0, min(100, score))
        prob_default = 1.0 - (score / 100.0)
        
        risk_category = "Low" if score > 70 else "Medium" if score > 50 else "High"
        
        return {
            "credit_score": score,
            "probability_of_default": round(prob_default, 4),
            "risk_category": risk_category,
            "decision": "Approve" if score > 70 else "Review" if score > 50 else "Reject",
            "model_confidence": 0.0,
            "top_factors": [],
        }
    
    def _get_top_factors(self, features: Dict[str, Any]) -> list:
        """Get top factors influencing the score."""
        factors = []
        
        # Payment timeliness
        delay = features.get("payment_delay_days", 0)
        if delay <= 7:
            factors.append({"factor": "Payment Timeliness", "impact": "positive", "value": "On-time payments"})
        elif delay <= 30:
            factors.append({"factor": "Payment Timeliness", "impact": "neutral", "value": "Some delays"})
        else:
            factors.append({"factor": "Payment Timeliness", "impact": "negative", "value": "Frequent late payments"})
        
        # Delivery success
        delivery_rate = features.get("delivery_success_rate", 0)
        if delivery_rate >= 0.9:
            factors.append({"factor": "Delivery Success", "impact": "positive", "value": "High completion rate"})
        elif delivery_rate >= 0.7:
            factors.append({"factor": "Delivery Success", "impact": "neutral", "value": "Moderate completion"})
        else:
            factors.append({"factor": "Delivery Success", "impact": "negative", "value": "Low completion rate"})
        
        # Transaction frequency
        freq = features.get("transaction_frequency", 0)
        if freq >= 20:
            factors.append({"factor": "Transaction History", "impact": "positive", "value": "Strong history"})
        elif freq >= 10:
            factors.append({"factor": "Transaction History", "impact": "neutral", "value": "Moderate history"})
        else:
            factors.append({"factor": "Transaction History", "impact": "negative", "value": "Limited history"})
        
        return factors
    
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        return {
            "name": "Credit Risk Model",
            "version": "2.0",
            "type": "Random Forest",
            "features": "8 core features",
            "status": "loaded" if self.model else "fallback",
        }