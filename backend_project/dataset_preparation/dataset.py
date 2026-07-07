from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


@dataclass
class PreparedDataset:
    X_train: np.ndarray
    X_test: np.ndarray
    y_train: np.ndarray
    y_test: np.ndarray
    feature_names: list[str]
    scaler: StandardScaler
    dataset: pd.DataFrame


def create_creditworthiness_target(features: pd.DataFrame) -> pd.Series:
    """Create a transparent binary target from engineered behavioral signals."""
    score = (
        0.24 * features["cash_flow_stability_index"]
        + 0.20 * features["savings_ratio"].clip(0, 1)
        + 0.20 * features["supply_chain_payment_reliability_score"]
        + 0.14 * features["business_activity_consistency_score"]
        + 0.10 * (1 - features["customer_vendor_dependency_ratio"].clip(0, 1))
        + 0.12 * (1 - (features["debt_to_income_ratio"] / 2).clip(0, 1))
    )
    threshold = score.quantile(0.42)
    return (score >= threshold).astype(int)


def prepare_dataset(
    features: pd.DataFrame,
    target: Optional[pd.Series] = None,
    test_size: float = 0.25,
    random_state: int = 42,
) -> PreparedDataset:
    dataset = features.copy()
    dataset["creditworthiness"] = target if target is not None else create_creditworthiness_target(dataset)
    non_feature_cols = {"sme_id", "creditworthiness"}
    feature_names = [col for col in dataset.columns if col not in non_feature_cols]
    X = dataset[feature_names].astype(float).to_numpy()
    y = dataset["creditworthiness"].astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    return PreparedDataset(
        X_train=X_train_scaled,
        X_test=X_test_scaled,
        y_train=y_train,
        y_test=y_test,
        feature_names=feature_names,
        scaler=scaler,
        dataset=dataset,
    )
