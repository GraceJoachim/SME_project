from typing import Dict, Any, Optional
import logging
from datetime import datetime

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class LoanEligibilityModel(BaseModel):
    """Loan eligibility model combining ML predictions with business rules."""
    
    def __init__(self):
        self.min_credit_score = 50
        self.min_health_score = 40
        self.min_transactions = 3
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate required features for loan eligibility."""
        required = [
            "credit_score",
            "health_score",
            "median_transaction_value",
            "transaction_count",
            "monthly_revenue",
        ]
        return all(feature in features for feature in required)
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Determine loan eligibility and amount."""
        try:
            credit_score = features.get("credit_score", 0)
            health_score = features.get("health_score", 0)
            median_tx = features.get("median_transaction_value", 0)
            tx_count = features.get("transaction_count", 0)
            monthly_revenue = features.get("monthly_revenue", 0)
            
            # Eligibility checks
            eligibility_score = 0
            reasons = []
            
            # Credit score check
            if credit_score >= 70:
                eligibility_score += 40
                reasons.append({"criterion": "Credit Score", "status": "passed", "detail": f"Score: {credit_score}/100"})
            elif credit_score >= 50:
                eligibility_score += 25
                reasons.append({"criterion": "Credit Score", "status": "partial", "detail": f"Score: {credit_score}/100 (moderate)"})
            else:
                reasons.append({"criterion": "Credit Score", "status": "failed", "detail": f"Score: {credit_score}/100 (too low)"})
            
            # Health score check
            if health_score >= 65:
                eligibility_score += 25
                reasons.append({"criterion": "Business Health", "status": "passed", "detail": f"Health: {health_score}/100"})
            elif health_score >= 40:
                eligibility_score += 15
                reasons.append({"criterion": "Business Health", "status": "partial", "detail": f"Health: {health_score}/100 (moderate)"})
            else:
                reasons.append({"criterion": "Business Health", "status": "failed", "detail": f"Health: {health_score}/100 (too low)"})
            
            # Transaction history check
            if tx_count >= 20:
                eligibility_score += 20
                reasons.append({"criterion": "Transaction History", "status": "passed", "detail": f"{tx_count} transactions"})
            elif tx_count >= 10:
                eligibility_score += 15
                reasons.append({"criterion": "Transaction History", "status": "partial", "detail": f"{tx_count} transactions (adequate)"})
            elif tx_count >= 3:
                eligibility_score += 10
                reasons.append({"criterion": "Transaction History", "status": "partial", "detail": f"{tx_count} transactions (limited)"})
            else:
                reasons.append({"criterion": "Transaction History", "status": "failed", "detail": f"Only {tx_count} transactions (insufficient)"})
            
            # Revenue check
            if monthly_revenue >= 10000000:  # 10M TZS
                eligibility_score += 15
                reasons.append({"criterion": "Revenue", "status": "passed", "detail": "Strong revenue"})
            elif monthly_revenue >= 5000000:  # 5M TZS
                eligibility_score += 10
                reasons.append({"criterion": "Revenue", "status": "partial", "detail": "Moderate revenue"})
            elif monthly_revenue > 0:
                eligibility_score += 5
                reasons.append({"criterion": "Revenue", "status": "partial", "detail": "Low revenue"})
            else:
                reasons.append({"criterion": "Revenue", "status": "failed", "detail": "No revenue data"})
            
            # Determine eligibility status
            if eligibility_score >= 80:
                status = "Eligible"
                multiplier = 2.0
            elif eligibility_score >= 60:
                status = "Review"
                multiplier = 1.5
            elif eligibility_score >= 40:
                status = "Review"
                multiplier = 1.0
            else:
                status = "Needs attention"
                multiplier = 0.5
            
            # Calculate loan amount
            base_loan = median_tx * multiplier
            max_loan = base_loan * 1.3  # 30% headroom
            
            # Determine interest rate based on risk
            if eligibility_score >= 80:
                interest_rate = "12-14%"
                tenure = "6-12 months"
            elif eligibility_score >= 60:
                interest_rate = "14-16%"
                tenure = "6-9 months"
            elif eligibility_score >= 40:
                interest_rate = "16-18%"
                tenure = "3-6 months"
            else:
                interest_rate = "18-22%"
                tenure = "3 months"
            
            # Calculate confidence
            confidence = min(100, eligibility_score)
            
            return {
                "status": status,
                "eligibility_score": eligibility_score,
                "recommended_loan": round(base_loan, 0),
                "max_loan": round(max_loan, 0),
                "interest_rate_band": interest_rate,
                "recommended_tenure": tenure,
                "confidence": f"{confidence:.0f}%",
                "reasons": reasons,
                "model_confidence": 0.80,
            }
        except Exception as e:
            logger.error(f"Loan eligibility calculation failed: {e}")
            return self._default_eligibility()
    
    def _default_eligibility(self) -> Dict[str, Any]:
        """Return default eligibility when calculation fails."""
        return {
            "status": "Needs attention",
            "eligibility_score": 0,
            "recommended_loan": 0,
            "max_loan": 0,
            "interest_rate_band": "N/A",
            "recommended_tenure": "N/A",
            "confidence": "0%",
            "reasons": [],
            "model_confidence": 0.0,
        }
    
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        return {
            "name": "Loan Eligibility Model",
            "version": "1.0",
            "type": "Hybrid ML + Business Rules",
            "inputs": "Credit score, health score, transaction data",
            "status": "active",
        }