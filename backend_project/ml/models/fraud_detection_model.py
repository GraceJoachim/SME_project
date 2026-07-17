from typing import Dict, Any, Optional, List
import logging
import numpy as np
from pathlib import Path

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class FraudDetectionModel(BaseModel):
    """Fraud detection model using Isolation Forest for anomaly detection."""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.model_path = model_path or "trained_models/fraud_detector.pkl"
        self._load_model()
    
    def _load_model(self):
        """Load fraud detection model from disk."""
        try:
            import joblib
            model_file = Path(self.model_path)
            
            if model_file.exists():
                self.model = joblib.load(model_file)
                logger.info("Fraud detection model loaded successfully")
            else:
                logger.warning("Fraud detection model not found, using rule-based detection")
        except Exception as e:
            logger.error(f"Failed to load fraud detection model: {e}")
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate required features for fraud detection."""
        required = [
            "amount",
            "counterparty",
            "payment_date",
            "transaction_frequency",
            "avg_transaction_value",
        ]
        return all(feature in features for feature in required)
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Detect potential fraud in transaction."""
        if not self.model:
            return self._rule_based_detection(features)
        
        try:
            # Prepare feature vector for anomaly detection
            feature_vector = np.array([[
                features.get("amount", 0),
                features.get("transaction_frequency", 0),
                features.get("avg_transaction_value", 0),
            ]], dtype=float)
            
            # Isolation Forest returns -1 for anomalies, 1 for normal
            prediction = self.model.predict(feature_vector)[0]
            score = self.model.score_samples(feature_vector)[0]
            
            # Convert to fraud probability (lower score = more anomalous)
            fraud_probability = max(0, min(100, (1 - score) * 100))
            
            is_fraudulent = prediction == -1
            risk_level = "High" if fraud_probability > 70 else "Medium" if fraud_probability > 40 else "Low"
            
            reasons = self._get_fraud_reasons(features, fraud_probability)
            
            return {
                "fraud_probability": round(fraud_probability, 2),
                "is_suspicious": is_fraudulent,
                "risk_level": risk_level,
                "reasons": reasons,
                "model_confidence": 0.80,
            }
        except Exception as e:
            logger.error(f"Fraud detection failed: {e}")
            return self._rule_based_detection(features)
    
    def _rule_based_detection(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based fraud detection when model is unavailable."""
        fraud_indicators = []
        risk_score = 0
        
        # Check for unusually high amounts
        amount = features.get("amount", 0)
        avg_amount = features.get("avg_transaction_value", amount)
        
        if amount > avg_amount * 5 and avg_amount > 0:
            fraud_indicators.append("Amount significantly higher than average")
            risk_score += 30
        
        # Check for rapid transaction frequency
        freq = features.get("transaction_frequency", 0)
        if freq > 50:  # More than 50 transactions in short period
            fraud_indicators.append("Unusually high transaction frequency")
            risk_score += 25
        
        # Check for round amounts (potential fake transactions)
        if amount > 0 and amount % 100000 == 0:
            fraud_indicators.append("Round amount may indicate fabricated transaction")
            risk_score += 15
        
        # Calculate final probability
        fraud_probability = min(100, risk_score)
        risk_level = "High" if fraud_probability > 70 else "Medium" if fraud_probability > 40 else "Low"
        
        return {
            "fraud_probability": round(fraud_probability, 2),
            "is_suspicious": fraud_probability > 50,
            "risk_level": risk_level,
            "reasons": fraud_indicators if fraud_indicators else ["No suspicious patterns detected"],
            "model_confidence": 0.0,
        }
    
    def _get_fraud_reasons(self, features: Dict[str, Any], fraud_probability: float) -> List[str]:
        """Generate human-readable fraud detection reasons."""
        reasons = []
        
        if fraud_probability > 70:
            reasons.append("Transaction pattern highly anomalous")
        
        amount = features.get("amount", 0)
        avg_amount = features.get("avg_transaction_value", 0)
        
        if amount > avg_amount * 3 and avg_amount > 0:
            reasons.append(f"Amount ({amount}) is {amount/avg_amount:.1f}x higher than average")
        
        if amount > 10000000:  # 10M TZS
            reasons.append("High-value transaction requires verification")
        
        if not reasons:
            reasons.append("Transaction appears normal")
        
        return reasons
    
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        return {
            "name": "Fraud Detection Model",
            "version": "1.0",
            "type": "Isolation Forest",
            "purpose": "Anomaly detection",
            "status": "loaded" if self.model else "rule-based",
        }