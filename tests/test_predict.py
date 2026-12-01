import pytest

from src.predict import predict, predict_many, validate_input


VALID_INPUT = {
    "category": "dresses",
    "size": 8,
    "height_cm": 165,
    "bust_in": 36,
    "hips_in": 40,
    "waist_in": 30,
}


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        ({"category": "dresses", "size": 8}, ValueError),
        ({**VALID_INPUT, "size": True}, TypeError),
        ({**VALID_INPUT, "height_cm": 250}, ValueError),
        ({**VALID_INPUT, "bust_in": float("inf")}, ValueError),
        ({**VALID_INPUT, "category": ""}, TypeError),
    ],
)
def test_validate_input_rejects_invalid_values(payload: dict, error: type[Exception]) -> None:
    with pytest.raises(error):
        validate_input(payload)


def test_predict_returns_a_class_and_probabilities_from_trained_model() -> None:
    result = predict(VALID_INPUT)

    assert result["prediction"] in {"Small", "Fit", "Large"}
    assert set(result["probabilities"]) == {"Small", "Fit", "Large"}
    assert all(0 <= probability <= 1 for probability in result["probabilities"].values())
    assert sum(result["probabilities"].values()) == pytest.approx(1.0, abs=1e-6)


def test_predict_many_scores_each_available_size_with_the_real_model() -> None:
    results = predict_many(VALID_INPUT, [6, 8, 10])

    assert len(results) == 3
    for result in results:
        assert result["prediction"] in {"Small", "Fit", "Large"}
        assert set(result["probabilities"]) == {"Small", "Fit", "Large"}
        assert sum(result["probabilities"].values()) == pytest.approx(1.0, abs=1e-6)


def test_predict_many_rejects_empty_candidate_list() -> None:
    with pytest.raises(ValueError, match="at least one"):
        predict_many(VALID_INPUT, [])


def test_predict_many_rejects_non_sequence_candidate_sizes() -> None:
    with pytest.raises(TypeError, match="sequence"):
        predict_many(VALID_INPUT, 8)
