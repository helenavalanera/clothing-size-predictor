import ast
from copy import deepcopy
from pathlib import Path

import pytest

from src.fit_engine import FitRule, analyze_compatibility


def _profile(
    *,
    category: str = "top",
    measurements: dict | None = None,
    unit: str = "cm",
    measurement_type: str = "circumference",
    preference: str = "regular",
) -> dict:
    return {
        "category": category,
        "body_measurements": (
            {"bust": 96} if measurements is None else measurements
        ),
        "measurement_unit": unit,
        "measurement_type": measurement_type,
        "fit_preference": preference,
        "origin": "medição informada",
    }


def _garment(
    sizes: dict | None = None,
    *,
    unit: str = "cm",
    measurement_type: str = "circumference",
) -> dict:
    return {
        "name": "Peça de teste",
        "measurement_type": measurement_type,
        "measurement_unit": unit,
        "origin": "tabela informada",
        "sizes": {"M": {"bust": 100}} if sizes is None else sizes,
    }


@pytest.mark.parametrize(
    ("body", "garment", "expected_ease"),
    [(96, 100, 4), (100, 96, -4), (96, 96, 0)],
)
def test_calculates_garment_minus_body_ease(body, garment, expected_ease) -> None:
    result = analyze_compatibility(
        _profile(measurements={"bust": body}),
        _garment({"M": {"bust": garment}}),
    )

    measurement = result["sizes"]["M"]["measurements"]["bust"]
    assert measurement["ease_cm"] == pytest.approx(expected_ease)
    assert measurement["status"] == "comparison_available"


def test_normalizes_inch_and_millimeter_values_to_centimeters() -> None:
    result = analyze_compatibility(
        _profile(measurements={"bust": 36}, unit="in"),
        _garment({"M": {"bust": 960}}, unit="mm"),
    )

    measurement = result["sizes"]["M"]["measurements"]["bust"]
    assert measurement["body"]["value"] == 36
    assert measurement["garment"]["value"] == 960
    assert measurement["body_normalized_cm"] == pytest.approx(91.44)
    assert measurement["garment_normalized_cm"] == pytest.approx(96)
    assert measurement["ease_cm"] == pytest.approx(4.56)


def test_missing_values_are_not_replaced_with_zero() -> None:
    result = analyze_compatibility(
        _profile(measurements={"bust": None}),
        _garment({"M": {"bust": None}}),
    )

    measurement = result["sizes"]["M"]["measurements"]["bust"]
    assert measurement["body_normalized_cm"] is None
    assert measurement["garment_normalized_cm"] is None
    assert measurement["ease_cm"] is None
    assert measurement["status"] == "missing_body_and_garment_measurements"
    assert {
        (item["size"], item["region"], item["field"])
        for item in result["missing_data"]
    } == {
        ("M", "bust", "body_measurement"),
        ("M", "bust", "garment_measurement"),
    }
    assert result["status"] == "insufficient_data"


@pytest.mark.parametrize("value", [0, -1, float("inf"), float("nan"), True, "96"])
def test_rejects_invalid_measurement_values(value) -> None:
    expected_error = TypeError if isinstance(value, (bool, str)) else ValueError
    with pytest.raises(expected_error):
        analyze_compatibility(
            _profile(measurements={"bust": value}),
            _garment(),
        )


def test_comparison_compares_multiple_sizes_and_only_category_regions() -> None:
    result = analyze_compatibility(
        _profile(category="bottom", measurements={"waist": 82, "hips": 104, "bust": 96}),
        _garment(
            {
                "M": {"waist": 88, "hips": 108, "bust": 102},
                "G": {"waist": 96, "hips": 116, "bust": 110},
            }
        ),
    )

    assert result["status"] == "comparison_available"
    assert set(result["sizes"]) == {"M", "G"}
    assert result["sizes"]["M"]["measurements"]["waist"]["ease_cm"] == 6
    assert result["sizes"]["G"]["measurements"]["hips"]["ease_cm"] == 12
    assert result["sizes"]["M"]["incompatible_regions"] == [
        {
            "region": "bust",
            "reason": "A região não faz parte das regiões comparáveis desta categoria.",
        }
    ]


def test_unknown_category_and_incomplete_body_report_insufficient_data() -> None:
    unknown_category = analyze_compatibility(
        _profile(category="lingerie", measurements={"bust": 96}),
        _garment(),
    )
    incomplete = analyze_compatibility(
        _profile(category="dress", measurements={"bust": 96}),
        _garment({"M": {"bust": 100}}),
    )

    assert unknown_category["status"] == "insufficient_data"
    assert unknown_category["recommendation"] is None
    assert incomplete["status"] == "comparison_available"
    assert incomplete["sizes"]["M"]["measurements"]["waist"]["status"] == (
        "missing_body_and_garment_measurements"
    )
    assert incomplete["sizes"]["M"]["measurements"]["hips"]["status"] == (
        "missing_body_and_garment_measurements"
    )


def test_flat_measurements_are_preserved_but_never_compared_as_circumferences() -> None:
    result = analyze_compatibility(
        _profile(measurements={"bust": 96}),
        _garment({"M": {"bust": 50}}, measurement_type="flat"),
    )

    measurement = result["sizes"]["M"]["measurements"]["bust"]
    assert result["status"] == "incompatible_measurements"
    assert result["recommendation"] is None
    assert measurement["garment"]["value"] == 50
    assert measurement["garment_normalized_cm"] == 50
    assert measurement["ease_cm"] is None
    assert measurement["status"] == "incompatible_measurement_method"


def test_preference_without_validated_rules_does_not_make_recommendation() -> None:
    result = analyze_compatibility(_profile(), _garment())

    assert result["status"] == "comparison_available"
    assert result["fit_preference_evaluated"] is False
    assert result["recommendation"] is None
    assert any("Não existem regras validadas" in warning for warning in result["warnings"])


def test_validated_rules_can_return_candidates_without_ranking_them() -> None:
    rules = [
        FitRule(
            category="top",
            region="bust",
            preference="regular",
            criterion="Intervalo de folga validado para o produto de referência",
            source="protocolo de ajuste aprovado",
            validation_status="validated",
            minimum_ease_cm=3,
            maximum_ease_cm=6,
        )
    ]
    result = analyze_compatibility(
        _profile(),
        _garment({"M": {"bust": 100}, "G": {"bust": 108}}),
        rules=rules,
    )

    assert result["status"] == "recommendation_available"
    assert result["fit_preference_evaluated"] is True
    assert result["recommendation"]["sizes"] == ["M"]
    assert result["sizes"]["M"]["preference_evaluation"]["status"] == "criteria_met"
    assert result["sizes"]["G"]["preference_evaluation"]["status"] == "criteria_not_met"


def test_multiple_rule_matches_are_returned_without_arbitrary_ranking() -> None:
    rule = FitRule(
        category="top",
        region="bust",
        preference="regular",
        criterion="Intervalo de folga validado para o produto de referência",
        source="protocolo de ajuste aprovado",
        validation_status="validated",
        minimum_ease_cm=3,
        maximum_ease_cm=6,
    )
    result = analyze_compatibility(
        _profile(),
        _garment({"M": {"bust": 100}, "G": {"bust": 101}}),
        rules=[rule],
    )

    assert result["recommendation"]["sizes"] == ["M", "G"]
    assert "não ordena" in result["warnings"][0].lower()


def test_unvalidated_rule_is_not_used_and_rule_needs_evidence() -> None:
    unvalidated_rule = FitRule(
        category="top",
        region="bust",
        preference="regular",
        criterion="Limite provisório",
        source="hipótese não validada",
        validation_status="unvalidated",
        minimum_ease_cm=0,
    )
    result = analyze_compatibility(
        _profile(),
        _garment(),
        rules=[unvalidated_rule],
    )

    assert result["recommendation"] is None
    assert result["rules_used"] == []

    with pytest.raises(ValueError, match="source or justification"):
        analyze_compatibility(
            _profile(),
            _garment(),
            rules=[
                FitRule(
                    category="top",
                    region="bust",
                    preference="regular",
                    criterion="Regra sem fonte",
                    source="",
                    validation_status="validated",
                    minimum_ease_cm=0,
                )
            ],
        )


def test_rejects_incompatible_unit_and_measurement_category_combinations() -> None:
    with pytest.raises(ValueError, match="one of cm"):
        analyze_compatibility(
            _profile(unit="foot"),
            _garment(),
        )
    with pytest.raises(ValueError, match="region must apply to its category"):
        analyze_compatibility(
            _profile(),
            _garment(),
            rules=[
                FitRule(
                    category="top",
                    region="hips",
                    preference="regular",
                    criterion="Regra inválida para categoria",
                    source="fonte",
                    validation_status="validated",
                    minimum_ease_cm=0,
                )
            ],
        )


def test_analysis_is_deterministic_and_does_not_mutate_inputs() -> None:
    profile = _profile(measurements={"bust": 96, "waist": None})
    garment = _garment({"M": {"bust": 100, "waist": None}})
    original_profile = deepcopy(profile)
    original_garment = deepcopy(garment)

    first = analyze_compatibility(profile, garment)
    second = analyze_compatibility(profile, garment)

    assert first == second
    assert profile == original_profile
    assert garment == original_garment


def test_engine_has_no_ui_or_historical_model_imports() -> None:
    source = Path(__file__).resolve().parents[1] / "src" / "fit_engine.py"
    tree = ast.parse(source.read_text())
    imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    imports.update(
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    )

    assert not {"streamlit", "src.model", "src.predict"} & imports
