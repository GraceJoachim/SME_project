from typing import Dict, Optional, Any
import logging
from pathlib import Path

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class ModelRegistry:
    """Central registry for all ML models."""
    
    def __init__(self):
        self._models: Dict[str, BaseModel] = {}
        self._model_info: Dict[str, Dict[str, Any]] = {}
    
    def register(self, name: str, model: BaseModel, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Register a model in the registry."""
        self._models[name] = model
        self._model_info[name] = metadata or {}
        logger.info(f"Registered model: {name}")
    
    def get(self, name: str) -> Optional[BaseModel]:
        """Get a model by name."""
        return self._models.get(name)
    
    def get_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get model metadata."""
        return self._model_info.get(name)
    
    def list_models(self) -> list:
        """List all registered model names."""
        return list(self._models.keys())
    
    def predict(self, name: str, features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Run prediction using a specific model."""
        model = self._models.get(name)
        if not model:
            logger.error(f"Model {name} not found in registry")
            return None
        
        try:
            if not model.validate_features(features):
                logger.warning(f"Feature validation failed for model {name}")
                return None
            return model.predict(features)
        except Exception as e:
            logger.error(f"Prediction failed for model {name}: {e}")
            return None
    
    def predict_all(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Run predictions using all registered models."""
        results = {}
        for name in self._models:
            result = self.predict(name, features)
            if result:
                results[name] = result
        return results


# Global registry instance
registry = ModelRegistry()