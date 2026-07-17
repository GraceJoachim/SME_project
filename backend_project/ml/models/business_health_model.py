from typing import Dict, Any, Optional
import logging
from datetime import datetime

from ml.registry.base_model import BaseModel

logger = logging.getLogger(__name__)


class BusinessHealthModel(BaseModel):
    """Business health scoring engine using rule-based assessment."""
    
    def __init__(self):
        self.weights = {
            "revenue_growth": 0.25,
            "cash_flow": 0.20,
            "customer_growth": 0.15,
            "supplier_stability": 0.15,
            "payment_behaviour": 0.15,
            "business_continuity": 0.10,
        }
    
    def validate_features(self, features: Dict[str, Any]) -> bool:
        """Validate required features for business health."""
        required = [
            "transaction_frequency",
            "delivery_success_rate",
            "payment_delay_days",
            "repeat_customer_ratio",
            "avg_transaction_value",
        ]
        return all(feature in features for feature in required)
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate business health score."""
        try:
            scores = {}
            
            # Revenue growth (based on transaction frequency and value trends)
            freq = features.get("transaction_frequency", 0)
            avg_amount = features.get("avg_transaction_value", 0)
            scores["revenue_growth"] = self._score_revenue_growth(freq, avg_amount)
            
            # Cash flow (based on payment timeliness)
            delay_days = features.get("payment_delay_days", 0)
            scores["cash_flow"] = self._score_cash_flow(delay_days)
            
            # Customer growth (based on repeat customer ratio)
            repeat_ratio = features.get("repeat_customer_ratio", 0)
            scores["customer_growth"] = self._score_customer_growth(repeat_ratio)
            
            # Supplier stability (based on delivery success)
            delivery_rate = features.get("delivery_success_rate", 0)
            scores["supplier_stability"] = self._score_supplier_stability(delivery_rate)
            
            # Payment behaviour (based on payment delays)
            scores["payment_behaviour"] = self._score_payment_behaviour(delay_days)
            
            # Business continuity (based on transaction consistency)
            consistency = features.get("transaction_consistency", 0)
            scores["business_continuity"] = self._score_business_continuity(consistency)
            
            # Calculate weighted overall score
            overall_score = sum(scores[key] * self.weights[key] for key in scores)
            overall_score = round(max(0, min(100, overall_score)), 1)
            
            # Determine health category
            if overall_score >= 80:
                category = "Excellent"
                emoji = "🟢"
            elif overall_score >= 65:
                category = "Good"
                emoji = "🟡"
            elif overall_score >= 50:
                category = "Average"
                emoji = "🟠"
            elif overall_score >= 35:
                category = "Weak"
                emoji = "🔴"
            else:
                category = "Critical"
                emoji = "⚫"
            
            # Generate insights
            insights = self._generate_insights(scores, features)
            
            return {
                "health_score": overall_score,
                "category": category,
                "emoji": emoji,
                "component_scores": {k: round(v, 1) for k, v in scores.items()},
                "insights": insights,
                "model_confidence": 0.75,
            }
        except Exception as e:
            logger.error(f"Business health calculation failed: {e}")
            return self._default_health_score()
    
    def _score_revenue_growth(self, frequency: int, avg_amount: float) -> float:
        """Score revenue growth (0-100)."""
        score = 50
        
        # Transaction frequency indicates activity level
        if frequency >= 30:
            score += 30
        elif frequency >= 20:
            score += 20
        elif frequency >= 10:
            score += 10
        elif frequency >= 5:
            score += 5
        else:
            score -= 20
        
        # Average transaction value indicates business scale
        if avg_amount >= 5000000:  # 5M TZS
            score += 20
        elif avg_amount >= 2000000:  # 2M TZS
            score += 15
        elif avg_amount >= 1000000:  # 1M TZS
            score += 10
        elif avg_amount > 0:
            score += 5
        
        return max(0, min(100, score))
    
    def _score_cash_flow(self, delay_days: int) -> float:
        """Score cash flow health based on payment delays."""
        if delay_days <= 3:
            return 95
        elif delay_days <= 7:
            return 80
        elif delay_days <= 15:
            return 65
        elif delay_days <= 30:
            return 50
        else:
            return 30
    
    def _score_customer_growth(self, repeat_ratio: float) -> float:
        """Score customer growth based on repeat customer ratio."""
        # repeat_ratio is 0-1
        return min(100, repeat_ratio * 100 + 20)
    
    def _score_supplier_stability(self, delivery_rate: float) -> float:
        """Score supplier stability based on delivery success."""
        # delivery_rate is 0-1
        return min(100, delivery_rate * 100)
    
    def _score_payment_behaviour(self, delay_days: int) -> float:
        """Score payment behaviour."""
        if delay_days <= 7:
            return 90
        elif delay_days <= 15:
            return 75
        elif delay_days <= 30:
            return 60
        else:
            return 40
    
    def _score_business_continuity(self, consistency: float) -> float:
        """Score business continuity based on transaction consistency."""
        # consistency is 0-1
        return min(100, consistency * 100 + 10)
    
    def _generate_insights(self, scores: Dict[str, float], features: Dict[str, Any]) -> list:
        """Generate actionable insights based on scores."""
        insights = []
        
        if scores["revenue_growth"] < 50:
            insights.append({
                "area": "Revenue",
                "status": "needs_attention",
                "message": "Increase transaction frequency and value to improve revenue growth score"
            })
        else:
            insights.append({
                "area": "Revenue",
                "status": "positive",
                "message": "Strong revenue growth indicators"
            })
        
        if scores["cash_flow"] < 60:
            insights.append({
                "area": "Cash Flow",
                "status": "needs_attention",
                "message": "Reduce payment delays to improve cash flow health"
            })
        else:
            insights.append({
                "area": "Cash Flow",
                "status": "positive",
                "message": "Healthy cash flow management"
            })
        
        if scores["customer_growth"] < 50:
            insights.append({
                "area": "Customer Base",
                "status": "needs_attention",
                "message": "Focus on building repeat customer relationships"
            })
        else:
            insights.append({
                "area": "Customer Base",
                "status": "positive",
                "message": "Strong customer retention"
            })
        
        return insights
    
    def _default_health_score(self) -> Dict[str, Any]:
        """Return default health score when calculation fails."""
        return {
            "health_score": 0,
            "category": "Unrated",
            "emoji": "⚪",
            "component_scores": {},
            "insights": [],
            "model_confidence": 0.0,
        }
    
    def get_model_info(self) -> Dict[str, str]:
        """Return model metadata."""
        return {
            "name": "Business Health Model",
            "version": "1.0",
            "type": "Rule-based scoring engine",
            "components": "6 health indicators",
            "status": "active",
        }