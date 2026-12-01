import csv
from pathlib import Path

import pytest

from src.fit_engine import analyze_compatibility
from src.garment_data import FIELDS, load_garment_measurements


def test_real_source_measurements_have_complete_provenance() -> None:
    measurements = load_garment_measurements()

    assert len(measurements) == 16
    assert {measurement.product_id for measurement in measurements} == {
        "diamond-fashion-basics-tee"
    }
    assert {measurement.commercial_size for measurement in measurements} == {
        "P",
        "M",
        "G",
        "GG",
    }
    assert all(
        measurement.source_url.startswith("https://")
        for measurement in measurements
    )
    assert all(measurement.measurement_method for measurement in measurements)
    assert all(
        measurement.verification_status
        == "source_values_confirmed_method_unspecified"
        for measurement in measurements
    )


def test_motor_refuses_real_flat_chest_widths_as_body_circumferences() -> None:
    measurements = load_garment_measurements()
    bust_by_size = {
        measurement.commercial_size: {"bust": measurement.value}
        for measurement in measurements
        if measurement.region == "bust"
    }
    result = analyze_compatibility(
        {
            "category": "top",
            "body_measurements": {"bust": 96},
            "measurement_unit": "cm",
            "measurement_type": "circumference",
            "fit_preference": "regular",
            "origin": "fixture de teste",
        },
        {
            "measurement_unit": "cm",
            "measurement_type": "flat",
            "origin": measurements[0].source_url,
            "sizes": bust_by_size,
        },
    )

    assert result["status"] == "incompatible_measurements"
    assert result["recommendation"] is None
    assert all(
        size["measurements"]["bust"]["ease_cm"] is None
        and size["measurements"]["bust"]["status"]
        == "incompatible_measurement_method"
        for size in result["sizes"].values()
    )


def test_loader_rejects_missing_provenance_and_invalid_values(tmp_path: Path) -> None:
    valid_row = {
        "product_id": "item-1",
        "product_name": "Garment",
        "brand": "Brand",
        "category": "top",
        "source_url": "https://example.com/product",
        "collected_on": "2026-11-30",
        "commercial_size": "M",
        "region": "bust",
        "value": "50",
        "unit": "cm",
        "measurement_type": "flat",
        "measurement_method": "Width measured across the garment",
        "source_type": "official_product_page",
        "verification_status": "source_values_confirmed_method_unspecified",
        "notes": "Not a circumference.",
    }

    for field, value, message in (
        ("measurement_method", "", "missing required provenance"),
        ("value", "-1", "positive and finite"),
    ):
        row = dict(valid_row)
        row[field] = value
        path = tmp_path / f"{field}.csv"
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow(row)

        with pytest.raises(ValueError, match=message):
            load_garment_measurements(path)
