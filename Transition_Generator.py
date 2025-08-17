import logging
import os

import streamlit as st
from dotenv import load_dotenv
from google import genai

from gens.placeholder import resolve_placeholder_gemini
from gens.title_blurb import (
    gen_title_and_blurb_gemini,
    gen_title_and_blurb_gemma,
)
from gens.transition import (
    gen_transition_gemini,
    gen_transition_tgemini,
)
from utils.io import load_examples
from utils.layout import rebuild_article_with_transitions
from utils.logger import save_output_to_file
from utils.ui import layout_title_and_input, model_selector, show_output, show_version
from utils.version import compute_version_hash

load_dotenv()

# Initialize logger
logger = logging.getLogger(__name__)

# Get configuration from environment variables
GDRIVE_FOLDER_ID = os.getenv("GDRIVE_FOLDER_ID")
GCP_SERVICE_ACCOUNT = os.getenv("GCP_SERVICE_ACCOUNT")
LOCAL_FOLDER = os.getenv("LOCAL_FOLDER")

save_to_gdrive = GDRIVE_FOLDER_ID is not None and GCP_SERVICE_ACCOUNT is not None
save_to_local = LOCAL_FOLDER is not None


version = compute_version_hash(
    [
        "app.py",
        "transitions.json",
        "utils/io.py",
        "utils/processing.py",
        "utils/layout.py",
        "utils/display.py",
        "utils/version.py",
        "utils/title_blurb.py",
        "utils/logger.py",
    ]
)

# TODO: make this return actual model, and use it instead of client  # noqa: E501, FIX002, TD002, TD003
model_config, model_id = model_selector()

gemini_client = genai.Client(
    vertexai=True,
    project="trangen-463020",
    location="global",
)
tgemini_client = genai.Client(
    vertexai=True,
    project="38433808971",
    location="us-east4",
)

max_examples = 0
if model_config["kind"] != "tuned-gemini":
    max_examples = st.slider(
        "Nombre d'exemples few-shot utilisés",
        min_value=1,
        max_value=model_config["max_examples"],
        value=min(15, model_config["max_examples"]),
    )

text_input = layout_title_and_input()

if st.button("✨ Générer les transitions"):
    if "TRANSITION" not in text_input:
        st.warning("Aucune balise `TRANSITION` trouvée.")
        st.stop()

    examples = load_examples()
    parts = text_input.split("TRANSITION")
    pairs = list(zip(parts[:-1], parts[1:], strict=False))  # noqa: RUF007

    total_prompt_tokens = 0
    total_completion_tokens = 0

    title_blurb = ""
    t_prompt = None
    t_completion = None

    try:
        title_blurb, t_prompt, t_completion = gen_title_and_blurb_gemma(
            parts[0], client=gemini_client
        )
    except:  # noqa: E722
        title_blurb, t_prompt, t_completion = gen_title_and_blurb_gemini(
            parts[0], client=gemini_client
        )

    if t_prompt is not None:
        total_prompt_tokens += t_prompt
    if t_completion is not None:
        total_completion_tokens += t_completion

    generated_transitions: list[str] = []
    spent_keywords: set[str] = set()

    for i, (para_a, para_b) in enumerate(pairs):
        is_last = i == len(pairs) - 1
        transition = ""
        transition_keywords = []
        p_tokens = None
        c_tokens = None

        if model_config["kind"] == "gemini":
            transition, transition_keywords, p_tokens, c_tokens = gen_transition_gemini(
                para_a=para_a,
                para_b=para_b,
                examples=examples,
                client=gemini_client,
                is_last=is_last,
                model=model_id,
                max_examples=max_examples,
                spent_keywords=spent_keywords,
            )
        elif model_config["kind"] == "tuned-gemini":
            transition, transition_keywords, p_tokens, c_tokens = (
                gen_transition_tgemini(
                    para_a=para_a,
                    para_b=para_b,
                    client=tgemini_client,
                    is_last=is_last,
                    model=model_id,
                    spent_keywords=spent_keywords,
                )
            )
        if p_tokens is not None:
            total_prompt_tokens += p_tokens
        if c_tokens is not None:
            total_completion_tokens += c_tokens

        if model_config["kind"] == "gemini" or model_config["kind"] == "tuned-gemini":
            transition, p_tokens, c_tokens = resolve_placeholder_gemini(
                transition=transition,
                para_a=para_a,
                para_b=para_b,
                client=gemini_client,
                model=model_id,
            )

        if p_tokens is not None:
            total_prompt_tokens += p_tokens
        if c_tokens is not None:
            total_completion_tokens += c_tokens

        generated_transitions.append(transition)
        if not is_last:
            spent_keywords.update(transition_keywords)

    rebuilt_text, error = rebuild_article_with_transitions(
        text_input, generated_transitions
    )
    if error:
        st.error(error)
    else:
        if "Titre :" in title_blurb and "Chapeau :" in title_blurb:
            lines = title_blurb.split("\n")
            title_line = next(
                (line for line in lines if line.startswith("Titre :")), ""
            )
            chapo_line = next(
                (line for line in lines if line.startswith("Chapeau :")), ""
            )
            title_text = title_line.replace("Titre :", "").strip()
            chapo_text = chapo_line.replace("Chapeau :", "").strip()

            st.markdown("### 📜 Titre")
            st.markdown(f"**{title_text}**")
            st.markdown("&nbsp;\n&nbsp;\n&nbsp;", unsafe_allow_html=True)

            st.markdown("### ✏️ Chapeau")
            st.markdown(chapo_text)
            st.markdown("&nbsp;\n" * 6, unsafe_allow_html=True)
        else:
            title_text = "Titre non défini"
            chapo_text = "Chapeau non défini"
            st.markdown("### 📜 Titre et chapeau")
            st.markdown(title_blurb)
            st.markdown("&nbsp;\n" * 6, unsafe_allow_html=True)

        st.markdown("### 💾 Article reconstruit")
        show_output(rebuilt_text)  # pyright: ignore[reportArgumentType]

        st.markdown("### 🧩 Transitions générées")
        for i, t in enumerate(generated_transitions, 1):
            st.markdown(f"{i}. _{t}_")

        filepath = save_output_to_file(
            title_text,
            chapo_text,
            rebuilt_text,  # pyright: ignore[reportArgumentType]
            generated_transitions,
            save_to_gdrive=save_to_gdrive,
            save_to_local=save_to_local,
        )
        if filepath and save_to_gdrive:
            gdrive_url = f"https://drive.google.com/drive/folders/{GDRIVE_FOLDER_ID}"
            st.markdown(f"📁 [Voir le fichier sur Google Drive]({gdrive_url})")
        st.success(f"✅ L'article a été sauvegardé dans `{filepath}`")

        # 💰 Show estimated cost
        p_rate = model_config["prompt"]
        c_rate = model_config["completion"]
        cost = (total_prompt_tokens * p_rate + total_completion_tokens * c_rate) / 1000
        st.markdown("### 💰 Estimated Cost")
        st.markdown(
            f"**{total_prompt_tokens}** input tokens + "
            f"**{total_completion_tokens}** output tokens = "
            f"**${cost:.4f}**"
        )

show_version(version)
