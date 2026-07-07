from __future__ import annotations

import numpy as np
import pandas as pd

from data_ingestion import IngestedData


def _financial_features(transactions: pd.DataFrame) -> pd.DataFrame:
    frame = transactions.copy()
    monthly = (
        frame.groupby(["sme_id", "month_period"])
        .agg(
            monthly_income=("amount", lambda s: s[s > 0].sum()),
            monthly_expenses=("amount", lambda s: abs(s[s < 0].sum())),
            transaction_frequency=("amount", "size"),
        )
        .reset_index()
    )
    monthly["net_cash_flow"] = monthly["monthly_income"] - monthly["monthly_expenses"]

    features = (
        monthly.groupby("sme_id")
        .agg(
            average_monthly_income=("monthly_income", "mean"),
            average_monthly_expenses=("monthly_expenses", "mean"),
            income_volatility=("monthly_income", "std"),
            cash_flow_volatility=("net_cash_flow", "std"),
            transaction_frequency=("transaction_frequency", "mean"),
            active_months=("month_period", "nunique"),
        )
        .fillna(0.0)
        .reset_index()
    )
    features["cash_flow_stability_index"] = 1.0 / (
        1.0 + features["cash_flow_volatility"] / (features["average_monthly_income"] + 1.0)
    )
    features["savings_ratio"] = (
        (features["average_monthly_income"] - features["average_monthly_expenses"])
        / (features["average_monthly_income"] + 1.0)
    ).clip(-1, 1)
    features["business_activity_consistency_score"] = (
        features["active_months"] / max(1, monthly["month_period"].nunique())
    ).clip(0, 1)
    return features.drop(columns=["income_volatility", "cash_flow_volatility"])


def _debt_features(bank: pd.DataFrame) -> pd.DataFrame:
    frame = bank.copy()
    debt_mask = frame.get("description", "").astype(str).str.contains("loan|debt|repay", case=False, na=False)
    debt = (
        frame.loc[debt_mask]
        .assign(debt_payment=lambda d: d["amount"].abs())
        .groupby("sme_id")
        .agg(monthly_debt_service=("debt_payment", "mean"))
        .reset_index()
    )
    return debt


def _supply_chain_features(supply: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        supply.groupby("sme_id")
        .agg(
            average_payment_delay_days=("payment_delay_days", "mean"),
            on_time_payment_rate=("payment_delay_days", lambda s: (s <= 3).mean()),
            paid_ratio=("paid_ratio", "mean"),
            delivery_success_rate=("delivery_completed", "mean"),
            invoice_count=("invoice_id", "nunique"),
            customer_count=("customer_id", "nunique"),
            vendor_count=("vendor_id", "nunique"),
        )
        .fillna(0.0)
        .reset_index()
    )

    customer_share = (
        supply.groupby(["sme_id", "customer_id"])["invoice_amount"].sum().groupby("sme_id").max()
        / supply.groupby("sme_id")["invoice_amount"].sum()
    ).rename("largest_customer_revenue_share")
    vendor_share = (
        supply.groupby(["sme_id", "vendor_id"])["invoice_amount"].sum().groupby("sme_id").max()
        / supply.groupby("sme_id")["invoice_amount"].sum()
    ).rename("largest_vendor_dependency_share")

    grouped = grouped.merge(customer_share.reset_index(), on="sme_id", how="left")
    grouped = grouped.merge(vendor_share.reset_index(), on="sme_id", how="left")
    grouped["supply_chain_payment_reliability_score"] = (
        0.45 * grouped["on_time_payment_rate"]
        + 0.35 * grouped["paid_ratio"]
        + 0.20 * grouped["delivery_success_rate"]
    ).clip(0, 1)
    grouped["customer_vendor_dependency_ratio"] = (
        0.5 * grouped["largest_customer_revenue_share"].fillna(0.0)
        + 0.5 * grouped["largest_vendor_dependency_share"].fillna(0.0)
    ).clip(0, 1)
    return grouped


def build_feature_matrix(data: IngestedData) -> pd.DataFrame:
    transactions = pd.concat([data.bank_statements, data.mobile_money], ignore_index=True)
    financial = _financial_features(transactions)
    debt = _debt_features(data.bank_statements)
    supply = _supply_chain_features(data.supply_chain)

    features = financial.merge(debt, on="sme_id", how="left").merge(supply, on="sme_id", how="left")
    if not data.identity_metadata.empty:
        identity = data.identity_metadata.copy()
        numeric_identity = identity.select_dtypes(include=[np.number]).columns.tolist()
        keep_cols = ["sme_id"] + [col for col in numeric_identity if col != "sme_id"]
        features = features.merge(identity[keep_cols], on="sme_id", how="left")

    features["monthly_debt_service"] = features["monthly_debt_service"].fillna(0.0)
    features["debt_to_income_ratio"] = (
        features["monthly_debt_service"] / (features["average_monthly_income"] + 1.0)
    ).clip(0, 2)

    features = features.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    numeric_cols = features.select_dtypes(include=[np.number]).columns
    features[numeric_cols] = features[numeric_cols].astype(float)
    return features
