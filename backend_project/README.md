# Backend FastAPI Project

## Setup

1. Create a virtual environment:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure backend environment:

```bash
cp .env.example .env
```

4. Run server:

```bash
uvicorn main:app --reload
```

5. Open API docs:

```text
http://127.0.0.1:8000/docs
```

## Available API routes

- `GET /` - health check
- `GET /api/lender/overview`
- `GET /api/lender/smes`
- `GET /api/lender/smes/{sme_id}`
- `GET /api/lender/analytics`
- `GET /api/lender/reports`
- `GET /api/sme/overview`
- `GET /api/sme/credit-score`
- `GET /api/sme/insights`
- `GET /api/sme/eligibility`
- `GET /api/sme/profile`
- `POST /api/sme/transactions`
- `POST /api/sme/transactions/validate-receipt`
- `POST /api/ml/predict`

## Notes

- The backend uses `mock_data.py` for lender and SME endpoints so the frontends can work without a full database.
- ML model and scaler are loaded from paths configured in `.env`.
- `schemas.py` validates request payloads and helps protect the API from malformed input.

## OCR requirements

The receipt validation endpoint uses Tesseract OCR and (for PDFs) Poppler. On Windows install:

- Tesseract-OCR: https://github.com/tesseract-ocr/tesseract/wiki
- Poppler for Windows (for `pdf2image`): https://github.com/oschwartz10612/poppler-windows

After installing system binaries, install Python packages:

```bash
pip install -r requirements.txt
```

If OCR is not available the endpoint returns an explanatory error message.
