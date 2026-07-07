from __future__ import annotations

import numpy as np
import pandas as pd

from data_ingestion import IngestedData


TZS_RATES = {
    "TZS": 1.0,
    "TSh": 1.0,
    "KES": 18.5,
    "USD": 2600.0,
}


def _standardize_currency(df: pd.DataFrame, amount_col: str) -> pd.DataFrame:
    frame = df.copy()
    if "currency" not in frame.columns:
        frame["currency"] = "TZS"
    rates = frame["currency"].fillna("TZS").map(TZS_RATES).fillna(1.0)
    frame[amount_col] = pd.to_numeric(frame[amount_col], errors="coerce") * rates
    frame["currency"] = "TZS"
    return frame


def _clip_outliers_iqr(df: pd.DataFrame, amount_col: str, group_col: str = "sme_id") -> pd.DataFrame:
    frame = df.copy()
    clipped = []
    for _, group in frame.groupby(group_col, dropna=False):
        values = group[amount_col].abs()
        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        upper = q3 + 3.0 * iqr if iqr > 0 else values.max()
        group[amount_col] = group[amount_col].clip(lower=-upper, upper=upper)
        clipped.append(group)
    return pd.concat(clipped, ignore_index=True) if clipped else frame


def preprocess_transactions(df: pd.DataFrame, amount_col: str = "amount") -> pd.DataFrame:
    frame = df.copy()
    frame = frame.drop_duplicates()
    frame["sme_id"] = frame["sme_id"].astype(str)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce")
    frame[amount_col] = pd.to_numeric(frame[amount_col], errors="coerce")
    frame = _standardize_currency(frame, amount_col)
    frame[amount_col] = frame.groupby("sme_id")[amount_col].transform(lambda s: s.fillna(s.median()))
    frame[amount_col] = frame[amount_col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    frame = frame.dropna(subset=["sme_id", "timestamp"])
    frame["year"] = frame["timestamp"].dt.year
    frame["month"] = frame["timestamp"].dt.month
    frame["quarter"] = frame["timestamp"].dt.quarter
    frame["day_of_week"] = frame["timestamp"].dt.dayofweek
    frame["month_period"] = frame["timestamp"].dt.to_period("M").astype(str)
    frame["is_inflow"] = (frame[amount_col] > 0).astype(int)
    frame["is_outflow"] = (frame[amount_col] < 0).astype(int)
    return _clip_outliers_iqr(frame, amount_col)


def preprocess_supply_chain(df: pd.DataFrame) -> pd.DataFrame:
    frame = df.copy().drop_duplicates()
    frame["sme_id"] = frame["sme_id"].astype(str)
    for col in ["invoice_date", "due_date", "payment_date"]:
        frame[col] = pd.to_datetime(frame[col], errors="coerce")
    for col in ["invoice_amount", "paid_amount"]:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
        frame = _standardize_currency(frame, col)
        frame[col] = frame.groupby("sme_id")[col].transform(lambda s: s.fillna(s.median()))
        frame[col] = frame[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    frame["delivery_completed"] = frame["delivery_completed"].fillna(0).astype(int)
    frame = frame.dropna(subset=["sme_id", "invoice_date", "due_date"])
    frame["payment_delay_days"] = (frame["payment_date"] - frame["due_date"]).dt.days.fillna(999).clip(lower=0)
    frame["paid_ratio"] = (frame["paid_amount"] / frame["invoice_amount"].replace(0, np.nan)).fillna(0.0).clip(0, 1)
    frame["month_period"] = frame["invoice_date"].dt.to_period("M").astype(str)
    return frame


def preprocess_all_sources(data: IngestedData) -> IngestedData:
    identity = data.identity_metadata.copy()
    if not identity.empty:
        identity = identity.drop_duplicates(subset=["sme_id"])
        identity["sme_id"] = identity["sme_id"].astype(str)
        if "nida_verified" in identity.columns:
            identity["nida_verified"] = identity["nida_verified"].fillna(0).astype(int)

    return IngestedData(
        bank_statements=preprocess_transactions(data.bank_statements),
        mobile_money=preprocess_transactions(data.mobile_money),
        supply_chain=preprocess_supply_chain(data.supply_chain),
        identity_metadata=identity,
    )
