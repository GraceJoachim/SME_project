import os
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def _init_sqlite(db_path: str):
    _ensure_dir(os.path.dirname(db_path))
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS receipts (
            id TEXT PRIMARY KEY,
            filename TEXT,
            uploaded_at TEXT,
            accepted INTEGER,
            confidence REAL,
            parsed_json TEXT,
            matches_json TEXT,
            storage_path TEXT
        )
        """
    )
    conn.commit()
    return conn


def save_receipt_record(
    settings: Any,
    file_bytes: bytes,
    filename: str,
    parsed: Dict[str, Any],
    matches: Dict[str, Any] | None,
    confidence: float | None,
    accepted: bool,
) -> Dict[str, Any]:
    """Persist receipt file and metadata. Returns audit reference details.

    By default saves files to `settings.upload_dir` and metadata to SQLite at `uploads/receipts.db`.
    If `settings.use_s3` is True and boto3 is available, uploads file to S3.
    If `settings.use_postgres` is True and psycopg2 is available, inserts metadata into Postgres.
    """
    id_ = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat()
    storage_path = None

    # ensure upload dir
    upload_dir = Path(settings.upload_dir)
    _ensure_dir(str(upload_dir))

    local_filename = f"{id_}_{Path(filename).name}"
    local_path = upload_dir / local_filename
    try:
        with open(local_path, "wb") as f:
            f.write(file_bytes)
        storage_path = str(local_path)
    except Exception as exc:
        storage_path = None

    # try S3 if configured
    if getattr(settings, "use_s3", False):
        try:
            import boto3

            s3 = boto3.client("s3", region_name=getattr(settings, "s3_region", None) or None)
            bucket = settings.s3_bucket
            key = f"receipts/{local_filename}"
            s3.upload_fileobj(open(local_path, "rb"), bucket, key)
            storage_path = f"s3://{bucket}/{key}"
        except Exception:
            pass

    # store metadata in Postgres if configured
    if getattr(settings, "use_postgres", False):
        try:
            import psycopg2

            conn = psycopg2.connect(getattr(settings, "postgres_dsn"))
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS receipts (
                    id TEXT PRIMARY KEY,
                    filename TEXT,
                    uploaded_at TIMESTAMP,
                    accepted BOOLEAN,
                    confidence REAL,
                    parsed_json JSON,
                    matches_json JSON,
                    storage_path TEXT
                )
                """
            )
            cur.execute(
                "INSERT INTO receipts (id, filename, uploaded_at, accepted, confidence, parsed_json, matches_json, storage_path) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    id_,
                    filename,
                    timestamp,
                    accepted,
                    confidence,
                    json.dumps(parsed),
                    json.dumps(matches or {}),
                    storage_path,
                ),
            )
            conn.commit()
            cur.close()
            conn.close()
            return {"ok": True, "audit_id": id_, "storage_path": storage_path}
        except Exception:
            pass

    # fallback to sqlite
    try:
        db_path = upload_dir / "receipts.db"
        conn = _init_sqlite(str(db_path))
        c = conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO receipts (id, filename, uploaded_at, accepted, confidence, parsed_json, matches_json, storage_path) VALUES (?,?,?,?,?,?,?,?)",
            (
                id_,
                filename,
                timestamp,
                1 if accepted else 0,
                confidence,
                json.dumps(parsed),
                json.dumps(matches or {}),
                storage_path,
            ),
        )
        conn.commit()
        conn.close()
        return {"ok": True, "audit_id": id_, "storage_path": storage_path}
    except Exception as exc:
        return {"ok": False, "message": f"Failed to persist audit record: {exc}"}