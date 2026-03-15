"""
Train Model 2: Fatigue/Recovery Regressor (LightGBM).
Predicts next-day fatigue proxy score (0-1).
"""

import json
import logging
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from features.data_loader import build_master_daily
from features.fatigue_features import compute_fatigue_features, get_feature_columns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).parent.parent / "services" / "ml-prediction-service" / "models"


def train():
    logger.info("=== Fatigue/Recovery Model Training ===")

    # 1. Load data and compute features
    master = build_master_daily()
    df = compute_fatigue_features(master)
    feature_cols = get_feature_columns()

    logger.info(f"Training data: {len(df)} rows, {df['user_id'].nunique()} users")
    logger.info(f"Label stats: mean={df['fatigue_proxy_tomorrow'].mean():.3f}, "
                f"std={df['fatigue_proxy_tomorrow'].std():.3f}, "
                f"median={df['fatigue_proxy_tomorrow'].median():.3f}")

    X = df[feature_cols].copy()
    y = df["fatigue_proxy_tomorrow"].values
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
            ("model", LGBMRegressor(
                n_estimators=300,
                max_depth=5,
                learning_rate=0.03,
                num_leaves=20,
                min_child_samples=8,
                subsample=0.8,
                reg_alpha=0.1,
                random_state=42,
                verbose=-1,
            )),
        ])

        pipe.fit(X_train, y_train)
        y_pred = np.clip(pipe.predict(X_test), 0, 1)

        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        fold_metrics.append({"fold": fold + 1, "rmse": rmse, "mae": mae, "r2": r2})
        logger.info(f"  Fold {fold+1} RMSE: {rmse:.4f}, MAE: {mae:.4f}, R²: {r2:.4f}")

    mean_rmse = np.mean([m["rmse"] for m in fold_metrics])
    mean_mae = np.mean([m["mae"] for m in fold_metrics])
    mean_r2 = np.mean([m["r2"] for m in fold_metrics])
    logger.info(f"\nCV Mean RMSE: {mean_rmse:.4f}, Mean MAE: {mean_mae:.4f}, Mean R²: {mean_r2:.4f}")

    # 3. Train final model on ALL data
    logger.info("Training final model on all data...")
    final_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="mean")),
        ("scaler", StandardScaler()),
        ("model", LGBMRegressor(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.03,
            num_leaves=20,
            min_child_samples=8,
            subsample=0.8,
            reg_alpha=0.1,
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
        "cv_rmse": round(mean_rmse, 4),
        "cv_mae": round(mean_mae, 4),
        "cv_r2": round(mean_r2, 4),
        "feature_importance": importance,
        "output_range": [0.0, 1.0],
        "label_info": {
            "name": "fatigue_proxy_tomorrow",
            "description": "1 - (next_day_active_min / 7d_avg_active_min), clipped [0,1]",
        },
    }
    artifact_path = OUTPUT_DIR / "fatigue_model.joblib"
    joblib.dump(bundle, artifact_path, compress=3)
    logger.info(f"Model saved to {artifact_path} ({artifact_path.stat().st_size / 1024:.1f} KB)")

    # Produce predictions on full dataset for Model 3
    df["fatigue_pred"] = np.clip(final_pipe.predict(X), 0, 1)
    predictions_path = OUTPUT_DIR / "_fatigue_predictions.csv"
    df[["user_id", "date", "fatigue_pred"]].to_csv(predictions_path, index=False)
    logger.info(f"Full-dataset predictions saved to {predictions_path}")

    return bundle


if __name__ == "__main__":
    train()
