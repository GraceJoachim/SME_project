# Project_SME

This repository contains a FastAPI backend and two React + Vite frontends for lender and SME workflows.

## Structure

- `backend_project/`: FastAPI backend, ML model, and API endpoints.
- `lender-frontend/`: Dashboard for lenders with SME portfolio analytics.
- `sme-frontend/`: SME-facing app for credit score, transaction capture, and loan readiness.

## Quick start

1. Install backend dependencies:

```bash
cd backend_project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Install each frontend:

```bash
cd lender-frontend
npm install
cd ..\sme-frontend
npm install
```

3. Start backend:

```bash
cd backend_project
uvicorn main:app --reload
```

4. Start frontends:

```bash
cd lender-frontend
npm run dev
# in another terminal
cd ..\sme-frontend
npm run dev
```

## Environment variables

Each frontend uses `.env` with:

```bash
VITE_API_BASE_URL=http://localhost:8000/api
VITE_USE_MOCK_DATA=true
```

The backend supports `.env` in `backend_project/`:

```bash
MODEL_PATH=credit_model_v2.pkl
SCALER_PATH=scaler.pkl
MOCK_MODE=false
```

## Improvements added

- Backend configuration via `backend_project/config.py`
- Mock response layer in `backend_project/mock_data.py`
- Receipt validation placeholder endpoint and OCR upload workflow
- Clear README for repo startup and architecture
- Frontend API layers already support mock toggle and base URL override

## Architecture

See `ARCHITECTURE.md` for the proposed microservice credit platform architecture, including receipt OCR, KYC, mobile money ingestion, and ML scoring services.
