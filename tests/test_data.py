import json

import pandas as pd

from src.data import FEATURE_COLUMNS, load_dataset, split_data


def _sample_frame() -> pd.DataFrame:
    rows = []
    for user_number in range(30):
        rows.append(
            {
                "user_id": f"user-{user_number}",
                "fit": ("small", "fit", "large")[user_number % 3],
                "category": "dresses" if user_number % 2 else "tops",
                "size": 8 + user_number % 4,
                "height_cm": 160 + user_number,
                "bust_in": 34 + user_number % 5,
                "hips_in": 38 + user_number % 7,
                "waist_in": 28 + user_number % 4,
            }
        )
    return pd.DataFrame(rows)


def test_group_split_has_no_user_overlap_and_preserves_feature_schema() -> None:
    frame = _sample_frame()
    X_train, X_test, y_train, y_test, users_train, users_test = split_data(frame)

    assert set(users_train).isdisjoint(set(users_test))
    assert set(X_train.columns) == set(FEATURE_COLUMNS)
    assert set(X_test.columns) == set(FEATURE_COLUMNS)
    assert len(X_train) + len(X_test) == len(frame)
    assert len(y_train) == len(X_train)
    assert len(y_test) == len(X_test)


def test_split_rejects_missing_user_identifiers() -> None:
    frame = _sample_frame()
    frame.loc[0, "user_id"] = None

    try:
        split_data(frame)
    except ValueError as error:
        assert "Group identifiers cannot be missing" in str(error)
    else:
        raise AssertionError("Expected missing user IDs to be rejected.")


def test_load_dataset_normalizes_units_and_keeps_missing_measurements(tmp_path) -> None:
    source = tmp_path / "sample.json"
    records = [
        {
            "fit": "small",
            "user_id": "u1",
            "category": "DRESSES",
            "size": 8,
            "height": "5ft 6in",
            "bust": "36",
            "hips": "40.0",
            "waist": None,
        },
        {
            "fit": "large",
            "user_id": "u2",
            "category": "tops",
            "size": "10",
            "height": None,
        },
    ]
    source.write_text("\n".join(json.dumps(record) for record in records))

    frame = load_dataset(source)

    assert frame.loc[0, "height_cm"] == 167.64
    assert frame.loc[0, "bust_in"] == 36.0
    assert frame.loc[0, "hips_in"] == 40.0
    assert pd.isna(frame.loc[0, "waist_in"])
    assert pd.isna(frame.loc[1, "height_cm"])
    assert frame.loc[0, "category"] == "dresses"
