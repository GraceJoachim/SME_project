from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score

from dataset_preparation import PreparedDataset


def _positive_class_scores(model: Any, X):
    if hasattr(model, "predict_proba"):
        return model.predict_proba(X)[:, 1]
    if hasattr(model, "decision_function"):
        return model.decision_function(X)
    return model.predict(X)


def evaluate_models(models: dict[str, Any], prepared: PreparedDataset) -> tuple[pd.DataFrame, dict[str, Any]]:
    rows = []
    confusion_matrices = {}

    for name, model in models.items():
        y_pred = model.predict(prepared.X_test)
        y_score = _positive_class_scores(model, prepared.X_test)
        rows.append(
            {
                "model": name,
                "accuracy": accuracy_score(prepared.y_test, y_pred),
                "precision": precision_score(prepared.y_test, y_pred, zero_division=0),
                "recall": recall_score(prepared.y_test, y_pred, zero_division=0),
                "f1_score": f1_score(prepared.y_test, y_pred, zero_division=0),
                "roc_auc": roc_auc_score(prepared.y_test, y_score),
            }
        )
        confusion_matrices[name] = confusion_matrix(prepared.y_test, y_pred).tolist()

    comparison = pd.DataFrame(rows).sort_values(["roc_auc", "f1_score"], ascending=False).reset_index(drop=True)
    return comparison, confusion_matrices
