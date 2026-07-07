from __future__ import annotations

import argparse
from pathlib import Path

import joblib

from data_ingestion import ingest_all_sources
from data_preprocessing import preprocess_all_sources
from dataset_preparation import prepare_dataset
from feature_engineering import build_feature_matrix
from model_evaluation import evaluate_models
from model_evaluation.reporting import (
    classify_credit_risk,
    estimate_default_probability,
    feature_importance,
    save_evaluation_plots,
)
from model_training import train_models


def run_pipeline(args: argparse.Namespace) -> dict:
    raw_data = ingest_all_sources(
        bank_statement_path=args.bank_statements,
        mobile_money_path=args.mobile_money,
        supply_chain_path=args.supply_chain,
        identity_metadata_path=args.identity_metadata,
        synthetic_smes=args.synthetic_smes,
        random_state=args.random_state,
    )
    clean_data = preprocess_all_sources(raw_data)
    features = build_feature_matrix(clean_data)
    prepared = prepare_dataset(features, test_size=args.test_size, random_state=args.random_state)
    models = train_models(prepared, random_state=args.random_state)
    comparison, confusion_matrices = evaluate_models(models, prepared)

    best_model_name = comparison.iloc[0]["model"]
    best_model = models[best_model_name]
    default_probability = estimate_default_probability(best_model, prepared.X_test[:1])
    risk_classification = classify_credit_risk(default_probability)
    importances = feature_importance(best_model, prepared.feature_names)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(output_dir / "model_comparison.csv", index=False)
    importances.to_csv(output_dir / "feature_importance.csv", index=False)
    prepared.dataset.to_csv(output_dir / "ml_ready_credit_dataset.csv", index=False)
    save_evaluation_plots(comparison, importances, output_dir)
    joblib.dump(best_model, output_dir / "best_credit_risk_model.pkl")
    joblib.dump(prepared.scaler, output_dir / "credit_risk_scaler.pkl")

    report = {
        "best_model": best_model_name,
        "risk_classification_example": risk_classification,
        "default_probability_example": default_probability,
        "comparison_table": comparison.round(4).to_dict(orient="records"),
        "confusion_matrices": confusion_matrices,
        "top_features": importances.head(10).round(4).to_dict(orient="records"),
        "output_dir": str(output_dir),
    }
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Research ML pipeline for Tanzania SME credit risk assessment.")
    parser.add_argument("--bank-statements", default=None, help="CSV/Excel bank statement path.")
    parser.add_argument("--mobile-money", default=None, help="CSV/Excel mobile money transaction path.")
    parser.add_argument("--supply-chain", default=None, help="CSV/Excel supply chain transaction path.")
    parser.add_argument("--identity-metadata", default=None, help="Optional NIDA/KYC metadata CSV/Excel path.")
    parser.add_argument("--synthetic-smes", type=int, default=250, help="Number of synthetic SMEs when files are absent.")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--output-dir", default="pipeline_outputs")
    return parser


if __name__ == "__main__":
    result = run_pipeline(build_parser().parse_args())
    print("Best performing model:", result["best_model"])
    print("Example risk classification:", result["risk_classification_example"])
    print("Model comparison:")
    for row in result["comparison_table"]:
        print(row)
    print("Top features:")
    for row in result["top_features"][:5]:
        print(row)
