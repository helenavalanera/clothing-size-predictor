"""Validated single-record inference from the trained model artifact."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Sequence

import joblib
import numpy as np
import pandas as pd

from src.data import FEATURE_COLUMNS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "models" / "model.joblib"
DISPLAY_LABELS = {"small": "Small", "fit": "Fit", "large": "Large"}
REQUIRED_INPUTS = ("category", "size", "height_cm")
NUMERIC_RANGES = {
    "size": (0.0, 100.0),
    "height_cm": (100.0, 230.0),
    "bust_in": (20.0, 80.0),
    "hips_in": (20.0, 100.0),
    "waist_in": (15.0, 80.0),
}


def _numeric_input(name: str, value: Any, *, required: bool) -> float:
    if value is None and not required:
        return np.nan
    if isinstance(value, bool) or not isinstance(value, (int, float, np.number)):
        raise TypeError(f"{name} must be a numeric value.")
    number = float(value)
    if not np.isfinite(number):
        raise ValueError(f"{name} must be finite.")
    lower, upper = NUMERIC_RANGES[name]
    if not lower <= number <= upper:
        raise ValueError(f"{name} must be between {lower:g} and {upper:g}.")
    return number


def validate_input(payload: Mapping[str, Any]) -> pd.DataFrame:
    """Validate public inference inputs and return one model-ready feature row."""
    if not isinstance(payload, Mapping):
        raise TypeError("Input must be a mapping of feature names to values.")
    missing = [key for key in REQUIRED_INPUTS if key not in payload]
    if missing:
        raise ValueError(f"Missing required inputs: {', '.join(missing)}.")

    category = payload["category"]
    if not isinstance(category, str) or not category.strip():
        raise TypeError("category must be a non-empty string.")

    row: dict[str, Any] = {
        "category": category.strip().lower(),
        "size": _numeric_input("size", payload["size"], required=True),
        "height_cm": _numeric_input("height_cm", payload["height_cm"], required=True),
        "bust_in": _numeric_input("bust_in", payload.get("bust_in"), required=False),
        "hips_in": _numeric_input("hips_in", payload.get("hips_in"), required=False),
        "waist_in": _numeric_input("waist_in", payload.get("waist_in"), required=False),
    }
    return pd.DataFrame([{name: row[name] for name in FEATURE_COLUMNS}])


def predict_many(
    payload: Mapping[str, Any],
    sizes: Sequence[float],
    model_path: str | Path = MODEL_PATH,
) -> list[dict[str, Any]]:
    """Score multiple candidate sizes in one model call."""
    if isinstance(sizes, (str, bytes)) or not isinstance(sizes, Sequence):
        raise TypeError("Candidate sizes must be a sequence of numeric values.")
    if len(sizes) == 0:
        raise ValueError("Provide at least one numeric candidate size.")
    if not isinstance(payload, Mapping):
        raise TypeError("Input must be a mapping of feature names to values.")

    feature_rows = []
    for size in sizes:
        candidate = {**payload, "size": size}
        feature_rows.append(validate_input(candidate))
    features = pd.concat(feature_rows, ignore_index=True)
    artifact = Path(model_path)
    if not artifact.is_file():
        raise FileNotFoundError(
            f"Trained model not found at {artifact}. Train it with `uv run python -m src.model`."
        )

    model = joblib.load(artifact)
    all_probabilities = model.predict_proba(features)
    predictions = model.predict(features)
    classes = [str(label) for label in model.classes_]
    results = []
    for prediction, probabilities in zip(
        predictions,
        all_probabilities,
        strict=True,
    ):
        probability_map = {
            DISPLAY_LABELS[label]: float(probability)
            for label, probability in zip(classes, probabilities, strict=True)
        }
        results.append(
            {
                "prediction": DISPLAY_LABELS[str(prediction)],
                "probabilities": probability_map,
            }
        )
    return results


def predict(
    payload: Mapping[str, Any],
    model_path: str | Path = MODEL_PATH,
) -> dict[str, Any]:
    """Return a display-ready predicted class and probabilities by class."""
    if not isinstance(payload, Mapping) or "size" not in payload:
        raise ValueError("A numeric 'size' input is required.")
    return predict_many(payload, [payload["size"]], model_path=model_path)[0]
