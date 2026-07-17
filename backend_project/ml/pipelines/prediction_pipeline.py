from typing import Dict, Any, Optional, List
import logging
from datetime import datetime

from ml.registry.model_registry import registry
from ml.preprocessing.feature_engineering import FeatureEngineer
from ml.explainability.explainability import ExplainabilityEngine

logger = logging.getLogger(__name__)


class PredictionPipeline:
    """End-to-end prediction pipeline for all models."""
    
    def __init__(self):
        self.feature_engineer = FeatureEngineer()
        self.explainability_engine = ExplainabilityEngine()
        self.pipeline_timestamp = None
    
    def run_full_pipeline(self, profile: Dict[str, Any], transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Run complete prediction pipeline for an SME."""
        try:
            self.pipeline_timestamp = datetime.utcnow().isoformat()
            logger.info(f"Starting prediction pipeline at {self.pipeline_timestamp}")
            
            # Step 1: Extract features
            features = self.feature_engineer.extract_features(profile, transactions)
            logger.info(f"Features extracted: {features}")
            
            # Step 2: Run all model predictions
            results = {
                "timestamp": self.pipeline_timestamp,
                "features": features,
                "models": {},
                "explanations": {},
            }
            
            # Credit Risk Model
            credit_risk_result = registry.predict("credit_risk", features)
            if credit_risk_result:
                results["models"]["credit_risk"] = credit_risk_result
                results["explanations"]["credit_risk"] = self.explainability_engine.explain_credit_score(
                    credit_risk_result, features
                )
            
            # Fraud Detection Model (run on each transaction)
            fraud_results = []
            for transaction in transactions[:5]:  # Check last 5 transactions
                fraud_features = self.feature_engineer.prepare_for_fraud_detection(features, transaction)
                fraud_result = registry.predict("fraud_detection", fraud_features)
                if fraud_result:
                    fraud_result["transaction_id"] = transaction.get("id")
                    fraud_result["counterparty"] = transaction.get("counterparty")
                    fraud_result["amount"] = transaction.get("amount")
                    fraud_results.append(fraud_result)
            
            results["models"]["fraud_detection"] = {
                "transaction_checks": fraud_results,
                "suspicious_count": sum(1 for f in fraud_results if f.get("is_suspicious")),
                "high_risk_count": sum(1 for f in fraud_results if f.get("risk_level") == "High"),
            }
            
            # Business Health Model
            health_features = self.feature_engineer.prepare_for_business_health(features)
            health_result = registry.predict("business_health", health_features)
            if health_result:
                results["models"]["business_health"] = health_result
                results["explanations"]["business_health"] = self.explainability_engine.explain_business_health(
                    health_result
                )
            
            # Loan Eligibility Model
            loan_features = {
                "credit_score": credit_risk_result.get("credit_score", 0) if credit_risk_result else 0,
                "health_score": health_result.get("health_score", 0) if health_result else 0,
                "median_transaction_value": self._calculate_median_transaction(transactions),
                "transaction_count": len(transactions),
                "monthly_revenue": self._estimate_monthly_revenue(transactions),
            }
            loan_result = registry.predict("loan_eligibility", loan_features)
            if loan_result:
                results["models"]["loan_eligibility"] = loan_result
                results["explanations"]["loan_eligibility"] = self.explainability_engine.explain_loan_eligibility(
                    loan_result
                )
            
            # Recommendation Engine
            recommendation_result = registry.predict("recommendation_engine", features)
            if recommendation_result:
                results["models"]["recommendations"] = recommendation_result
            
            # Summary
            results["summary"] = self._generate_summary(results)
            
            logger.info("Prediction pipeline completed successfully")
            return results
            
        except Exception as e:
            logger.error(f"Prediction pipeline failed: {e}")
            return self._default_pipeline_result()
    
    def _calculate_median_transaction(self, transactions: List[Dict[str, Any]]) -> float:
        """Calculate median transaction value."""
        if not transactions:
            return 0.0
        
        amounts = sorted([float(t.get("amount", 0)) for t in transactions])
        n = len(amounts)
        
        if n % 2 == 0:
            return (amounts[n // 2 - 1] + amounts[n // 2]) / 2
        else:
            return amounts[n // 2]
    
    def _estimate_monthly_revenue(self, transactions: List[Dict[str, Any]]) -> float:
        """Estimate monthly revenue from transactions."""
        if not transactions:
            return 0.0
        
        # Simple estimation: total amount / number of months
        # Assuming transactions span roughly 6 months
        total_amount = sum(float(t.get("amount", 0)) for t in transactions)
        months = max(1, len(transactions) / 5)  # Assume ~5 transactions per month
        return total_amount / months
    
    def _generate_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary of all model results."""
        try:
            credit_risk = results.get("models", {}).get("credit_risk", {})
            business_health = results.get("models", {}).get("business_health", {})
            loan_eligibility = results.get("models", {}).get("loan_eligibility", {})
            fraud_detection = results.get("models", {}).get("fraud_detection", {})
            
            credit_score = credit_risk.get("credit_score", 0)
            health_score = business_health.get("health_score", 0)
            loan_status = loan_eligibility.get("status", "Unknown")
            suspicious_count = fraud_detection.get("suspicious_count", 0)
            
            # Overall risk assessment
            if credit_score >= 70 and health_score >= 65:
                overall_risk = "Low"
                color = "green"
            elif credit_score >= 50 and health_score >= 40:
                overall_risk = "Medium"
                color = "yellow"
            else:
                overall_risk = "High"
                color = "red"
            
            # Key highlights
            highlights = []
            
            if credit_score >= 70:
                highlights.append("Strong credit score")
            elif credit_score < 50:
                highlights.append("Credit score needs improvement")
            
            if suspicious_count > 0:
                highlights.append(f"{suspicious_count} suspicious transaction(s) detected")
            
            if loan_status == "Eligible":
                highlights.append("Eligible for loan")
            elif loan_status == "Needs attention":
                highlights.append("Does not meet loan eligibility criteria")
            
            return {
                "overall_risk": overall_risk,
                "risk_color": color,
                "credit_score": credit_score,
                "health_score": health_score,
                "loan_status": loan_status,
                "suspicious_transactions": suspicious_count,
                "highlights": highlights,
                "recommendation_count": results.get("models", {}).get("recommendations", {}).get("total_count", 0),
            }
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return {"overall_risk": "Unknown", "highlights": []}
    
    def _default_pipeline_result(self) -> Dict[str, Any]:
        """Return default result when pipeline fails."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "features": {},
            "models": {},
            "explanations": {},
            "summary": {
                "overall_risk": "Unknown",
                "highlights": ["Pipeline execution failed"],
            },
        }