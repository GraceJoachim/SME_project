from typing import Dict, Any, Optional, List
import logging

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class RecommendationEngine(BaseModel):
    """Recommendation engine for generating actionable insights."""
    
    def __init__(self):
        self.recommendation_rules = [
            {
                "id": "improve_payment_timeliness",
                "condition": lambda f: f.get("payment_delay_days", 0) > 7,
                "priority": "high",
                "title": "Improve Payment Timeliness",
                "message": "Reduce payment delays to improve your credit score. Aim for payments within 7 days.",
                "impact": "Could increase credit score by 15-20 points"
            },
            {
                "id": "increase_transaction_frequency",
                "condition": lambda f: f.get("transaction_frequency", 0) < 10,
                "priority": "high",
                "title": "Increase Transaction Activity",
                "message": "Add more transactions to build a stronger credit history. Aim for at least 10-20 transactions.",
                "impact": "Builds credibility with lenders"
            },
            {
                "id": "improve_delivery_success",
                "condition": lambda f: f.get("delivery_success_rate", 0) < 0.8,
                "priority": "medium",
                "title": "Improve Delivery Completion Rate",
                "message": "Focus on completing deliveries successfully to boost your business health score.",
                "impact": "Improves reliability metrics"
            },
            {
                "id": "diversify_customers",
                "condition": lambda f: f.get("repeat_customer_ratio", 0) > 0.8,
                "priority": "medium",
                "title": "Diversify Customer Base",
                "message": "While repeat customers are good, consider expanding to new customers to reduce concentration risk.",
                "impact": "Reduces customer concentration risk"
            },
            {
                "id": "upload_verified_receipts",
                "condition": lambda f: True,  # Always recommend
                "priority": "low",
                "title": "Upload Verified Receipts",
                "message": "Continue uploading receipts with OCR verification to strengthen your transaction records.",
                "impact": "Improves data quality and trust"
            },
            {
                "id": "maintain_consistent_transactions",
                "condition": lambda f: f.get("transaction_consistency", 0) < 0.7,
                "priority": "high",
                "title": "Maintain Consistent Transaction Patterns",
                "message": "Try to maintain more consistent transaction amounts and timing to demonstrate stable business operations.",
                "impact": "Shows business stability to lenders"
            },
        ]
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate required features for recommendations."""
        required = [
            "payment_delay_days",
            "transaction_frequency",
            "delivery_success_rate",
            "repeat_customer_ratio",
            "transaction_consistency",
        ]
        return all(feature in features for feature in required)
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Generate personalized recommendations."""
        try:
            recommendations = []
            
            for rule in self.recommendation_rules:
                if rule["condition"](features):
                    recommendations.append({
                        "id": rule["id"],
                        "priority": rule["priority"],
                        "title": rule["title"],
                        "message": rule["message"],
                        "impact": rule["impact"],
                    })
            
            # Sort by priority
            priority_order = {"high": 0, "medium": 1, "low": 2}
            recommendations.sort(key=lambda x: priority_order.get(x["priority"], 3))
            
            # Generate summary
            high_priority = sum(1 for r in recommendations if r["priority"] == "high")
            medium_priority = sum(1 for r in recommendations if r["priority"] == "medium")
            
            if high_priority > 0:
                summary = f"You have {high_priority} high-priority action(s) to improve your credit profile."
            elif medium_priority > 0:
                summary = f"You have {medium_priority} medium-priority improvement(s) to consider."
            else:
                summary = "Your profile looks good! Keep maintaining your current practices."
            
            return {
                "recommendations": recommendations,
                "total_count": len(recommendations),
                "high_priority_count": high_priority,
                "medium_priority_count": medium_priority,
                "summary": summary,
                "model_confidence": 0.75,
            }
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return self._default_recommendations()
    
    def _default_recommendations(self) -> Dict[str, Any]:
        """Return default recommendations when generation fails."""
        return {
            "recommendations": [
                {
                    "id": "upload_verified_receipts",
                    "priority": "low",
                    "title": "Upload Verified Receipts",
                    "message": "Continue uploading receipts with OCR verification to strengthen your transaction records.",
                    "impact": "Improves data quality and trust"
                }
            ],
            "total_count": 1,
            "high_priority_count": 0,
            "medium_priority_count": 0,
            "summary": "Add more transactions to receive personalized recommendations.",
            "model_confidence": 0.0,
        }
    
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        return {
            "name": "Recommendation Engine",
            "version": "1.0",
            "type": "Rule-based recommendation system",
            "rules": "6 recommendation rules",
            "status": "active",
        }