"""
Train Model 1: Adherence Classifier (LightGBM).
Predicts probability of inactivity tomorrow.
"""

import json
import logging
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from features.adherence_features import compute_adherence_features, get_feature_columns
from features.data_loader import build_master_daily

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).parent.parent / "services" / "ml-prediction-service" / "models"


def train():
    logger.info("=== Adherence Model Training ===")

    # 1. Load data and compute features
    master = build_master_daily()
    df = compute_adherence_features(master)
    feature_cols = get_feature_columns()

    logger.info(f"Training data: {len(df)} rows, {df['user_id'].nunique()} users")
    logger.info(f"Label distribution:\n{df['inactive_tomorrow'].value_counts().to_dict()}")

    X = df[feature_cols].copy()
    y = df["inactive_tomorrow"].values
    groups = df["user_id"].values

    # 2. Cross-validate with GroupKFold by user_id
    gkf = GroupKFold(n_splits=5)
    fold_metrics = []

    for fold, (train_idx, test_idx) in enumerate(gkf.split(X, y, groups)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        test_users = np.unique(groups[test_idx])
        logger.info(f"Fold {fold+1}: train={len(train_idx)}, test={len(test_idx)}, "
                     f"test_users={list(test_users[:3])}...")

        # Build pipeline
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="mean")),
            ("scaler", StandardScaler()),
            ("model", LGBMClassifier(
                n_estimators=200,
                max_depth=4,
                learning_rate=0.05,
                num_leaves=15,
                min_child_samples=10,
                subsample=0.8,
                class_weight="balanced",
                random_state=42,
                verbose=-1,
            )),
        ])

        pipe.fit(X_train, y_train)

        # Evaluate
        y_prob = pipe.predict_proba(X_test)[:, 1]
        y_pred = (y_prob >= 0.4).astype(int)

        auc = roc_auc_score(y_test, y_prob)
        f1 = f1_score(y_test, y_pred)
        fold_metrics.append({"fold": fold + 1, "roc_auc": auc, "f1": f1})
        logger.info(f"  Fold {fold+1} ROC-AUC: {auc:.4f}, F1: {f1:.4f}")

    mean_auc = np.mean([m["roc_auc"] for m in fold_metrics])
    mean_f1 = np.mean([m["f1"] for m in fold_metrics])
    logger.info(f"\nCV Mean ROC-AUC: {mean_auc:.4f}, Mean F1: {mean_f1:.4f}")

    # 3. Train final model on ALL data
    logger.info("Training final model on all data...")
    final_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="mean")),
        ("scaler", StandardScaler()),
        ("model", LGBMClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            num_leaves=15,
            min_child_samples=10,
            subsample=0.8,
            class_weight="balanced",
            random_state=42,
            verbose=-1,
        )),
    ])
    final_pipe.fit(X, y)

    # Feature importance
    model = final_pipe.named_steps["model"]
    importance = dict(zip(feature_cols, model.feature_importances_.tolist()))
    top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:5]
    logger.info(f"Top 5 features: {top_features}")

    # 4. Save artifacts
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    bundle = {
        "pipeline": final_pipe,
        "feature_names": feature_cols,
        "threshold": 0.4,
        "cv_roc_auc": round(mean_auc, 4),
        "cv_f1": round(mean_f1, 4),
        "feature_importance": importance,
        "label_info": {
            "name": "inactive_tomorrow",
            "positive_class": "inactive",
            "active_threshold_minutes": 15,
        },
    }
    artifact_path = OUTPUT_DIR / "adherence_model.joblib"
    joblib.dump(bundle, artifact_path, compress=3)
    logger.info(f"Model saved to {artifact_path} ({artifact_path.stat().st_size / 1024:.1f} KB)")

    # Also produce predictions on full dataset for Model 3
    df["adherence_prob"] = final_pipe.predict_proba(X)[:, 1]
    predictions_path = OUTPUT_DIR / "_adherence_predictions.csv"
    df[["user_id", "date", "adherence_prob"]].to_csv(predictions_path, index=False)
    logger.info(f"Full-dataset predictions saved to {predictions_path}")

    return bundle


if __name__ == "__main__":
    train()
