from typing import TypedDict

import streamlit as st


class ModelOption(TypedDict):
    id: str
    kind: str
    prompt: float
    completion: float
    max_examples: int


MODEL_OPTIONS: dict[str, ModelOption] = {
    "Gemini 2.5 Flash Lite": {
        "id": "gemini-2.5-flash-lite-preview-06-17",
        "kind": "gemini",
        "prompt": 0.00010,
        "completion": 0.0004,
        "max_examples": 100,
    },
    "Gemini 2.5 Flash": {
        "id": "gemini-2.5-flash-preview-05-20",
        "kind": "gemini",
        "prompt": 0.00015,
        "completion": 0.0006,
        "max_examples": 100,
    },
    "Gemini 2.5 Flash (Tuned Rev.03)": {
        "id": "projects/38433808971/locations/us-east4/endpoints/4649803887539126272",
        "kind": "tuned-gemini",
        "prompt": 0.00015,
        "completion": 0.0006,
        "max_examples": 100,
    },
}


def layout_title_and_input() -> str:
    st.title("🇫🇷 Générateur de transitions françaises")
    st.markdown(
        "Remplace chaque `TRANSITION` par une phrase de 5 mots sans répétition de mots."
    )
    return st.text_area("📝 Collez le texte contenant des `TRANSITION`", height=300)


def show_output(text: str) -> None:
    st.text_area("📝 Texte avec transitions :", text, height=300)


def show_warning_or_error(*, missing: bool = False, not_enough: bool = False) -> None:
    if missing:
        st.warning("Aucune balise `TRANSITION` trouvée.")
    if not_enough:
        st.error("Pas assez de transitions uniques. Ajoutez-en dans transitions.json.")


def show_version(version_hash: str) -> None:
    st.caption(f"🔄 Version de l'application : `{version_hash}`")


def model_selector() -> tuple[ModelOption, str]:
    model_options: dict[str, ModelOption] = MODEL_OPTIONS

    model_name = st.radio(
        "Choisissez le modèle d'IA", list(model_options.keys()), horizontal=True
    )
    model_config = model_options[model_name]
    model_id = model_config["id"]

    return model_config, model_id
