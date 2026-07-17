from typing import Dict, Any, Optional
import logging
from pathlib import Path

from ml.registry.base_model import BaseModel
from ml.registry.model_registry import registry
from ml.models.credit_risk_model import CreditRiskModel
from ml.models.fraud_detection_model import FraudDetectionModel
from ml.models.business_health_model import BusinessHealthModel
from ml.models.loan_eligibility_model import LoanEligibilityModel
from ml.models.recommendation_engine import RecommendationEngine

logger = logging.getLogger(__name__)


class ModelLoader:
    """Loads and registers all ML models."""
    
    def __init__(self, base_path: str = "ml/trained_models"):
        self.base_path = Path(base_path)
        self.models_loaded = False
    
    def load_all_models(self) -> Dict[str, BaseModel]:
        """Load all models and register them."""
        if self.models_loaded:
            return registry.list_models()
        
        try:
            # Credit Risk Model
            credit_risk_model = CreditRiskModel(
                model_path=str(self.base_path / "credit_risk.pkl"),
                scaler_path=str(self.base_path / "scaler.pkl")
            )
            registry.register(
                "credit_risk",
                credit_risk_model,
                {
                    "name": "Credit Risk Model",
                    "version": "2.0",
                    "description": "Predicts probability of default and credit score",
                }
            )
            
            # Fraud Detection Model
            fraud_detection_model = FraudDetectionModel(
                model_path=str(self.base_path / "fraud_detector.pkl")
            )
            registry.register(
                "fraud_detection",
                fraud_detection_model,
                {
                    "name": "Fraud Detection Model",
                    "version": "1.0",
                    "description": "Detects anomalous and suspicious transactions",
                }
            )
            
            # Business Health Model
            business_health_model = BusinessHealthModel()
            registry.register(
                "business_health",
                business_health_model,
                {
                    "name": "Business Health Model",
                    "version": "1.0",
                    "description": "Assesses overall business health",
                }
            )
            
            # Loan Eligibility Model
            loan_eligibility_model = LoanEligibilityModel()
            registry.register(
                "loan_eligibility",
                loan_eligibility_model,
                {
                    "name": "Loan Eligibility Model",
                    "version": "1.0",
                    "description": "Determines loan eligibility and amount",
                }
            )
            
            # Recommendation Engine
            recommendation_engine = RecommendationEngine()
            registry.register(
                "recommendation_engine",
                recommendation_engine,
                {
                    "name": "Recommendation Engine",
                    "version": "1.0",
                    "description": "Generates actionable recommendations",
                }
            )
            
            self.models_loaded = True
            logger.info(f"Successfully loaded {len(registry.list_models())} models")
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
        
        return registry.list_models()
    
    def get_registry(self):
        """Get the model registry instance."""
        return registry
    
    def reload_models(self):
        """Reload all models (useful after training)."""
        self.models_loaded = False
        registry._models.clear()
        registry._model_info.clear()
        return self.load_all_models()


# Global model loader instance
model_loader = ModelLoader()