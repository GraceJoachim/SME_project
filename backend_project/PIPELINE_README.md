# Tanzania SME Credit Risk Research Pipeline

This folder contains a modular, data-driven machine learning pipeline for transforming alternative SME financial data into credit risk features and model evaluation reports.

## Modules

- `data_ingestion/`: loads CSV/Excel bank statements, mobile money exports, supply chain records, or reproducible synthetic data.
- `data_preprocessing/`: removes duplicates, imputes missing values, standardizes TZS amounts, converts timestamps, and clips transaction outliers.
- `feature_engineering/`: builds numeric ML variables such as income, expenses, cash flow stability, savings ratio, debt-to-income ratio, payment reliability, activity consistency, and dependency ratios.
- `dataset_preparation/`: merges features, creates a transparent binary creditworthiness target, splits train/test data, and scales features.
- `model_training/`: trains Logistic Regression, Random Forest, Gradient Boosting, and XGBoost when installed.
- `model_evaluation/`: computes accuracy, precision, recall, F1, ROC-AUC, confusion matrices, feature importance, and plots.

## Run With Synthetic Data

```bash
cd backend_project
python research_pipeline_main.py --synthetic-smes 250 --output-dir pipeline_outputs
```

## Run With Real CSV/Excel Sources

```bash
python research_pipeline_main.py \
  --bank-statements data/bank_statements.csv \
  --mobile-money data/mobile_money.csv \
  --supply-chain data/supply_chain.csv \
  --identity-metadata data/identity_metadata.csv
```

## Output

The pipeline writes:

- `ml_ready_credit_dataset.csv`
- `model_comparison.csv`
- `feature_importance.csv`
- `model_comparison.png`
- `feature_importance.png`
- `best_credit_risk_model.pkl`
- `credit_risk_scaler.pkl`

This is a research pipeline, not a production lending decision system. The synthetic target is transparent and reproducible so experiments can compare feature sets and algorithms before real labelled repayment/default data is available.
