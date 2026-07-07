# SME Credit Platform Architecture

## Overview

This repository demonstrates a baseline credit risk platform for SMEs with:
- a FastAPI backend for data ingestion, validation, and ML scoring
- a lender-facing React dashboard for portfolio analytics
- an SME-facing React app for credit readiness and transaction capture

The architecture is intentionally modular to support later microservices for receipt OCR, KYC, mobile money ingestion, and model serving.

## Proposed microservice architecture

1. `api-gateway`
   - Routes requests to the appropriate service.
   - Handles authentication, rate limiting, and request logging.
   - Exposes frontend-friendly endpoints like `/api/sme/*` and `/api/lender/*`.

2. `transaction-service`
   - Ingests transaction records from the SME app.
   - Validates schema and stores structured business activity.
   - Emits events for downstream scoring and validation.

3. `receipt-ocr-service`
   - Accepts receipt uploads from SMEs (images, PDFs).
   - Runs OCR to extract text and structured fields.
   - Validates proof-of-payment details against submitted transactions.
   - Returns parsed receipt metadata and a confidence score.

4. `kyc-service`
   - Verifies business registration and owner identity.
   - Integrates with local KYC providers or document verification APIs.
   - Stores KYC status and flags incomplete verification.

5. `mobile-money-service`
   - Connects to M-Pesa, Tigo Pesa, Airtel Money, or bank statement exports.
   - Ingests transaction history to enrich cash flow and payment behavior.
   - Supports recurring reconciliation and anomaly detection.

6. `scoring-service`
   - Hosts ML models and feature transformation pipelines.
   - Accepts normalized SME and transaction data.
   - Returns credit score, risk tier, and decision explanation.
   - Supports model versioning and canary rollouts.

7. `analytics-service`
   - Aggregates portfolio metrics for lenders.
   - Computes risk trends, sector exposures, and approval recommendations.

## Data flow

- SME uploads a receipt and/or enters a transaction record.
- `receipt-ocr-service` parses the file and extracts fields.
- `transaction-service` persists the validated transaction.
- `scoring-service` computes a credit score using business, transaction, and KYC inputs.
- `analytics-service` surfaces results to the lender dashboard.

## Validation and proof-of-payment

The current backend includes a placeholder endpoint for receipt validation at `/api/sme/transactions/validate-receipt`.

A full production workflow would:
- upload receipts through the SME UI
- run OCR to extract merchant name, amount, date, and invoice number
- compare receipt fields against submitted transaction data
- store the original file, parsed text, and validation confidence
- surface mismatches for manual review

## Recommended platform stack

- Backend: Python FastAPI microservices
- Database: PostgreSQL for structured records
- Object storage: S3-compatible storage for receipt and statement files
- ML: scikit-learn or TensorFlow model serving with versioned endpoints
- Deployment: Docker Compose / Kubernetes
- Auth: JWT or OAuth 2.0 with a centralized identity service

## Next steps

- Replace mock persistence with PostgreSQL-backed data storage.
- Add a real OCR pipeline using Tesseract, AWS Textract, or Google Vision.
- Integrate mobile money and bank statement ingestion for richer cash flow data.
- Add a KYC verification workflow for SME onboarding.
- Expand the frontend to show receipt validation status and score explanations.
