from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.fit_engine import CATEGORY_REGIONS, analyze_compatibility

METRICS_PATH = ROOT / "reports" / "metrics.json"
HISTORICAL_CLASS_LABELS_PT = {
    "Small": "Pequeno",
    "Fit": "Ajustado",
    "Large": "Grande",
}
GARMENT_CATEGORIES_PT = {
    "top": "Parte de cima",
    "bottom": "Parte de baixo",
    "dress": "Vestido",
    "outerwear": "Agasalho / casaco",
    "other": "Outra categoria (sem regra de regiões)",
}
REGION_LABELS_PT = {"bust": "Busto", "waist": "Cintura", "hips": "Quadril"}
MEASUREMENT_STATUS_PT = {
    "comparison_available": "Comparável",
    "missing_body_measurement": "Falta medida corporal",
    "missing_garment_measurement": "Falta medida da peça",
    "missing_body_and_garment_measurements": "Faltam as duas medidas",
    "incompatible_measurement_method": "Método incompatível",
}
MODEL_LABELS_PT = {
    "LogisticRegression": "Regressão logística (baseline)",
    "RandomForestClassifier": "Floresta aleatória (ajustada)",
}
SIZE_EQUIVALENCIES = (
    {
        "modcloth_letter": "XXS",
        "modcloth_us": "00",
        "brazil_letter": "PPP",
        "brazil_number": "32",
        "bust_cm": 78,
        "waist_cm": 58,
        "hips_cm": 84,
        "plus": False,
    },
    {
        "modcloth_letter": "XS",
        "modcloth_us": "0–2",
        "brazil_letter": "PP",
        "brazil_number": "34–36",
        "bust_cm": 81,
        "waist_cm": 61,
        "hips_cm": 86,
        "plus": False,
    },
    {
        "modcloth_letter": "S",
        "modcloth_us": "4–6",
        "brazil_letter": "P",
        "brazil_number": "38",
        "bust_cm": 86,
        "waist_cm": 66,
        "hips_cm": 91,
        "plus": False,
    },
    {
        "modcloth_letter": "M",
        "modcloth_us": "8–10",
        "brazil_letter": "M",
        "brazil_number": "40–42",
        "bust_cm": 91,
        "waist_cm": 71,
        "hips_cm": 96,
        "plus": False,
    },
    {
        "modcloth_letter": "L",
        "modcloth_us": "12–14",
        "brazil_letter": "G",
        "brazil_number": "44",
        "bust_cm": 99,
        "waist_cm": 79,
        "hips_cm": 104,
        "plus": False,
    },
    {
        "modcloth_letter": "XL",
        "modcloth_us": "16",
        "brazil_letter": "GG",
        "brazil_number": "46",
        "bust_cm": 107,
        "waist_cm": 86,
        "hips_cm": 112,
        "plus": False,
    },
    {
        "modcloth_letter": "1X",
        "modcloth_us": "16W–18W",
        "brazil_letter": "G1 / XG",
        "brazil_number": "48",
        "bust_cm": 114,
        "waist_cm": 94,
        "hips_cm": 119,
        "plus": True,
    },
    {
        "modcloth_letter": "2X",
        "modcloth_us": "20W–22W",
        "brazil_letter": "G2 / XXG",
        "brazil_number": "50–52",
        "bust_cm": 124,
        "waist_cm": 104,
        "hips_cm": 129,
        "plus": True,
    },
    {
        "modcloth_letter": "3X",
        "modcloth_us": "24W–26W",
        "brazil_letter": "G3",
        "brazil_number": "54–56",
        "bust_cm": 135,
        "waist_cm": 114,
        "hips_cm": 140,
        "plus": True,
    },
    {
        "modcloth_letter": "4X",
        "modcloth_us": "28W–30W",
        "brazil_letter": "G4",
        "brazil_number": "58–60",
        "bust_cm": 145,
        "waist_cm": 124,
        "hips_cm": 150,
        "plus": True,
    },
)
def format_integer_pt(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def parse_size_labels(value: str) -> list[str]:
    return [
        label.strip()
        for label in value.replace("\n", ",").split(",")
        if label.strip()
    ]


def format_measurement(value: float | None, unit: str) -> str:
    if value is None or pd.isna(value):
        return "Não informada"
    return f"{value:g} {unit}"


def validate_product_url(value: str) -> str:
    """Accept an optional HTTP(S) product reference without fetching it."""
    url = value.strip()
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("O link do produto deve começar com http:// ou https://.")
    return url


def clear_advisor_result() -> None:
    st.session_state.pop("advisor_result", None)


def reset_garment_chart() -> None:
    clear_advisor_result()
    st.session_state.pop("garment_chart", None)


def validate_comparison_inputs(
    category: str,
    available_sizes: list[str],
    measurements_cm: dict[str, float | None],
    garment_chart: pd.DataFrame,
) -> None:
    if not available_sizes:
        raise ValueError("Selecione ao menos um tamanho disponível para comparar.")
    if len({size.casefold() for size in available_sizes}) != len(available_sizes):
        raise ValueError("Cada tamanho deve ter um rótulo único.")

    garment_fields = {
        "bust": "Busto da peça (cm)",
        "waist": "Cintura da peça (cm)",
        "hips": "Quadril da peça (cm)",
    }
    comparable_region_available = any(
        measurements_cm.get(region) is not None
        and not garment_chart[garment_fields[region]].isna().all()
        for region in CATEGORY_REGIONS.get(category, ())
    )
    if CATEGORY_REGIONS.get(category) and not comparable_region_available:
        raise ValueError(
            "Informe pelo menos uma medida corporal e a medida correspondente da peça."
        )


st.set_page_config(
    page_title="Clothing Fit Advisor",
    page_icon="✦",
    layout="wide",
)

st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
    :root {
      --rose: #f7e8ef;
      --rose-strong: #b96c8a;
      --rose-dark: #75475a;
      --green: #e8f1e8;
      --green-strong: #688875;
      --ink: #38443d;
      --muted: #748078;
    }
    html, body, [class*="css"], [data-testid="stAppViewContainer"] {
      font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
      color: var(--ink);
    }
    .stApp {
      background:
        radial-gradient(ellipse at 10% 12%, rgba(247, 232, 239, .9), transparent 34%),
        radial-gradient(ellipse at 92% 20%, rgba(232, 241, 232, .95), transparent 34%),
        #fbfaf8;
    }
    .block-container {
      max-width: 1100px;
      padding: 3.2rem 1.5rem 5rem;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
      background: rgba(255, 255, 255, .88);
      border: 1px solid #eadfe2;
      border-radius: 24px;
      box-shadow: 0 18px 50px rgba(89, 72, 76, .08);
      padding: 1.35rem 1.55rem;
    }
    [data-testid="stMetric"] {
      background: linear-gradient(145deg, #fff8fb, #f1f7f0);
      border: 1px solid #eadfe2;
      padding: 1rem 1.2rem;
      border-radius: 18px;
    }
    [data-testid="stMetricValue"] {
      color: var(--rose-dark);
      font-weight: 700;
    }
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
      border-radius: 12px;
      border-color: #dedfda;
      background: #fff;
    }
    div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
      border-radius: 14px;
      min-height: 3rem;
      font-weight: 600;
      border: 0;
      background: linear-gradient(100deg, #d995ad, #89a992);
      color: #fff;
      transition: transform .15s ease, box-shadow .15s ease;
    }
    div[data-testid="stFormSubmitButton"] > button:hover {
      color: #fff;
      transform: translateY(-1px);
      box-shadow: 0 8px 18px rgba(117, 71, 90, .18);
    }
    [data-testid="stAlert"] {
      border-radius: 14px;
      border: 1px solid #eadfe2;
    }
    .eyebrow {
      color: var(--green-strong);
      text-transform: uppercase;
      letter-spacing: .16em;
      font-weight: 700;
      font-size: .75rem;
      text-align: center;
    }
    .hero-copy {
      max-width: 650px;
      margin: 0 auto 1.5rem;
      text-align: center;
      color: var(--muted);
      font-size: 1.05rem;
      line-height: 1.7;
    }
    h1, h2, h3 {
      color: var(--ink);
      letter-spacing: -.035em;
    }
    h1 {
      text-align: center;
      font-weight: 800;
    }
    .section-kicker {
      color: var(--rose-strong);
      font-size: .8rem;
      font-weight: 700;
      letter-spacing: .1em;
      text-transform: uppercase;
    }
    [data-testid="stTabs"] button {
      font-weight: 600;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
      color: var(--rose-dark);
    }
    .stCaption {
      color: var(--muted);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_metrics() -> dict[str, Any]:
    if not METRICS_PATH.is_file():
        raise FileNotFoundError(
            "reports/metrics.json is missing. Train the model with `uv run python -m src.model`."
        )
    return json.loads(METRICS_PATH.read_text())


metrics = load_metrics()

st.markdown('<p class="eyebrow">Clothing fit studio · ModCloth</p>', unsafe_allow_html=True)
st.title("Clothing Fit Advisor")
st.markdown(
    '<p class="hero-copy">Seu assistente de ajuste para compras online. Compare seu perfil '
    "com os tamanhos disponíveis e as informações reais da peça — sem adivinhar o que "
    "não foi informado."
    "</p>",
    unsafe_allow_html=True,
)
st.warning(
    "A comparação mostra diferenças entre medidas correspondentes; não classifica "
    "conforto sem regras validadas. Consulte a tabela da fabricante: elasticidade, "
    "construção e modelagem ainda não são interpretadas pelo motor."
)

form_left, form_center, form_right = st.columns([1, 3, 1])
with form_center:
    st.markdown('<p class="section-kicker">Seu perfil</p>', unsafe_allow_html=True)
    st.subheader("1. Sobre você")
    st.caption(
        "Informe suas medidas e como prefere que a roupa vista. As medidas são em centímetros."
    )
    with st.container(border=True):
        st.markdown("**Perfil corporal**")
        height_cm = st.number_input(
            "Altura (cm)",
            min_value=100.0,
            max_value=230.0,
            value=165.0,
            step=1.0,
            key="height_cm",
            on_change=clear_advisor_result,
        )
        weight_kg = st.number_input(
            "Peso (kg) · opcional",
            min_value=30.0,
            max_value=350.0,
            value=None,
            placeholder="Não informado",
            step=1.0,
            key="weight_kg",
            on_change=clear_advisor_result,
        )
        st.caption("Altura e peso são apenas contextuais e não entram na comparação V2.")
        measurement_columns = st.columns(3)
        measurements_cm: dict[str, float | None] = {}
        for column, field, title, low, high in zip(
            measurement_columns,
            ("bust", "waist", "hips"),
            ("Busto", "Cintura", "Quadril"),
            (1.0, 1.0, 1.0),
            (350.0, 350.0, 350.0),
            strict=True,
        ):
            with column:
                measurements_cm[field] = st.number_input(
                    f"{title} (cm)",
                    min_value=low,
                    max_value=high,
                    value=None,
                    placeholder="Opcional",
                    step=1.0,
                    key=f"{field}_cm",
                    on_change=clear_advisor_result,
                )
        fit_preference = st.radio(
            "Como você prefere o caimento?",
            ("Justo", "Regular", "Solto"),
            horizontal=True,
            index=1,
            key="fit_preference",
            on_change=clear_advisor_result,
        )

    with st.container(border=True):
        st.markdown("**Peça que você está considerando**")
        product_name = st.text_input(
            "Nome da peça",
            placeholder="Ex.: calça jeans reta",
            key="product_name",
            on_change=clear_advisor_result,
        )
        product_url = st.text_input(
            "Link do produto · opcional",
            placeholder="https://...",
            help="O link fica como referência. Esta versão não acessa nem extrai informações da loja.",
            key="product_url",
            on_change=clear_advisor_result,
        )
        category = st.selectbox(
            "Categoria da peça",
            tuple(GARMENT_CATEGORIES_PT),
            format_func=lambda value: GARMENT_CATEGORIES_PT[value],
            key="category",
            on_change=clear_advisor_result,
        )
        product_cut = st.selectbox(
            "Modelagem descrita pela loja · opcional",
            ("Não informada", "Reta", "Ajustada", "Ampla", "Oversized"),
            key="product_cut",
            on_change=clear_advisor_result,
        )
        fabric = st.text_input(
            "Composição do tecido · opcional",
            placeholder="Ex.: 98% algodão, 2% elastano",
            key="fabric",
            on_change=clear_advisor_result,
        )
        stretch = st.selectbox(
            "Elasticidade informada",
            ("Não informada", "Sem elastano / pouca", "Média", "Alta"),
            key="stretch",
            on_change=clear_advisor_result,
        )
        sizes_input = st.text_input(
            "Tamanhos disponíveis",
            placeholder="Ex.: P, M, G ou 44, 46, 48",
            help="Use os rótulos reais da marca, separados por vírgula.",
            key="available_sizes_input",
            on_change=reset_garment_chart,
        )
        available_sizes = parse_size_labels(sizes_input)
        garment_chart = pd.DataFrame(
            {
                "Tamanho": available_sizes,
                "Busto da peça (cm)": [None] * len(available_sizes),
                "Cintura da peça (cm)": [None] * len(available_sizes),
                "Quadril da peça (cm)": [None] * len(available_sizes),
            }
        )
        measurement_type_label = st.radio(
            "Como as medidas da peça foram obtidas?",
            ("Circunferências completas", "Medidas planas (peça deitada)"),
            horizontal=True,
            help=(
                "Medidas planas não são convertidas em circunferências; sem uma "
                "metodologia validada para a peça, não podem ser comparadas ao corpo."
            ),
            key="garment_measurement_type",
            on_change=clear_advisor_result,
        )
        st.caption(
            "Informe as medidas disponíveis por tamanho. As regiões sem valores "
            "permanecem ausentes e não são tratadas como zero."
        )
        garment_chart = st.data_editor(
            garment_chart,
            key="garment_chart",
            disabled=["Tamanho"],
            hide_index=True,
            num_rows="fixed",
            width="stretch",
            column_config={
                "Busto da peça (cm)": st.column_config.NumberColumn(
                    min_value=30.0,
                    max_value=350.0,
                    step=0.5,
                    format="%.1f cm",
                ),
                "Cintura da peça (cm)": st.column_config.NumberColumn(
                    min_value=30.0,
                    max_value=350.0,
                    step=0.5,
                    format="%.1f cm",
                ),
                "Quadril da peça (cm)": st.column_config.NumberColumn(
                    min_value=30.0,
                    max_value=350.0,
                    step=0.5,
                    format="%.1f cm",
                ),
            },
            on_change=clear_advisor_result,
        )
        garment_measurement_origin = st.text_input(
            "Origem das medidas da peça · opcional",
            placeholder="Ex.: tabela oficial da marca ou medição manual",
            key="garment_measurement_origin",
            on_change=clear_advisor_result,
        )
        review_text = st.text_area(
            "Trecho de avaliação · opcional",
            placeholder="Cole uma avaliação relevante sobre o caimento...",
            help="O texto é mostrado como contexto, mas não é analisado automaticamente nesta versão.",
            key="review_text",
            on_change=clear_advisor_result,
        )
        st.caption(
            "O motor V2 compara medidas da mesma região. Composição, modelagem, "
            "elasticidade, avaliações, peso e altura não alteram este cálculo."
        )
        submitted = st.button(
            "Comparar tamanhos",
            type="primary",
            width="stretch",
        )
        if st.button("Limpar comparação", width="stretch"):
            clear_advisor_result()
            st.rerun()

    with st.expander("Referência indicativa ModCloth / Brasil (não usada pelo motor)"):
        chart = pd.DataFrame(SIZE_EQUIVALENCIES).drop(columns="plus")
        chart = chart.rename(
            columns={
                "modcloth_letter": "ModCloth (letras)",
                "modcloth_us": "ModCloth (EUA)",
                "brazil_letter": "Brasil (letras)",
                "brazil_number": "Brasil (numeração)",
                "bust_cm": "Busto (cm)",
                "waist_cm": "Cintura (cm)",
                "hips_cm": "Quadril (cm)",
            }
        )
        st.dataframe(chart, hide_index=True, width="stretch")
        st.caption(
            "Esta tabela é apenas ilustrativa e não converte rótulos de outras "
            "marcas. A comparação V2 usa as medidas da peça informadas."
        )

if submitted:
    st.session_state.pop("advisor_result", None)
    try:
        validate_comparison_inputs(
            category,
            available_sizes,
            measurements_cm,
            garment_chart,
        )
        validated_product_url = validate_product_url(product_url)
        garment_field_names = {
            "Busto da peça (cm)": "bust",
            "Cintura da peça (cm)": "waist",
            "Quadril da peça (cm)": "hips",
        }
        garment_sizes = {}
        for size, row in zip(
            available_sizes,
            garment_chart.to_dict(orient="records"),
            strict=True,
        ):
            garment_sizes[size] = {
                field: (
                    None
                    if pd.isna(row[column])
                    else float(row[column])
                )
                for column, field in garment_field_names.items()
            }
        compatibility = analyze_compatibility(
            {
                "category": category,
                "body_measurements": measurements_cm,
                "measurement_unit": "cm",
                "measurement_type": "circumference",
                "fit_preference": fit_preference,
                "origin": "Medidas informadas pela usuária",
            },
            {
                "name": product_name.strip() or "Peça informada",
                "measurement_type": (
                    "flat"
                    if measurement_type_label.startswith("Medidas planas")
                    else "circumference"
                ),
                "measurement_unit": "cm",
                "origin": garment_measurement_origin.strip()
                or "Entrada manual; fonte não informada",
                "sizes": garment_sizes,
            },
        )
        st.session_state["advisor_result"] = {
            "compatibility": compatibility,
            "profile": {
                "height_cm": height_cm,
                "weight_kg": weight_kg,
                "fit_preference": fit_preference,
            },
            "product": {
                "name": product_name.strip() or "Peça informada",
                "url": validated_product_url,
                "category": category,
                "cut": product_cut,
                "fabric": fabric.strip(),
                "stretch": stretch,
                "review_text": review_text.strip(),
            },
        }
    except (TypeError, ValueError) as error:
        st.error(f"Não foi possível comparar as medidas. Detalhes: {error}")

saved_result = st.session_state.get("advisor_result")
if saved_result:
    compatibility = saved_result["compatibility"]
    profile = saved_result["profile"]
    product = saved_result["product"]
    st.markdown("---")
    st.markdown(
        '<p class="section-kicker">Comparação de medidas</p>',
        unsafe_allow_html=True,
    )
    st.header(product["name"])
    if product["url"]:
        st.link_button("Abrir página do produto", product["url"])

    if compatibility["status"] == "recommendation_available":
        candidates = ", ".join(compatibility["recommendation"]["sizes"])
        st.success(
            "Candidatos compatíveis com as regras configuradas e validadas: "
            f"{candidates}. Os candidatos não são ordenados entre si."
        )
    elif compatibility["status"] == "comparison_available":
        st.info(
            "Comparação matemática disponível. Não há regras de conforto validadas "
            "para transformar as diferenças em uma recomendação de tamanho."
        )
    elif compatibility["status"] == "incompatible_measurements":
        st.error(
            "Não foi possível comparar: as medidas da peça não estão descritas como "
            "circunferências compatíveis com as medidas corporais."
        )
    else:
        st.warning(
            "Dados insuficientes para comparar as regiões necessárias desta categoria. "
            "Nenhum tamanho foi recomendado."
        )

    st.subheader("Diferenças por tamanho e região")
    comparison_rows = []
    for size, size_result in compatibility["sizes"].items():
        for region, measurement in size_result["measurements"].items():
            comparison_rows.append(
                {
                    "Tamanho": size,
                    "Região": REGION_LABELS_PT[region],
                    "Corpo": format_measurement(
                        measurement["body"]["value"],
                        measurement["body"]["unit"],
                    ),
                    "Peça": format_measurement(
                        measurement["garment"]["value"],
                        measurement["garment"]["unit"],
                    ),
                    "Peça − corpo (cm)": (
                        None
                        if measurement["ease_cm"] is None
                        else round(measurement["ease_cm"], 1)
                    ),
                    "Estado": MEASUREMENT_STATUS_PT[measurement["status"]],
                }
            )
    if comparison_rows:
        st.dataframe(
            pd.DataFrame(comparison_rows),
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("A categoria selecionada não possui regiões comparáveis configuradas.")
    st.caption(
        "Folga = circunferência da peça − circunferência corporal. Valores positivos "
        "indicam uma peça maior naquela região; valores negativos, menor. Isso é uma "
        "diferença matemática, não uma classificação de conforto."
    )

    if compatibility["missing_data"]:
        missing_rows = [
            {
                "Tamanho": item["size"],
                "Região": REGION_LABELS_PT[item["region"]],
                "Dado ausente": (
                    "Medida corporal"
                    if item["field"] == "body_measurement"
                    else "Medida da peça"
                ),
            }
            for item in compatibility["missing_data"]
        ]
        st.subheader("Dados ausentes")
        st.dataframe(pd.DataFrame(missing_rows), hide_index=True, width="stretch")

    if compatibility["incompatible_regions"]:
        st.subheader("Regiões não comparadas")
        st.write(
            "Não comparadas para esta categoria: "
            + ", ".join(
                REGION_LABELS_PT.get(item["region"], item["region"])
                for item in compatibility["incompatible_regions"]
            )
            + "."
        )

    st.subheader("O que foi considerado")
    st.write(
        f"Categoria: {GARMENT_CATEGORIES_PT[product['category']]}. "
        f"Preferência declarada: {profile['fit_preference'].lower()}."
    )
    st.caption(
        "O cálculo usa somente regiões corporais mapeadas para a categoria, as "
        "medidas correspondentes da peça e as unidades/metodologias informadas."
    )
    if compatibility["fit_preference_evaluated"]:
        st.write("A preferência foi avaliada para ao menos um tamanho.")
        with st.expander("Regras validadas efetivamente aplicadas"):
            for rule in compatibility["rules_used"]:
                st.write(
                    f"{REGION_LABELS_PT[rule['region']]} · {rule['criterion']} "
                    f"({rule['source']})"
                )
    else:
        st.warning(
            "A preferência de caimento não foi interpretada quantitativamente: "
            "não há regras validadas configuradas para esta categoria."
        )

    unused_inputs = [
        "altura e peso",
        "modelagem",
        "composição e elasticidade",
        "avaliações",
        "link do produto (não acessado)",
    ]
    st.subheader("Informações não utilizadas pelo motor V2")
    st.write(", ".join(unused_inputs) + ".")
    st.caption(
        f"Origem das medidas da peça: {compatibility['measurement_origins']['garment']}."
    )
    if product["review_text"]:
        with st.expander("Avaliação informada (não analisada pelo motor)"):
            st.write(product["review_text"])

    if compatibility["warnings"]:
        for warning in compatibility["warnings"]:
            st.caption(warning)

    st.markdown("---")
    st.markdown('<p class="section-kicker">Referência experimental separada</p>', unsafe_allow_html=True)
    st.subheader("Baseline estatístico histórico ModCloth")
    st.caption(
        "Estas métricas descrevem o classificador histórico; ele não participa da "
        "comparação por medidas acima e não recomenda tamanho para esta peça. "
        "Conjunto ModCloth da UCSD · "
        f"{format_integer_pt(metrics['split']['test_rows'])} avaliações · "
        f"{format_integer_pt(metrics['split']['test_users'])} pessoas não vistas durante o treino"
    )
    comparison = metrics["model_comparison"]
    comparison_frame = pd.DataFrame(
        {
            name: {
                "F1-macro": result["f1_macro"],
                "Brier multiclasses (menor é melhor)": result["brier_score"],
            }
            for name, result in comparison.items()
        }
    ).rename(index=MODEL_LABELS_PT)
    st.dataframe(
        comparison_frame.style.format("{:.3f}", decimal=",", thousands="."),
        width="stretch",
    )

    selected = metrics["best_model_test_metrics"]
    selected_model = MODEL_LABELS_PT.get(
        metrics["selection"]["model"],
        metrics["selection"]["model"],
    )
    calibration_note = (
        " com calibração sigmoide"
        if metrics["selection"]["calibration_applied"]
        else ""
    )
    st.markdown(f"**Modelo disponibilizado:** {selected_model}{calibration_note}")
    st.metric("F1-macro do modelo", f"{selected['f1_macro']:.3f}".replace(".", ","))

    labels = [
        HISTORICAL_CLASS_LABELS_PT[label.title()]
        for label in metrics["classes"]
    ]
    confusion = pd.DataFrame(
        selected["confusion_matrix"],
        index=[f"Real: {label}" for label in labels],
        columns=[f"Previsto: {label}" for label in labels],
    )
    st.subheader("Matriz de confusão")
    st.dataframe(confusion, width="stretch")

    st.subheader("Precisão e revocação por classe")
    class_metrics = pd.DataFrame(selected["per_class"]).T[
        ["precision", "recall", "f1_score", "support"]
    ]
    class_metrics = class_metrics.rename(
        index={
            label: HISTORICAL_CLASS_LABELS_PT[label.title()]
            for label in class_metrics.index
        },
        columns={
            "precision": "Precisão",
            "recall": "Revocação",
            "f1_score": "F1",
            "support": "Exemplos",
        },
    )
    st.dataframe(
        class_metrics.style.format(
            "{:.3f}",
            subset=["Precisão", "Revocação", "F1"],
            decimal=",",
            thousands=".",
        ).format("{:.0f}", subset=["Exemplos"]),
        width="stretch",
    )

    split = metrics["split"]
    st.caption(
        f"A separação foi feita por pessoa (GroupShuffleSplit). Sobreposição entre "
        f"treino e avaliação: {format_integer_pt(split['test_user_overlap_count'])} pessoas. O "
        "pré-processamento é ajustado somente nos dados de treino de cada fold."
    )
