"""Load and validate sourced garment measurements for exploratory validation."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_GARMENT_DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "validation"
    / "garment_measurements.csv"
)

FIELDS = (
    "product_id",
    "product_name",
    "brand",
    "category",
    "source_url",
    "collected_on",
    "commercial_size",
    "region",
    "value",
    "unit",
    "measurement_type",
    "measurement_method",
    "source_type",
    "verification_status",
    "notes",
)
UNITS = {"cm", "mm", "in"}
MEASUREMENT_TYPES = {"circumference", "flat", "linear"}
SOURCE_TYPES = {
    "official_manufacturer_chart",
    "official_product_page",
    "physical_measurement",
    "secondary_source",
    "unverified",
}
VERIFICATION_STATUSES = {
    "verified",
    "source_values_confirmed_method_unspecified",
    "unverified",
}


@dataclass(frozen=True)
class GarmentMeasurement:
    product_id: str
    product_name: str
    brand: str
    category: str
    source_url: str
    collected_on: date
    commercial_size: str
    region: str
    value: float
    unit: str
    measurement_type: str
    measurement_method: str
    source_type: str
    verification_status: str
    notes: str


def load_garment_measurements(
    path: str | Path = DEFAULT_GARMENT_DATA_PATH,
) -> list[GarmentMeasurement]:
    """Load measurement rows, rejecting incomplete or invalid provenance."""
    measurements: list[GarmentMeasurement] = []
    seen: set[tuple[str, str, str]] = set()

    with Path(path).open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
            raise ValueError(f"CSV columns must match the declared schema: {FIELDS}.")

        for line_number, row in enumerate(reader, start=2):
            if None in row or any(row[field] is None for field in FIELDS):
                raise ValueError(f"Row {line_number} does not match the CSV schema.")
            if any(not row[field].strip() for field in FIELDS):
                raise ValueError(f"Row {line_number} has missing required provenance.")

            try:
                value = float(row["value"])
            except ValueError as error:
                raise ValueError(f"Row {line_number} has an invalid value.") from error
            if not isfinite(value) or value <= 0:
                raise ValueError(f"Row {line_number} value must be positive and finite.")
            if row["unit"] not in UNITS:
                raise ValueError(f"Row {line_number} has an unsupported unit.")
            if row["measurement_type"] not in MEASUREMENT_TYPES:
                raise ValueError(
                    f"Row {line_number} has an unsupported measurement type."
                )
            if row["source_type"] not in SOURCE_TYPES:
                raise ValueError(f"Row {line_number} has an unsupported source type.")
            if row["verification_status"] not in VERIFICATION_STATUSES:
                raise ValueError(f"Row {line_number} has an unsupported verification status.")

            parsed_url = urlparse(row["source_url"])
            if parsed_url.scheme != "https" or not parsed_url.netloc:
                raise ValueError(f"Row {line_number} source_url must be an HTTPS URL.")
            try:
                collected_on = date.fromisoformat(row["collected_on"])
            except ValueError as error:
                raise ValueError(f"Row {line_number} has an invalid collection date.") from error

            key = (row["product_id"], row["commercial_size"], row["region"])
            if key in seen:
                raise ValueError(f"Row {line_number} duplicates measurement key {key}.")
            seen.add(key)
            measurements.append(
                GarmentMeasurement(
                    product_id=row["product_id"],
                    product_name=row["product_name"],
                    brand=row["brand"],
                    category=row["category"],
                    source_url=row["source_url"],
                    collected_on=collected_on,
                    commercial_size=row["commercial_size"],
                    region=row["region"],
                    value=value,
                    unit=row["unit"],
                    measurement_type=row["measurement_type"],
                    measurement_method=row["measurement_method"],
                    source_type=row["source_type"],
                    verification_status=row["verification_status"],
                    notes=row["notes"],
                )
            )
    return measurements
