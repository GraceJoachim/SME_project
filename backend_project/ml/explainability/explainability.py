from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class ExplainabilityEngine:
    """Explainability engine for generating human-readable model explanations."""
    
    def __init__(self):
        self.feature_descriptions = {
            "payment_delay_days": "Payment delay (days)",
            "transaction_consistency": "Transaction consistency",
            "delivery_success_rate": "Delivery success rate",
            "avg_transaction_value": "Average transaction value",
            "transaction_frequency": "Transaction frequency",
            "complaint_rate": "Complaint rate",
            "repeat_customer_ratio": "Repeat customer ratio",
            "region_risk_level": "Regional risk level",
        }
    
    def explain_credit_score(self, prediction: Dict[str, Any], features: Dict[str, Any]) -> Dict[str, Any]:
        """Generate explanation for credit score prediction."""
        try:
            positive_factors = []
            negative_factors = []
            
            # Analyze payment timeliness
            delay_days = features.get("payment_delay_days", 0)
            if delay_days <= 7:
                positive_factors.append({
                    "factor": "Payment Timeliness",
                    "detail": f"Excellent payment history (avg {delay_days:.0f} days delay)",
                    "impact": "positive",
                    "score_contribution": "+20"
                })
            elif delay_days <= 30:
                negative_factors.append({
                    "factor": "Payment Timeliness",
                    "detail": f"Some payment delays detected (avg {delay_days:.0f} days)",
                    "impact": "negative",
                    "score_contribution": "-10"
                })
            else:
                negative_factors.append({
                    "factor": "Payment Timeliness",
                    "detail": f"Frequent late payments (avg {delay_days:.0f} days delay)",
                    "impact": "negative",
                    "score_contribution": "-20"
                })
            
            # Analyze delivery success
            delivery_rate = features.get("delivery_success_rate", 0)
            if delivery_rate >= 0.9:
                positive_factors.append({
                    "factor": "Delivery Success",
                    "detail": f"High delivery completion rate ({delivery_rate*100:.0f}%)",
                    "impact": "positive",
                    "score_contribution": "+15"
                })
            elif delivery_rate >= 0.7:
                positive_factors.append({
                    "factor": "Delivery Success",
                    "detail": f"Moderate delivery completion ({delivery_rate*100:.0f}%)",
                    "impact": "neutral",
                    "score_contribution": "+5"
                })
            else:
                negative_factors.append({
                    "factor": "Delivery Success",
                    "detail": f"Low delivery completion rate ({delivery_rate*100:.0f}%)",
                    "impact": "negative",
                    "score_contribution": "-10"
                })
            
            # Analyze transaction history
            freq = features.get("transaction_frequency", 0)
            if freq >= 20:
                positive_factors.append({
                    "factor": "Transaction History",
                    "detail": f"Strong transaction history ({freq} transactions)",
                    "impact": "positive",
                    "score_contribution": "+10"
                })
            elif freq >= 10:
                positive_factors.append({
                    "factor": "Transaction History",
                    "detail": f"Adequate transaction history ({freq} transactions)",
                    "impact": "neutral",
                    "score_contribution": "+5"
                })
            else:
                negative_factors.append({
                    "factor": "Transaction History",
                    "detail": f"Limited transaction history ({freq} transactions)",
                    "impact": "negative",
                    "score_contribution": "-5"
                })
            
            # Analyze customer retention
            repeat_ratio = features.get("repeat_customer_ratio", 0)
            if repeat_ratio >= 0.7:
                positive_factors.append({
                    "factor": "Customer Retention",
                    "detail": f"Strong customer loyalty ({repeat_ratio*100:.0f}% repeat customers)",
                    "impact": "positive",
                    "score_contribution": "+10"
                })
            elif repeat_ratio >= 0.4:
                positive_factors.append({
                    "factor": "Customer Retention",
                    "detail": f"Moderate customer loyalty ({repeat_ratio*100:.0f}% repeat customers)",
                    "impact": "neutral",
                    "score_contribution": "+5"
                })
            else:
                negative_factors.append({
                    "factor": "Customer Retention",
                    "detail": f"Low customer retention ({repeat_ratio*100:.0f}% repeat customers)",
                    "impact": "negative",
                    "score_contribution": "-5"
                })
            
            # Generate summary
            credit_score = prediction.get("credit_score", 0)
            if credit_score >= 70:
                summary = "Your credit score is strong, reflecting good payment behaviour and business stability."
            elif credit_score >= 50:
                summary = "Your credit score is moderate. There is room for improvement in several areas."
            else:
                summary = "Your credit score needs improvement. Focus on the negative factors identified below."
            
            return {
                "credit_score": credit_score,
                "risk_category": prediction.get("risk_category", "Unknown"),
                "summary": summary,
                "positive_factors": positive_factors,
                "negative_factors": negative_factors,
                "model_confidence": prediction.get("model_confidence", 0.0),
                "top_improvements": self._get_top_improvements(negative_factors),
            }
        except Exception as e:
            logger.error(f"Explainability generation failed: {e}")
            return self._default_explanation(prediction)
    
    def explain_fraud_detection(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Generate explanation for fraud detection."""
        try:
            fraud_prob = prediction.get("fraud_probability", 0)
            is_suspicious = prediction.get("is_suspicious", False)
            reasons = prediction.get("reasons", [])
            
            if is_suspicious:
                risk_level = prediction.get("risk_level", "Medium")
                summary = f"This transaction has been flagged as potentially suspicious (Risk Level: {risk_level})."
                explanation_type = "alert"
            else:
                summary = "This transaction appears normal and does not show suspicious patterns."
                explanation_type = "safe"
            
            return {
                "fraud_probability": fraud_prob,
                "is_suspicious": is_suspicious,
                "risk_level": prediction.get("risk_level", "Low"),
                "summary": summary,
                "reasons": reasons,
                "explanation_type": explanation_type,
                "model_confidence": prediction.get("model_confidence", 0.0),
            }
        except Exception as e:
            logger.error(f"Fraud explanation failed: {e}")
            return self._default_fraud_explanation(prediction)
    
    def explain_business_health(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Generate explanation for business health score."""
        try:
            health_score = prediction.get("health_score", 0)
            category = prediction.get("category", "Unknown")
            component_scores = prediction.get("component_scores", {})
            insights = prediction.get("insights", [])
            
            # Identify strongest and weakest areas
            if component_scores:
                strongest = max(component_scores.items(), key=lambda x: x[1])
                weakest = min(component_scores.items(), key=lambda x: x[1])
            else:
                strongest = ("N/A", 0)
                weakest = ("N/A", 0)
            
            summary = f"Your business health is rated as '{category}' with a score of {health_score}/100."
            
            return {
                "health_score": health_score,
                "category": category,
                "emoji": prediction.get("emoji", "⚪"),
                "summary": summary,
                "strongest_area": {
                    "component": strongest[0],
                    "score": strongest[1]
                },
                "weakest_area": {
                    "component": weakest[0],
                    "score": weakest[1]
                },
                "component_scores": component_scores,
                "insights": insights,
                "model_confidence": prediction.get("model_confidence", 0.0),
            }
        except Exception as e:
            logger.error(f"Health explanation failed: {e}")
            return self._default_health_explanation(prediction)
    
    def explain_loan_eligibility(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Generate explanation for loan eligibility."""
        try:
            status = prediction.get("status", "Unknown")
            eligibility_score = prediction.get("eligibility_score", 0)
            reasons = prediction.get("reasons", [])
            
            passed = [r for r in reasons if r.get("status") == "passed"]
            failed = [r for r in reasons if r.get("status") == "failed"]
            partial = [r for r in reasons if r.get("status") == "partial"]
            
            summary = f"Loan eligibility status: {status} (Score: {eligibility_score}/100)"
            
            if status == "Eligible":
                summary += ". You meet most criteria for loan approval."
            elif status == "Review":
                summary += ". Your application requires manual review."
            else:
                summary += ". You need to improve several criteria before applying."
            
            return {
                "status": status,
                "eligibility_score": eligibility_score,
                "summary": summary,
                "passed_criteria": len(passed),
                "failed_criteria": len(failed),
                "partial_criteria": len(partial),
                "details": reasons,
                "model_confidence": prediction.get("model_confidence", 0.0),
            }
        except Exception as e:
            logger.error(f"Loan eligibility explanation failed: {e}")
            return self._default_loan_explanation(prediction)
    
    def _get_top_improvements(self, negative_factors: List[Dict[str, Any]]) -> List[str]:
        """Get top improvement suggestions from negative factors."""
        improvements = []
        for factor in negative_factors[:3]:  # Top 3
            improvements.append(factor.get("factor", "Unknown"))
        return improvements
    
    def _default_explanation(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Default explanation when generation fails."""
        return {
            "credit_score": prediction.get("credit_score", 0),
            "risk_category": prediction.get("risk_category", "Unknown"),
            "summary": "Credit score explanation not available.",
            "positive_factors": [],
            "negative_factors": [],
            "model_confidence": 0.0,
            "top_improvements": [],
        }
    
    def _default_fraud_explanation(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Default fraud explanation."""
        return {
            "fraud_probability": prediction.get("fraud_probability", 0),
            "is_suspicious": False,
            "risk_level": "Low",
            "summary": "Fraud detection explanation not available.",
            "reasons": [],
            "explanation_type": "unknown",
            "model_confidence": 0.0,
        }
    
    def _default_health_explanation(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Default health explanation."""
        return {
            "health_score": prediction.get("health_score", 0),
            "category": prediction.get("category", "Unknown"),
            "emoji": "⚪",
            "summary": "Business health explanation not available.",
            "strongest_area": {"component": "N/A", "score": 0},
            "weakest_area": {"component": "N/A", "score": 0},
            "component_scores": {},
            "insights": [],
            "model_confidence": 0.0,
        }
    
    def _default_loan_explanation(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Default loan explanation."""
        return {
            "status": prediction.get("status", "Unknown"),
            "eligibility_score": prediction.get("eligibility_score", 0),
            "summary": "Loan eligibility explanation not available.",
            "passed_criteria": 0,
            "failed_criteria": 0,
            "partial_criteria": 0,
            "details": [],
            "model_confidence": 0.0,
        }