"""Dataset loading, validation, normalization, and group-aware splitting."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "modcloth_final_data.json.gz"
FEATURE_COLUMNS = (
    "category",
    "size",
    "height_cm",
    "bust_in",
    "hips_in",
    "waist_in",
)
CLASS_LABELS = ("small", "fit", "large")
REQUIRED_COLUMNS = ("fit", "user_id", "category", "size", "height")
HEIGHT_PATTERN = re.compile(
    r"^\s*(?P<feet>\d+)\s*ft\s*(?P<inches>\d+(?:\.\d+)?)\s*in\s*$",
    re.IGNORECASE,
)


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, float) and np.isnan(value))


def _height_to_cm(value: Any) -> float:
    if _is_missing(value) or not str(value).strip():
        return np.nan
    text = str(value).strip()
    match = HEIGHT_PATTERN.fullmatch(text)
    if match:
        inches = int(match.group("feet")) * 12 + float(match.group("inches"))
        return inches * 2.54
    cm_match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*cm", text, re.IGNORECASE)
    if cm_match:
        return float(cm_match.group(1))
    return np.nan


def _to_numeric(value: Any) -> float:
    if _is_missing(value) or not str(value).strip():
        return np.nan
    text = str(value).strip().lower().removesuffix("in").strip()
    try:
        return float(text)
    except ValueError:
        return np.nan


def load_dataset(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load and normalize the UCSD ModCloth JSON-lines dataset.

    Missing predictor values remain NaN so model imputers can learn only from
    each training fold. Rows without a user identifier or known fit label fail
    validation rather than silently weakening the group split.
    """
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(
            f"Dataset not found at {source}. Download it with: "
            "curl -L 'https://mcauleylab.ucsd.edu/public_datasets/data/"
            "modcloth/modcloth_final_data.json.gz' "
            "-o data/raw/modcloth_final_data.json.gz"
        )

    raw = pd.read_json(source, lines=True, compression="infer")
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(raw.columns))
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")
    if raw.empty:
        raise ValueError("Dataset contains no records.")

    labels = raw["fit"].astype("string").str.strip().str.lower()
    unknown_labels = sorted(set(labels.dropna()) - set(CLASS_LABELS))
    if unknown_labels:
        raise ValueError(f"Unsupported fit labels: {unknown_labels}")
    if labels.isna().any():
        raise ValueError("Dataset contains missing target labels in 'fit'.")
    if raw["user_id"].isna().any():
        raise ValueError("Dataset contains missing user_id values; group split is unsafe.")

    frame = pd.DataFrame(
        {
            "user_id": raw["user_id"].astype(str),
            "fit": labels.astype(str),
            "category": raw["category"].astype("string").str.strip().str.lower(),
            "size": raw["size"].map(_to_numeric),
            "height_cm": raw["height"].map(_height_to_cm),
        }
    )
    for source_column, target_column in (
        ("bust", "bust_in"),
        ("hips", "hips_in"),
        ("waist", "waist_in"),
    ):
        frame[target_column] = (
            raw[source_column].map(_to_numeric)
            if source_column in raw.columns
            else np.nan
        )

    frame["height_cm"] = (
        frame["height_cm"]
        .where(frame["height_cm"].between(100, 230))
        .round(2)
    )
    frame["size"] = frame["size"].where(frame["size"].between(0, 100))
    frame["category"] = frame["category"].replace("", pd.NA)
    if frame["category"].isna().any():
        raise ValueError("Dataset contains missing category values.")
    return frame.reset_index(drop=True)


def split_by_group(
    features: pd.DataFrame,
    target: pd.Series,
    groups: pd.Series,
    *,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series, pd.Series]:
    """Split rows while keeping every user exclusively on one side."""
    if not 0 < test_size < 1:
        raise ValueError("test_size must be greater than 0 and less than 1.")
    if not (len(features) == len(target) == len(groups)):
        raise ValueError("features, target, and groups must have the same length.")
    if groups.isna().any():
        raise ValueError("Group identifiers cannot be missing.")

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=test_size,
        random_state=random_state,
    )
    train_indices, test_indices = next(splitter.split(features, target, groups))
    X_train, X_test = features.iloc[train_indices].copy(), features.iloc[test_indices].copy()
    y_train, y_test = target.iloc[train_indices].copy(), target.iloc[test_indices].copy()
    groups_train = groups.iloc[train_indices].copy()
    groups_test = groups.iloc[test_indices].copy()

    # This invariant is deliberately asserted at the split boundary.
    assert set(groups_train).isdisjoint(set(groups_test)), "User leakage detected in split."
    return X_train, X_test, y_train, y_test, groups_train, groups_test


def split_data(
    frame: pd.DataFrame,
    *,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series, pd.Series]:
    """Split a normalized dataset by user and return model features and groups."""
    absent = set((*FEATURE_COLUMNS, "fit", "user_id")) - set(frame.columns)
    if absent:
        raise ValueError(f"Normalized dataset is missing columns: {sorted(absent)}")
    return split_by_group(
        frame.loc[:, FEATURE_COLUMNS],
        frame["fit"],
        frame["user_id"],
        test_size=test_size,
        random_state=random_state,
    )


if __name__ == "__main__":
    dataset = load_dataset()
    print(f"Loaded {len(dataset):,} rows and {dataset['user_id'].nunique():,} users.")
    print(dataset["fit"].value_counts().to_string())
