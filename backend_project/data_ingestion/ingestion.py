from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class IngestedData:
    bank_statements: pd.DataFrame
    mobile_money: pd.DataFrame
    supply_chain: pd.DataFrame
    identity_metadata: pd.DataFrame


def _read_table(path: str | Path) -> pd.DataFrame:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(file_path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(file_path)
    raise ValueError(f"Unsupported file type for {file_path}. Use CSV or Excel.")


def load_bank_statement(path: str | Path) -> pd.DataFrame:
    """Load CSV/Excel bank statements into a DataFrame."""
    return _read_table(path)


def load_mobile_money_transactions(path: str | Path) -> pd.DataFrame:
    """Load structured M-Pesa, Airtel Money, or Tigo Pesa exports."""
    return _read_table(path)


def load_supply_chain_transactions(path: str | Path) -> pd.DataFrame:
    """Load invoice, payment, and delivery transaction records."""
    return _read_table(path)


def ingest_all_sources(
    bank_statement_path: Optional[str | Path] = None,
    mobile_money_path: Optional[str | Path] = None,
    supply_chain_path: Optional[str | Path] = None,
    identity_metadata_path: Optional[str | Path] = None,
    synthetic_smes: int = 250,
    random_state: int = 42,
) -> IngestedData:
    """Load all sources, or generate synthetic research data if paths are absent."""
    if bank_statement_path and mobile_money_path and supply_chain_path:
        identity = _read_table(identity_metadata_path) if identity_metadata_path else pd.DataFrame()
        return IngestedData(
            bank_statements=load_bank_statement(bank_statement_path),
            mobile_money=load_mobile_money_transactions(mobile_money_path),
            supply_chain=load_supply_chain_transactions(supply_chain_path),
            identity_metadata=identity,
        )

    return generate_synthetic_sme_data(n_smes=synthetic_smes, random_state=random_state)


def generate_synthetic_sme_data(n_smes: int = 250, random_state: int = 42) -> IngestedData:
    """Create reproducible Tanzania SME-like financial data for research experiments."""
    rng = np.random.default_rng(random_state)
    sme_ids = [f"SME-{i:04d}" for i in range(1, n_smes + 1)]
    sectors = np.array(["retail", "agriculture", "transport", "manufacturing", "services"])
    regions = np.array(["Dar es Salaam", "Arusha", "Mwanza", "Dodoma", "Mbeya", "Zanzibar"])
    start = pd.Timestamp("2025-01-01")
    months = pd.period_range(start, periods=12, freq="M")

    bank_rows = []
    mobile_rows = []
    supply_rows = []
    identity_rows = []

    for sme_id in sme_ids:
        sector = rng.choice(sectors)
        region = rng.choice(regions)
        quality = rng.beta(4, 2)
        monthly_income_base = rng.lognormal(mean=15.0, sigma=0.45)
        expense_ratio = rng.uniform(0.48, 0.92)
        debt_ratio = rng.uniform(0.05, 0.65)
        vendor_concentration = rng.uniform(0.15, 0.78)
        customer_concentration = rng.uniform(0.12, 0.82)

        identity_rows.append(
            {
                "sme_id": sme_id,
                "region": region,
                "sector": sector,
                "nida_verified": int(rng.random() < 0.88),
                "business_age_months": int(rng.integers(8, 96)),
            }
        )

        for month in months:
            income = monthly_income_base * rng.normal(1.0, 0.16 + (1 - quality) * 0.2)
            expenses = income * expense_ratio * rng.normal(1.0, 0.12)
            debt_payment = income * debt_ratio * rng.uniform(0.05, 0.18)
            days_in_month = month.days_in_month
            txn_count = max(5, int(rng.poisson(35 + quality * 28)))

            for _ in range(txn_count):
                date = pd.Timestamp(month.start_time) + pd.Timedelta(days=int(rng.integers(0, days_in_month)))
                is_credit = rng.random() < 0.48
                amount = abs(rng.normal(income / txn_count, income / txn_count * 0.55))
                if not is_credit:
                    amount = -abs(rng.normal(expenses / txn_count, expenses / txn_count * 0.55))
                bank_rows.append(
                    {
                        "sme_id": sme_id,
                        "timestamp": date,
                        "description": "customer deposit" if is_credit else "supplier payment",
                        "amount": amount,
                        "currency": "TZS",
                        "channel": "bank",
                    }
                )

            mobile_count = max(4, int(rng.poisson(24 + quality * 22)))
            for _ in range(mobile_count):
                date = pd.Timestamp(month.start_time) + pd.Timedelta(days=int(rng.integers(0, days_in_month)))
                provider = rng.choice(["M-Pesa", "Airtel Money", "Tigo Pesa"])
                is_inflow = rng.random() < 0.55
                amount = abs(rng.normal(income / mobile_count, income / mobile_count * 0.7))
                mobile_rows.append(
                    {
                        "sme_id": sme_id,
                        "timestamp": date,
                        "provider": provider,
                        "transaction_type": "inflow" if is_inflow else "outflow",
                        "amount": amount if is_inflow else -amount,
                        "currency": "TZS",
                    }
                )

            invoice_count = max(2, int(rng.poisson(7 + quality * 6)))
            for invoice_idx in range(invoice_count):
                invoice_date = pd.Timestamp(month.start_time) + pd.Timedelta(days=int(rng.integers(0, 24)))
                due_date = invoice_date + pd.Timedelta(days=int(rng.integers(7, 31)))
                late_days = max(0, int(rng.normal((1 - quality) * 18, 5)))
                paid_on = due_date + pd.Timedelta(days=late_days)
                amount = abs(rng.normal(income / invoice_count, income / invoice_count * 0.45))
                supply_rows.append(
                    {
                        "sme_id": sme_id,
                        "invoice_id": f"{sme_id}-{month}-{invoice_idx}",
                        "invoice_date": invoice_date,
                        "due_date": due_date,
                        "payment_date": paid_on,
                        "invoice_amount": amount,
                        "paid_amount": amount * rng.uniform(0.85, 1.0),
                        "delivery_completed": int(rng.random() < (0.78 + quality * 0.18)),
                        "customer_id": f"CUST-{int(rng.integers(1, max(3, int(20 * (1 - customer_concentration))))):03d}",
                        "vendor_id": f"VEND-{int(rng.integers(1, max(3, int(18 * (1 - vendor_concentration))))):03d}",
                        "currency": "TZS",
                    }
                )

            if debt_payment > 0:
                bank_rows.append(
                    {
                        "sme_id": sme_id,
                        "timestamp": month.end_time.normalize(),
                        "description": "loan repayment",
                        "amount": -debt_payment,
                        "currency": "TZS",
                        "channel": "bank",
                    }
                )

    return IngestedData(
        bank_statements=pd.DataFrame(bank_rows),
        mobile_money=pd.DataFrame(mobile_rows),
        supply_chain=pd.DataFrame(supply_rows),
        identity_metadata=pd.DataFrame(identity_rows),
    )
