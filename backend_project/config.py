from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    api_title: str = "SME Credit Risk API"
    api_version: str = "0.1.0"
    allowed_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    model_path: str = "credit_model_v2.pkl"
    scaler_path: str = "scaler.pkl"
    mock_mode: bool = False
    # OCR validation tuning
    ocr_required_keywords: List[str] = ["invoice", "total", "receipt", "amount", "date"]
    ocr_min_text_length: int = 30
    ocr_min_digit_count: int = 2
    ocr_confidence_threshold: float = 0.35
    # Audit and storage
    upload_dir: str = "uploads"
    use_s3: bool = False
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    use_postgres: bool = False
    postgres_dsn: str = ""  # e.g. postgresql://user:pass@host:5432/dbname
    sqlite_path: str = "sme_credit.db"

    class Config:
        env_file = ".env"
        env_prefix = ""
        case_sensitive = False
