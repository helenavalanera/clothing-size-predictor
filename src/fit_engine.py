"""Deterministic, evidence-gated garment measurement comparison."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from numbers import Real
from typing import Any

REGIONS = ("bust", "waist", "hips")
PREFERENCES = ("justo", "regular", "solto")
CATEGORY_REGIONS = {
    "top": ("bust",),
    "bottom": ("waist", "hips"),
    "dress": ("bust", "waist", "hips"),
    "outerwear": ("bust",),
}
CATEGORY_ALIASES = {
    "tops": "top",
    "bottoms": "bottom",
    "dresses": "dress",
}
UNIT_TO_CM = {
    "cm": 1.0,
    "mm": 0.1,
    "in": 2.54,
    "inch": 2.54,
    "inches": 2.54,
}
MEASUREMENT_TYPES = ("circumference", "flat")
RULE_STATUSES = ("validated", "unvalidated", "rejected")


@dataclass(frozen=True)
class FitRule:
    """Evidence-backed acceptable ease interval for one category/region."""

    category: str
    region: str
    preference: str
    criterion: str
    source: str
    validation_status: str
    minimum_ease_cm: float | None = None
    maximum_ease_cm: float | None = None


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{name} must be a mapping.")
    return value


def _normalize_category(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TypeError("category must be a non-empty string.")
    category = value.strip().lower()
    return CATEGORY_ALIASES.get(category, category)


def _normalize_unit(value: Any, name: str) -> tuple[str, float]:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a supported unit string.")
    unit = value.strip().lower()
    if unit == "centimeter" or unit == "centimeters":
        unit = "cm"
    elif unit == "millimeter" or unit == "millimeters":
        unit = "mm"
    elif unit == "inch" or unit == "inches":
        unit = "inch"
    if unit not in UNIT_TO_CM:
        raise ValueError(f"{name} must be one of cm, mm, or in.")
    return unit, UNIT_TO_CM[unit]


def _measurement_value(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a positive finite number or None.")
    number = float(value)
    if not isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be a positive finite number.")
    return number


def _normalize_measurements(
    values: Any,
    *,
    name: str,
    factor: float,
) -> dict[str, float | None]:
    mapping = _require_mapping(values, name)
    unknown_regions = set(mapping) - set(REGIONS)
    if unknown_regions:
        raise ValueError(
            f"{name} contains unsupported regions: {sorted(map(str, unknown_regions))}."
        )
    normalized: dict[str, float | None] = {}
    for region in REGIONS:
        if region not in mapping:
            continue
        value = _measurement_value(mapping[region], f"{name}.{region}")
        normalized_value = None if value is None else value * factor
        if normalized_value is not None and not isfinite(normalized_value):
            raise ValueError(f"{name}.{region} is outside the supported numeric range.")
        normalized[region] = normalized_value
    return normalized


def _rule_bound(value: float | None, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a finite number or None.")
    number = float(value)
    if not isfinite(number):
        raise ValueError(f"{name} must be finite.")
    return number


def _validated_rules(
    rules: Sequence[FitRule],
    *,
    category: str,
    preference: str,
) -> dict[str, FitRule]:
    if isinstance(rules, (str, bytes)) or not isinstance(rules, Sequence):
        raise TypeError("rules must be a sequence of FitRule values.")

    matching: dict[str, FitRule] = {}
    seen: set[tuple[str, str, str]] = set()
    for rule in rules:
        if not isinstance(rule, FitRule):
            raise TypeError("Every configured rule must be a FitRule.")
        rule_category = _normalize_category(rule.category)
        region = rule.region.strip().lower() if isinstance(rule.region, str) else ""
        rule_preference = (
            rule.preference.strip().lower()
            if isinstance(rule.preference, str)
            else ""
        )
        if rule_category not in CATEGORY_REGIONS or region not in REGIONS:
            raise ValueError("A fit rule must use a supported category and region.")
        if region not in CATEGORY_REGIONS[rule_category]:
            raise ValueError("A fit rule region must apply to its category.")
        if rule_preference not in PREFERENCES:
            raise ValueError("A fit rule must use justo, regular, or solto.")
        if rule.validation_status not in RULE_STATUSES:
            raise ValueError("A fit rule has an unsupported validation_status.")
        if not isinstance(rule.criterion, str) or not rule.criterion.strip():
            raise ValueError("A fit rule must document its criterion.")
        if not isinstance(rule.source, str) or not rule.source.strip():
            raise ValueError("A fit rule must document its source or justification.")

        minimum = _rule_bound(rule.minimum_ease_cm, "minimum_ease_cm")
        maximum = _rule_bound(rule.maximum_ease_cm, "maximum_ease_cm")
        if minimum is None and maximum is None:
            raise ValueError("A fit rule must define at least one ease bound.")
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("minimum_ease_cm cannot exceed maximum_ease_cm.")

        key = (rule_category, region, rule_preference)
        if key in seen:
            raise ValueError(f"Duplicate fit rule for {key}.")
        seen.add(key)
        if (
            rule.validation_status == "validated"
            and rule_category == category
            and rule_preference == preference
        ):
            matching[region] = FitRule(
                category=rule_category,
                region=region,
                preference=rule_preference,
                criterion=rule.criterion.strip(),
                source=rule.source.strip(),
                validation_status=rule.validation_status,
                minimum_ease_cm=minimum,
                maximum_ease_cm=maximum,
            )
    return matching


def analyze_compatibility(
    profile: Mapping[str, Any],
    garment: Mapping[str, Any],
    *,
    rules: Sequence[FitRule] = (),
) -> dict[str, Any]:
    """Compare corresponding body/garment circumferences without guessing fit.

    All computed ease values are normalized to centimeters and use
    ``garment - body``. Recommendation candidates are returned only when
    evidence-backed, validated rules cover every relevant category region.
    """
    profile = _require_mapping(profile, "profile")
    garment = _require_mapping(garment, "garment")
    category = _normalize_category(profile.get("category"))
    preference = profile.get("fit_preference")
    if not isinstance(preference, str) or preference.strip().lower() not in PREFERENCES:
        raise ValueError("fit_preference must be justo, regular, or solto.")
    preference = preference.strip().lower()

    body_unit, body_factor = _normalize_unit(
        profile.get("measurement_unit"),
        "profile.measurement_unit",
    )
    garment_unit, garment_factor = _normalize_unit(
        garment.get("measurement_unit"),
        "garment.measurement_unit",
    )
    body_measurement_type = profile.get("measurement_type", "circumference")
    garment_measurement_type = garment.get("measurement_type")
    for name, value in (
        ("profile.measurement_type", body_measurement_type),
        ("garment.measurement_type", garment_measurement_type),
    ):
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string.")
    body_measurement_type = body_measurement_type.strip().lower()
    garment_measurement_type = garment_measurement_type.strip().lower()
    for name, value in (
        ("profile.measurement_type", body_measurement_type),
        ("garment.measurement_type", garment_measurement_type),
    ):
        if value not in MEASUREMENT_TYPES:
            raise ValueError(f"{name} must be circumference or flat.")

    body_original = _require_mapping(
        profile.get("body_measurements", {}),
        "profile.body_measurements",
    )
    sizes = _require_mapping(garment.get("sizes"), "garment.sizes")
    if not sizes:
        raise ValueError("garment.sizes must contain at least one size.")
    if any(not isinstance(size, str) or not size.strip() for size in sizes):
        raise ValueError("Every garment size must have a non-empty string label.")

    body_cm = _normalize_measurements(
        body_original,
        name="profile.body_measurements",
        factor=body_factor,
    )
    normalized_garments: dict[str, dict[str, float | None]] = {}
    for size, measurements in sizes.items():
        normalized_garments[size] = _normalize_measurements(
            measurements,
            name=f"garment.sizes[{size!r}]",
            factor=garment_factor,
        )

    applicable_regions = CATEGORY_REGIONS.get(category, ())
    matching_rules = _validated_rules(
        rules,
        category=category,
        preference=preference,
    )
    missing_data: list[dict[str, str]] = []
    warnings: list[str] = []
    explanation = [
        "Diferença calculada como medida da peça menos medida corporal.",
        "Valores convertidos para centímetros antes da comparação.",
    ]
    profile_origin = profile.get("origin")
    garment_origin = garment.get("origin")
    unsupported_regions = sorted(
        (set(body_cm) | set().union(*(set(row) for row in normalized_garments.values())))
        - set(applicable_regions)
    )
    incompatible_region_data = [
        {
            "region": region,
            "reason": "A região não faz parte das regiões comparáveis desta categoria.",
        }
        for region in unsupported_regions
    ]

    methods_compatible = (
        body_measurement_type == "circumference"
        and garment_measurement_type == "circumference"
    )
    if not methods_compatible:
        warnings.append(
            "Medidas planas não foram convertidas em circunferências; "
            "não é possível comparar metodologias diferentes."
        )
        explanation.append(
            "Nenhuma folga foi calculada porque as medidas não são todas circunferências."
        )

    known_category = category in CATEGORY_REGIONS
    if not known_category:
        warnings.append(
            f"Não há mapeamento de regiões comparáveis para a categoria '{category}'."
        )
    elif not applicable_regions:
        warnings.append("A categoria não define regiões corporais comparáveis.")

    size_results: dict[str, dict[str, Any]] = {}
    evaluated_rules: dict[str, FitRule] = {}
    for size, garment_values in normalized_garments.items():
        region_results: dict[str, dict[str, Any]] = {}
        preference_regions: dict[str, dict[str, Any]] = {}
        size_can_be_evaluated = bool(applicable_regions) and methods_compatible
        size_meets_rules = size_can_be_evaluated

        for region in applicable_regions:
            body_value_cm = body_cm.get(region)
            garment_value_cm = garment_values.get(region)
            body_value_original = body_original.get(region)
            garment_measurements_original = sizes[size]
            raw_garment_value = garment_measurements_original.get(region)
            status = "comparison_available"
            ease_cm: float | None = None

            if body_value_cm is None:
                missing_data.append(
                    {"size": size, "region": region, "field": "body_measurement"}
                )
            if garment_value_cm is None:
                missing_data.append(
                    {"size": size, "region": region, "field": "garment_measurement"}
                )
            if not methods_compatible:
                status = "incompatible_measurement_method"
            elif body_value_cm is None and garment_value_cm is None:
                status = "missing_body_and_garment_measurements"
            elif body_value_cm is None:
                status = "missing_body_measurement"
            elif garment_value_cm is None:
                status = "missing_garment_measurement"
            else:
                ease_cm = garment_value_cm - body_value_cm

            region_results[region] = {
                "body": {"value": body_value_original, "unit": body_unit},
                "body_normalized_cm": body_value_cm,
                "garment": {"value": raw_garment_value, "unit": garment_unit},
                "garment_normalized_cm": garment_value_cm,
                "ease_cm": ease_cm,
                "status": status,
                "body_origin": profile_origin,
                "garment_origin": garment_origin,
            }

            rule = matching_rules.get(region)
            if rule is None:
                preference_regions[region] = {
                    "status": "no_validated_rule",
                    "rule": None,
                }
                size_can_be_evaluated = False
                size_meets_rules = False
            elif status != "comparison_available":
                preference_regions[region] = {
                    "status": "missing_comparison_data",
                    "rule": _rule_as_dict(rule),
                }
                size_can_be_evaluated = False
                size_meets_rules = False
            else:
                assert ease_cm is not None
                meets_rule = _ease_meets_rule(ease_cm, rule)
                evaluated_rules[region] = rule
                preference_regions[region] = {
                    "status": "criteria_met" if meets_rule else "criteria_not_met",
                    "rule": _rule_as_dict(rule),
                }
                size_meets_rules = size_meets_rules and meets_rule

        size_results[size] = {
            "measurements": region_results,
            "incompatible_regions": incompatible_region_data,
            "limitations": [
                f"Medida de {region} fora das regiões usadas para {category}."
                for region in unsupported_regions
            ],
            "preference_evaluation": {
                "status": (
                    "criteria_met"
                    if size_can_be_evaluated and size_meets_rules
                    else "criteria_not_met"
                    if size_can_be_evaluated
                    else "not_evaluated"
                ),
                "regions": preference_regions,
            },
        }

    available_comparisons = any(
        measurement["status"] == "comparison_available"
        for result in size_results.values()
        for measurement in result["measurements"].values()
    )
    if methods_compatible and not matching_rules:
        warnings.append(
            "Não existem regras validadas para interpretar quantitativamente "
            "a preferência de caimento."
        )
    elif methods_compatible and any(
        result["preference_evaluation"]["status"] == "not_evaluated"
        for result in size_results.values()
    ):
        warnings.append(
            "A preferência não pôde ser avaliada para todos os tamanhos e regiões "
            "por falta de regra validada ou de medidas comparáveis."
        )

    evaluated_sizes = [
        size
        for size, result in size_results.items()
        if result["preference_evaluation"]["status"] == "criteria_met"
    ]
    fit_preference_evaluated = any(
        result["preference_evaluation"]["status"] != "not_evaluated"
        for result in size_results.values()
    )
    recommendation = (
        {
            "sizes": evaluated_sizes,
            "basis": "Todas as regras validadas aplicáveis foram atendidas.",
        }
        if evaluated_sizes
        else None
    )
    if recommendation:
        status = "recommendation_available"
    elif not methods_compatible:
        status = "incompatible_measurements"
    elif available_comparisons:
        status = "comparison_available"
    else:
        status = "insufficient_data"

    if not available_comparisons and methods_compatible:
        warnings.append(
            "Dados insuficientes para comparar qualquer região corporal da categoria."
        )
    if recommendation and len(evaluated_sizes) > 1:
        warnings.append(
            "Mais de um tamanho atende às regras; o motor não ordena os candidatos."
        )
    if not recommendation and fit_preference_evaluated:
        warnings.append(
            "Nenhum tamanho atendeu a todas as regras validadas e medidas disponíveis."
        )

    return {
        "status": status,
        "recommendation": recommendation,
        "fit_preference": preference,
        "fit_preference_evaluated": fit_preference_evaluated,
        "category": category,
        "measurement_unit_normalized": "cm",
        "measurement_type": {
            "body": body_measurement_type,
            "garment": garment_measurement_type,
        },
        "measurement_origins": {
            "body": profile_origin,
            "garment": garment_origin,
        },
        "sizes": size_results,
        "incompatible_regions": incompatible_region_data,
        "missing_data": missing_data,
        "warnings": list(dict.fromkeys(warnings)),
        "explanation": explanation,
        "rules_used": [_rule_as_dict(rule) for rule in evaluated_rules.values()],
    }


def _rule_as_dict(rule: FitRule) -> dict[str, Any]:
    return {
        "category": rule.category,
        "region": rule.region,
        "preference": rule.preference,
        "criterion": rule.criterion,
        "source": rule.source,
        "validation_status": rule.validation_status,
        "minimum_ease_cm": rule.minimum_ease_cm,
        "maximum_ease_cm": rule.maximum_ease_cm,
    }


def _ease_meets_rule(ease_cm: float, rule: FitRule) -> bool:
    if rule.minimum_ease_cm is not None and ease_cm < rule.minimum_ease_cm:
        return False
    if rule.maximum_ease_cm is not None and ease_cm > rule.maximum_ease_cm:
        return False
    return True
