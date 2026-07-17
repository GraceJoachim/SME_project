import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List


def _db_path(settings: Any) -> Path:
    return Path(getattr(settings, "sqlite_path", "sme_credit.db"))


@contextmanager
def sqlite_connection(settings: Any):
    conn = sqlite3.connect(_db_path(settings))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(settings: Any) -> None:
    with sqlite_connection(settings) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT,
                role TEXT NOT NULL DEFAULT 'sme',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS sme_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                business_name TEXT NOT NULL,
                industry TEXT NOT NULL,
                years_in_business INTEGER NOT NULL,
                location TEXT NOT NULL,
                owner_name TEXT NOT NULL,
                phone TEXT,
                monthly_revenue REAL NOT NULL DEFAULT 0,
                default_history INTEGER NOT NULL DEFAULT 0,
                median_transaction REAL NOT NULL DEFAULT 0,
                recommended_loan REAL NOT NULL DEFAULT 0,
                loan_confidence REAL NOT NULL DEFAULT 0,
                risk_level TEXT NOT NULL DEFAULT 'Medium',
                transaction_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sme_profile_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                document_type TEXT NOT NULL DEFAULT 'supporting',
                storage_path TEXT NOT NULL,
                uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(sme_profile_id) REFERENCES sme_profiles(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sme_profile_id INTEGER NOT NULL DEFAULT 1,
                counterparty TEXT NOT NULL,
                amount REAL NOT NULL,
                invoice_date TEXT,
                payment_date TEXT NOT NULL,
                supplier_id TEXT,
                buyer_id TEXT,
                payment_status TEXT NOT NULL DEFAULT 'Paid',
                order_type TEXT NOT NULL,
                delivery_completed TEXT NOT NULL DEFAULT 'Yes',
                notes TEXT,
                receipt_number TEXT,
                receipt_storage_path TEXT,
                ocr_data TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(sme_profile_id) REFERENCES sme_profiles(id)
            );
            """
        )

        columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "password_hash" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")


def seed_demo_data(settings: Any) -> None:
    with sqlite_connection(settings) as conn:
        count = conn.execute("SELECT COUNT(*) AS total FROM sme_profiles").fetchone()["total"]
        if count:
            return

        cursor = conn.execute(
            "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Grace Mohamed", "grace@gracesupplyhub.co.tz", "demo", "sme"),
        )
        user_id = cursor.lastrowid
        cursor = conn.execute(
            """
            INSERT INTO sme_profiles (
                user_id, business_name, industry, years_in_business, location,
                owner_name, phone, monthly_revenue, default_history
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                "Grace Supply Hub",
                "Wholesale",
                4,
                "Dar es Salaam",
                "Grace Mohamed",
                "+255 654 123 789",
                21600000,
                0,
            ),
        )
        profile_id = cursor.lastrowid

        seed_transactions = [
            ("Kariakoo Retailers", 2450000, "2026-02-05", "2026-02-07", "Paid", "Distributor", "Yes"),
            ("Mwanza Mini Mart", 1850000, "2026-02-18", "2026-02-28", "Paid", "Retailer", "Yes"),
            ("Coastal Fresh Stores", 3100000, "2026-03-04", "2026-03-06", "Paid", "Distributor", "Yes"),
            ("Arusha Goods Link", 1250000, "2026-03-20", "2026-04-08", "Late", "Supplier", "No"),
            ("Dodoma Trade House", 2780000, "2026-04-03", "2026-04-04", "Paid", "Distributor", "Yes"),
        ]
        conn.executemany(
            """
            INSERT INTO transactions (
                sme_profile_id, counterparty, amount, invoice_date, payment_date,
                payment_status, order_type, delivery_completed
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [(profile_id, *item) for item in seed_transactions],
        )


def row_to_dict(row: sqlite3.Row | None) -> Dict[str, Any] | None:
    return dict(row) if row is not None else None


def fetch_all(settings: Any, query: str, params: Iterable[Any] = ()) -> List[Dict[str, Any]]:
    with sqlite_connection(settings) as conn:
        return [dict(row) for row in conn.execute(query, tuple(params)).fetchall()]


def fetch_one(settings: Any, query: str, params: Iterable[Any] = ()) -> Dict[str, Any] | None:
    with sqlite_connection(settings) as conn:
        return row_to_dict(conn.execute(query, tuple(params)).fetchone())


def execute_insert(settings: Any, query: str, params: Iterable[Any]) -> int:
    with sqlite_connection(settings) as conn:
        cursor = conn.execute(query, tuple(params))
        return int(cursor.lastrowid)
