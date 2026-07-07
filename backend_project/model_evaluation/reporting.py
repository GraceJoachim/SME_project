from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def classify_credit_risk(default_probability: float) -> str:
    if default_probability < 0.30:
        return "Low risk"
    if default_probability < 0.60:
        return "Medium risk"
    return "High risk"


def estimate_default_probability(model: Any, row: np.ndarray) -> float:
    if hasattr(model, "predict_proba"):
        return float(model.predict_proba(row)[0, 0])
    prediction = int(model.predict(row)[0])
    return 0.25 if prediction == 1 else 0.75


def feature_importance(model: Any, feature_names: list[str]) -> pd.DataFrame:
    if hasattr(model, "feature_importances_"):
        values = model.feature_importances_
    elif hasattr(model, "coef_"):
        values = np.abs(model.coef_[0])
    else:
        values = np.zeros(len(feature_names))

    return (
        pd.DataFrame({"feature": feature_names, "importance": values})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def save_evaluation_plots(comparison: pd.DataFrame, importances: pd.DataFrame, output_dir) -> None:
    """Persist research-grade comparison and explainability charts when plotting libs exist."""
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
    except Exception:
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(10, 5))
    metrics = comparison.melt(id_vars="model", value_vars=["accuracy", "precision", "recall", "f1_score", "roc_auc"])
    sns.barplot(data=metrics, x="model", y="value", hue="variable")
    plt.xticks(rotation=20, ha="right")
    plt.ylim(0, 1)
    plt.title("SME Credit Risk Model Comparison")
    plt.tight_layout()
    plt.savefig(output_dir / "model_comparison.png", dpi=160)
    plt.close()

    top_features = importances.head(12)
    plt.figure(figsize=(9, 6))
    sns.barplot(data=top_features, x="importance", y="feature")
    plt.title("Top Credit Risk Feature Importances")
    plt.tight_layout()
    plt.savefig(output_dir / "feature_importance.png", dpi=160)
    plt.close()
