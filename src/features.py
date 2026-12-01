"""Leakage-safe feature engineering and preprocessing."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = (
    "size",
    "height_cm",
    "bust_in",
    "hips_in",
    "waist_in",
    "bust_hip_ratio",
    "waist_hip_ratio",
    "height_waist_ratio",
)
CATEGORICAL_FEATURES = ("category",)


class BodyFeatureEngineer(BaseEstimator, TransformerMixin):
    """Add body proportions while keeping the input as a DataFrame."""

    def fit(self, X: pd.DataFrame, y: object = None) -> BodyFeatureEngineer:
        if not isinstance(X, pd.DataFrame):
            raise TypeError("BodyFeatureEngineer expects a pandas DataFrame.")
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if not isinstance(X, pd.DataFrame):
            raise TypeError("BodyFeatureEngineer expects a pandas DataFrame.")
        transformed = X.copy()
        bust = pd.to_numeric(transformed["bust_in"], errors="coerce")
        hips = pd.to_numeric(transformed["hips_in"], errors="coerce")
        waist = pd.to_numeric(transformed["waist_in"], errors="coerce")
        height_cm = pd.to_numeric(transformed["height_cm"], errors="coerce")

        transformed["bust_hip_ratio"] = bust.div(hips.where(hips.ne(0)))
        transformed["waist_hip_ratio"] = waist.div(hips.where(hips.ne(0)))
        transformed["height_waist_ratio"] = height_cm.div(
            (waist * 2.54).where(waist.ne(0))
        )
        return transformed

    def get_feature_names_out(self, input_features: object = None) -> np.ndarray:
        names = list(input_features) if input_features is not None else [
            "category",
            "size",
            "height_cm",
            "bust_in",
            "hips_in",
            "waist_in",
        ]
        return np.asarray(
            names + ["bust_hip_ratio", "waist_hip_ratio", "height_waist_ratio"],
            dtype=object,
        )


def build_preprocessor() -> ColumnTransformer:
    """Create preprocessing whose statistics are learned only within training folds."""
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, list(NUMERIC_FEATURES)),
            ("categorical", categorical_pipeline, list(CATEGORICAL_FEATURES)),
        ],
        remainder="drop",
    )
