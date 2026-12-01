"""Model training, group-aware evaluation, and artifact persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_score
from sklearn.pipeline import Pipeline

from src.data import CLASS_LABELS, DATA_PATH, load_dataset, split_by_group, split_data
from src.features import BodyFeatureEngineer, build_preprocessor

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "models" / "model.joblib"
METRICS_PATH = PROJECT_ROOT / "reports" / "metrics.json"
RANDOM_STATE = 42


def build_pipeline(classifier: Any) -> Pipeline:
    """Build the complete feature and estimator pipeline."""
    return Pipeline(
        steps=[
            ("feature_engineering", BodyFeatureEngineer()),
            ("preprocessor", build_preprocessor()),
            ("classifier", classifier),
        ]
    )


def _brier_score(
    target: pd.Series,
    probabilities: np.ndarray,
    classes: np.ndarray,
) -> float:
    class_index = {str(label): index for index, label in enumerate(classes)}
    actual = np.zeros_like(probabilities)
    for row_index, label in enumerate(target.astype(str)):
        actual[row_index, class_index[label]] = 1.0
    return float(np.mean(np.sum(np.square(probabilities - actual), axis=1)))


def _evaluate(
    model: Any,
    features: pd.DataFrame,
    target: pd.Series,
) -> dict[str, Any]:
    predictions = model.predict(features)
    probabilities = model.predict_proba(features)
    classes = np.asarray(model.classes_)
    report = classification_report(
        target,
        predictions,
        labels=list(CLASS_LABELS),
        output_dict=True,
        zero_division=0,
    )
    return {
        "f1_macro": float(f1_score(target, predictions, average="macro")),
        "brier_score": _brier_score(target, probabilities, classes),
        "per_class": {
            label: {
                "precision": float(report[label]["precision"]),
                "recall": float(report[label]["recall"]),
                "f1_score": float(report[label]["f1-score"]),
                "support": int(report[label]["support"]),
            }
            for label in CLASS_LABELS
        },
        "confusion_matrix": confusion_matrix(
            target,
            predictions,
            labels=list(CLASS_LABELS),
        ).tolist(),
    }


def _new_logistic_pipeline() -> Pipeline:
    return build_pipeline(
        LogisticRegression(
            class_weight="balanced",
            max_iter=1500,
            random_state=RANDOM_STATE,
        )
    )


def _new_forest_pipeline() -> Pipeline:
    return build_pipeline(
        RandomForestClassifier(
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
    )


def train_and_evaluate(
    data_path: str | Path = DATA_PATH,
    *,
    model_path: str | Path = MODEL_PATH,
    metrics_path: str | Path = METRICS_PATH,
) -> dict[str, Any]:
    """Train and evaluate the requested models using user-disjoint partitions."""
    data = load_dataset(data_path)
    X_train, X_test, y_train, y_test, groups_train, groups_test = split_data(data)
    X_core, X_validation, y_core, y_validation, groups_core, groups_validation = (
        split_by_group(
            X_train,
            y_train,
            groups_train,
            test_size=0.2,
            random_state=RANDOM_STATE + 1,
        )
    )
    assert set(groups_core).isdisjoint(set(groups_validation))
    assert set(groups_train).isdisjoint(set(groups_test))

    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    baseline = _new_logistic_pipeline()
    baseline_cv_scores = cross_val_score(
        baseline,
        X_core,
        y_core,
        groups=groups_core,
        cv=cv,
        scoring="f1_macro",
        n_jobs=1,
    )

    search = GridSearchCV(
        estimator=_new_forest_pipeline(),
        param_grid={
            "classifier__n_estimators": [100, 200],
            "classifier__max_depth": [None, 20],
            "classifier__min_samples_leaf": [2],
        },
        scoring="f1_macro",
        cv=cv,
        n_jobs=1,
        refit=True,
    )
    search.fit(X_core, y_core, groups=groups_core)

    candidates = {
        "LogisticRegression": {
            "pipeline": baseline,
            "cv_f1_macro": float(np.mean(baseline_cv_scores)),
            "params": {},
        },
        "RandomForestClassifier": {
            "pipeline": search.best_estimator_,
            "cv_f1_macro": float(search.best_score_),
            "params": search.best_params_,
        },
    }
    selected_name = max(candidates, key=lambda name: candidates[name]["cv_f1_macro"])
    selected_pipeline = candidates[selected_name]["pipeline"]

    validation_base = selected_pipeline
    validation_base.fit(X_core, y_core)
    base_validation_brier = _brier_score(
        y_validation,
        validation_base.predict_proba(X_validation),
        validation_base.classes_,
    )
    base_validation_f1 = float(
        f1_score(y_validation, validation_base.predict(X_validation), average="macro")
    )
    calibrated_validation = CalibratedClassifierCV(
        estimator=selected_pipeline,
        method="sigmoid",
        cv=list(cv.split(X_core, y_core, groups_core)),
    )
    calibrated_validation.fit(X_core, y_core)
    calibrated_validation_brier = _brier_score(
        y_validation,
        calibrated_validation.predict_proba(X_validation),
        calibrated_validation.classes_,
    )
    calibrated_validation_f1 = float(
        f1_score(
            y_validation,
            calibrated_validation.predict(X_validation),
            average="macro",
        )
    )
    calibration_improved = (
        calibrated_validation_brier < base_validation_brier
        and calibrated_validation_f1 >= base_validation_f1
    )

    baseline_final = _new_logistic_pipeline().fit(X_train, y_train)
    best_forest_params = search.best_params_
    forest_final = _new_forest_pipeline().set_params(**best_forest_params).fit(
        X_train,
        y_train,
    )
    comparison = {
        "LogisticRegression": _evaluate(baseline_final, X_test, y_test),
        "RandomForestClassifier": _evaluate(forest_final, X_test, y_test),
    }

    if calibration_improved:
        final_cv = StratifiedGroupKFold(
            n_splits=3,
            shuffle=True,
            random_state=RANDOM_STATE,
        )
        final_model = CalibratedClassifierCV(
            estimator=selected_pipeline,
            method="sigmoid",
            cv=list(final_cv.split(X_train, y_train, groups_train)),
        )
        final_model.fit(X_train, y_train)
    else:
        final_model = selected_pipeline.fit(X_train, y_train)
    joblib.dump(final_model, model_path, compress=3)
    final_evaluation = _evaluate(final_model, X_test, y_test)

    metrics: dict[str, Any] = {
        "dataset": "UCSD ModCloth clothing fit feedback",
        "rows": int(len(data)),
        "users": int(data["user_id"].nunique()),
        "categories": sorted(data["category"].unique().tolist()),
        "classes": list(CLASS_LABELS),
        "split": {
            "method": "GroupShuffleSplit by user_id",
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "train_users": int(groups_train.nunique()),
            "test_users": int(groups_test.nunique()),
            "test_user_overlap_count": int(
                len(set(groups_train).intersection(set(groups_test)))
            ),
            "random_state": RANDOM_STATE,
        },
        "cross_validation": {
            "method": "StratifiedGroupKFold",
            "folds": 3,
            "selection_split_users_disjoint": bool(
                set(groups_core).isdisjoint(set(groups_validation))
            ),
        },
        "model_comparison": comparison,
        "selection": {
            "model": selected_name,
            "cross_validation_f1_macro": candidates[selected_name]["cv_f1_macro"],
            "random_forest_best_params": candidates["RandomForestClassifier"]["params"],
            "calibration_method": "sigmoid",
            "calibration_applied": bool(calibration_improved),
            "base_validation_brier": base_validation_brier,
            "calibrated_validation_brier": calibrated_validation_brier,
            "base_validation_f1_macro": base_validation_f1,
            "calibrated_validation_f1_macro": calibrated_validation_f1,
        },
        "best_model_test_metrics": final_evaluation,
    }

    metrics_file = Path(metrics_path)
    metrics_file.parent.mkdir(parents=True, exist_ok=True)
    metrics_file.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    return metrics


if __name__ == "__main__":
    results = train_and_evaluate()
    print(json.dumps(results, indent=2))
