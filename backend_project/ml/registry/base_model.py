from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class BaseModel(ABC):
    """Base interface for all ML models in the ecosystem."""
    
    @abstractmethod
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Run prediction on input features."""
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        pass
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate that required features are present."""
        return True