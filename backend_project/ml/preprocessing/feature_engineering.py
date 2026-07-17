from typing import Dict, Any, Optional, List
import logging
from datetime import datetime, timedelta
from statistics import mean, median

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Feature engineering pipeline for ML models."""
    
    def __init__(self):
        self.feature_names = [
            "payment_delay_days",
            "transaction_consistency",
            "delivery_success_rate",
            "avg_transaction_value",
            "transaction_frequency",
            "complaint_rate",
            "repeat_customer_ratio",
            "region_risk_level",
        ]
    
    def extract_features(self, profile: Dict[str, Any], transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract features from profile and transaction data."""
        try:
            if not transactions:
                return self._default_features(profile)
            
            # Calculate transaction-based features
            amounts = [float(t.get("amount", 0)) for t in transactions]
            payment_statuses = [t.get("payment_status", "Pending") for t in transactions]
            delivery_statuses = [t.get("delivery_completed", "No") for t in transactions]
            counterparties = [t.get("counterparty", "") for t in transactions]
            
            # Payment delay days (average)
            paid_count = sum(1 for status in payment_statuses if status == "Paid")
            late_count = sum(1 for status in payment_statuses if status in ["Late", "Defaulted"])
            total_paid = paid_count + late_count
            
            if total_paid > 0:
                # Estimate delay: 0 for paid, 15 for late, 30 for defaulted
                total_delay = sum(0 if s == "Paid" else 15 if s == "Late" else 30 for s in payment_statuses)
                payment_delay_days = total_delay / len(transactions)
            else:
                payment_delay_days = 7  # Default assumption
            
            # Transaction consistency (coefficient of variation)
            if len(amounts) > 1:
                avg_amount = mean(amounts)
                variance = sum((x - avg_amount) ** 2 for x in amounts) / len(amounts)
                std_dev = variance ** 0.5
                cv = std_dev / avg_amount if avg_amount > 0 else 1
                transaction_consistency = max(0, min(1, 1 - min(cv, 1)))
            else:
                transaction_consistency = 0.5 if len(amounts) == 1 else 0.0
            
            # Delivery success rate
            delivered_count = sum(1 for status in delivery_statuses if status == "Yes")
            delivery_success_rate = delivered_count / len(transactions) if transactions else 0
            
            # Average transaction value
            avg_transaction_value = mean(amounts) if amounts else 0
            
            # Transaction frequency (total count)
            transaction_frequency = len(transactions)
            
            # Complaint rate (inverse of delivery success as proxy)
            complaint_rate = 1 - delivery_success_rate
            
            # Repeat customer ratio
            unique_counterparties = len(set(counterparties))
            repeat_customer_ratio = min(1.0, unique_counterparties / max(1, len(transactions)))
            
            # Region risk level
            location = profile.get("location", "").lower()
            if location.startswith("dar"):
                region_risk_level = 2  # Lower risk for major city
            elif location.startswith("mwanza") or location.startswith("arusha"):
                region_risk_level = 2
            else:
                region_risk_level = 3  # Higher risk for other regions
            
            features = {
                "payment_delay_days": round(payment_delay_days, 1),
                "transaction_consistency": round(transaction_consistency, 3),
                "delivery_success_rate": round(delivery_success_rate, 3),
                "avg_transaction_value": round(avg_transaction_value, 2),
                "transaction_frequency": transaction_frequency,
                "complaint_rate": round(complaint_rate, 3),
                "repeat_customer_ratio": round(repeat_customer_ratio, 3),
                "region_risk_level": region_risk_level,
            }
            
            logger.info(f"Extracted features: {features}")
            return features
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return self._default_features(profile)
    
    def _default_features(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Return default features when no transactions exist."""
        return {
            "payment_delay_days": 7,
            "transaction_consistency": 0.0,
            "delivery_success_rate": 0.0,
            "avg_transaction_value": 0.0,
            "transaction_frequency": 0,
            "complaint_rate": 0.0,
            "repeat_customer_ratio": 0.0,
            "region_risk_level": 3,
        }
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate that all required features are present."""
        return all(feature in features for feature in self.feature_names)
    
    def get_feature_names(self) -> List[str]:
        """Get list of feature names."""
        return self.feature_names.copy()
    
    def prepare_for_credit_risk(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare features specifically for credit risk model."""
        return {
            "payment_delay_days": features.get("payment_delay_days", 0),
            "transaction_consistency": features.get("transaction_consistency", 0),
            "delivery_success_rate": features.get("delivery_success_rate", 0),
            "avg_transaction_value": features.get("avg_transaction_value", 0),
            "transaction_frequency": features.get("transaction_frequency", 0),
            "complaint_rate": features.get("complaint_rate", 0),
            "repeat_customer_ratio": features.get("repeat_customer_ratio", 0),
            "region_risk_level": features.get("region_risk_level", 3),
        }
    
    def prepare_for_fraud_detection(self, features: Dict[str, Any], transaction: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare features specifically for fraud detection model."""
        return {
            "amount": transaction.get("amount", 0),
            "counterparty": transaction.get("counterparty", ""),
            "payment_date": transaction.get("payment_date", ""),
            "transaction_frequency": features.get("transaction_frequency", 0),
            "avg_transaction_value": features.get("avg_transaction_value", 0),
        }
    
    def prepare_for_business_health(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare features specifically for business health model."""
        return {
            "transaction_frequency": features.get("transaction_frequency", 0),
            "delivery_success_rate": features.get("delivery_success_rate", 0),
            "payment_delay_days": features.get("payment_delay_days", 0),
            "repeat_customer_ratio": features.get("repeat_customer_ratio", 0),
            "avg_transaction_value": features.get("avg_transaction_value", 0),
            "transaction_consistency": features.get("transaction_consistency", 0),
        }