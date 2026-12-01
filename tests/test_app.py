from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "app.py"


def test_advisor_shows_measurement_comparison_without_ml_recommendation() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()

    assert not app.exception
    assert not app.metric
    assert any(widget.label == "Como você prefere o caimento?" for widget in app.radio)

    sizes_input = next(widget for widget in app.text_input if widget.label == "Tamanhos disponíveis")
    sizes_input.set_value("M, G")
    app.run()
    app.number_input[2].set_value(96)
    app.run()
    app.session_state["garment_chart"] = {
        "edited_rows": {
            0: {"Busto da peça (cm)": 100},
            1: {"Busto da peça (cm)": 108},
        },
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    app.button[0].click().run()

    assert not app.exception
    assert any(
        heading.value == "Diferenças por tamanho e região"
        for heading in app.subheader
    )
    assert any(
        "Comparação matemática disponível" in element.value
        for element in app.info
    )
    assert any(
        "não há regras validadas" in element.value
        for element in app.warning
    )
    assert not any(metric.label == "Tamanho com maior P(Fit) estimado" for metric in app.metric)
    assert any(
        heading.value == "Baseline estatístico histórico ModCloth"
        for heading in app.subheader
    )
    assert any(
        dataframe.value["Peça − corpo (cm)"].tolist()[:2] == [4.0, 12.0]
        for dataframe in app.dataframe
        if "Peça − corpo (cm)" in dataframe.value.columns
    )

    app.radio[0].set_value("Solto").run()
    assert not any(
        heading.value == "Diferenças por tamanho e região"
        for heading in app.subheader
    )


def test_flat_garment_measurements_are_not_compared_as_circumferences() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    sizes_input = next(widget for widget in app.text_input if widget.label == "Tamanhos disponíveis")
    sizes_input.set_value("M")
    app.run()
    app.number_input[2].set_value(96)
    app.run()
    app.session_state["garment_chart"] = {
        "edited_rows": {0: {"Busto da peça (cm)": 50}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    app.radio[1].set_value("Medidas planas (peça deitada)").run()
    app.button[0].click().run()

    assert not app.exception
    assert any(
        "não estão descritas como circunferências" in element.value
        for element in app.error
    )
    assert any(
        pd.isna(row["Peça − corpo (cm)"])
        for dataframe in app.dataframe
        if "Peça − corpo (cm)" in dataframe.value.columns
        for row in dataframe.value.to_dict(orient="records")
    )


def test_app_reports_missing_category_measurements_before_comparing() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    sizes_input = next(
        widget for widget in app.text_input if widget.label == "Tamanhos disponíveis"
    )
    sizes_input.set_value("M")
    app.run()
    app.button[0].click().run()

    assert not app.exception
    assert any(
        "Informe pelo menos uma medida corporal" in element.value
        for element in app.error
    )


def test_app_allows_partial_comparison_for_bottom_category() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    sizes_input = next(
        widget for widget in app.text_input if widget.label == "Tamanhos disponíveis"
    )
    sizes_input.set_value("M")
    app.run()
    app.selectbox[0].set_value("bottom").run()
    app.number_input[3].set_value(82)
    app.run()
    app.session_state["garment_chart"] = {
        "edited_rows": {0: {"Cintura da peça (cm)": 90}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    app.button[0].click().run()

    assert not app.exception
    assert any(
        "Comparação matemática disponível" in element.value for element in app.info
    )
    comparison = next(
        dataframe.value
        for dataframe in app.dataframe
        if "Peça − corpo (cm)" in dataframe.value.columns
    )
    assert comparison.loc[comparison["Região"] == "Cintura", "Peça − corpo (cm)"].iloc[0] == 8
    assert comparison.loc[comparison["Região"] == "Quadril", "Estado"].iloc[0] == (
        "Faltam as duas medidas"
    )
