"""
Train Model 3: Intervention Classifier (Random Forest).
Predicts optimal load adjustment: reduce / maintain / increase.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from features.data_loader import build_master_daily
from features.intervention_features import compute_intervention_features, get_feature_columns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).parent.parent / "services" / "ml-prediction-service" / "models"


def train():
    logger.info("=== Intervention Model Training ===")

    # 1. Load data and compute features
    master = build_master_daily()
    df = compute_intervention_features(master)
    feature_cols = get_feature_columns()

    logger.info(f"Training data: {len(df)} rows, {df['user_id'].nunique()} users")
    logger.info(f"Label distribution:\n{df['intervention_label'].value_counts().to_dict()}")

    X = df[feature_cols].copy()
    y = df["intervention_label"].values
    groups = df["user_id"].values

    # 2. Cross-validate with GroupKFold
    gkf = GroupKFold(n_splits=5)
    fold_metrics = []

    for fold, (train_idx, test_idx) in enumerate(gkf.split(X, y, groups)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        test_users = np.unique(groups[test_idx])
        logger.info(f"Fold {fold+1}: train={len(train_idx)}, test={len(test_idx)}, "
                     f"test_users={list(test_users[:3])}...")

        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="mean")),
            ("scaler", StandardScaler()),
            ("model", RandomForestClassifier(
                n_estimators=200,
                max_depth=5,
                min_samples_leaf=5,
                class_weight="balanced_subsample",
                max_features="sqrt",
                random_state=42,
            )),
        ])

        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)

        macro_f1 = f1_score(y_test, y_pred, average="macro")
        fold_metrics.append({"fold": fold + 1, "macro_f1": macro_f1})
        logger.info(f"  Fold {fold+1} Macro F1: {macro_f1:.4f}")
        logger.info(f"  {classification_report(y_test, y_pred, zero_division=0)}")

    mean_f1 = np.mean([m["macro_f1"] for m in fold_metrics])
    logger.info(f"\nCV Mean Macro F1: {mean_f1:.4f}")

    # 3. Train final model on ALL data with probability calibration
    logger.info("Training final calibrated model on all data...")
    base_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="mean")),
        ("scaler", StandardScaler()),
        ("model", RandomForestClassifier(
            n_estimators=200,
            max_depth=5,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            max_features="sqrt",
            random_state=42,
        )),
    ])

    # Use CalibratedClassifierCV for better probability estimates
    calibrated = CalibratedClassifierCV(base_pipe, cv=3, method="isotonic")
    calibrated.fit(X, y)

    classes = list(calibrated.classes_)
    logger.info(f"Classes: {classes}")

    # Feature importance from one of the base estimators
    # (CalibratedClassifierCV wraps the base, so we extract from first calibrated estimator)
    try:
        base_model = calibrated.calibrated_classifiers_[0].estimator.named_steps["model"]
        importance = dict(zip(feature_cols, base_model.feature_importances_.tolist()))
        top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:5]
        logger.info(f"Top 5 features: {top_features}")
    except Exception:
        importance = {}
        logger.warning("Could not extract feature importance from calibrated model")

    # 4. Save artifacts
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    bundle = {
        "model": calibrated,
        "feature_names": feature_cols,
        "classes": classes,
        "cv_macro_f1": round(mean_f1, 4),
        "feature_importance": importance,
        "label_distribution": df["intervention_label"].value_counts().to_dict(),
    }
    artifact_path = OUTPUT_DIR / "intervention_model.joblib"
    joblib.dump(bundle, artifact_path, compress=3)
    logger.info(f"Model saved to {artifact_path} ({artifact_path.stat().st_size / 1024:.1f} KB)")

    # 5. Generate model_metadata.json
    _write_metadata(mean_f1, classes, df)

    return bundle


def _write_metadata(intervention_f1: float, classes: list, df: pd.DataFrame):
    """Write model_metadata.json combining all 3 model artifacts."""

    # Load adherence and fatigue bundles for their metrics
    adh_path = OUTPUT_DIR / "adherence_model.joblib"
    fat_path = OUTPUT_DIR / "fatigue_model.joblib"

    adh_bundle = joblib.load(adh_path) if adh_path.exists() else {}
    fat_bundle = joblib.load(fat_path) if fat_path.exists() else {}

    metadata = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "source": "Fitbit Kaggle dataset (33 users, 31-day window)",
            "users": int(df["user_id"].nunique()),
            "total_rows": len(df),
            "date_range": "2016-04-12 to 2016-05-12",
        },
        "models": {
            "adherence_classifier": {
                "filename": "adherence_model.joblib",
                "version": "1.0.0-lgbm",
                "algorithm": "LightGBMClassifier",
                "label": "inactive_tomorrow",
                "cv_roc_auc": adh_bundle.get("cv_roc_auc", 0.0),
                "cv_f1": adh_bundle.get("cv_f1", 0.0),
                "features": adh_bundle.get("feature_names", []),
                "threshold": adh_bundle.get("threshold", 0.4),
            },
            "fatigue_regressor": {
                "filename": "fatigue_model.joblib",
                "version": "1.0.0-lgbm",
                "algorithm": "LightGBMRegressor",
                "label": "fatigue_proxy_tomorrow",
                "cv_rmse": fat_bundle.get("cv_rmse", 0.0),
                "cv_r2": fat_bundle.get("cv_r2", 0.0),
                "cv_mae": fat_bundle.get("cv_mae", 0.0),
                "features": fat_bundle.get("feature_names", []),
            },
            "intervention_classifier": {
                "filename": "intervention_model.joblib",
                "version": "1.0.0-rf",
                "algorithm": "CalibratedRandomForestClassifier",
                "label": "load_adjustment",
                "classes": classes,
                "cv_macro_f1": round(intervention_f1, 4),
                "features": list(get_feature_columns()),
            },
        },
    }

    meta_path = OUTPUT_DIR / "model_metadata.json"
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    logger.info(f"Metadata saved to {meta_path}")


if __name__ == "__main__":
    train()
