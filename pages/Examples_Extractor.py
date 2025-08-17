import json
import os
import time
from collections import defaultdict

import regex
import streamlit as st
from dotenv import load_dotenv
from google import genai

from gens.summary import summarize_example_gemini, summarize_example_gemma
from utils.docx import extract_articles_from_docx
from utils.regex import gen_splitter
from utils.ui import model_selector

load_dotenv()


@st.fragment
def summarized_examples_result() -> None:
    st.success(f"Summarized {len(short_examples)} examples")
    st.download_button(
        label="📥 Download Summarized Examples as JSON",
        data=json.dumps(short_examples),
        file_name="summarized_examples.json",
        mime="application/json",
    )


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MAX_TRANSITION_USAGE = 3
MIN_ARTICLE_PARTS = 2
MAX_ARTICLE_PARTS = 4
SLEEP_SECONDS = 1

enable_gemini = GEMINI_API_KEY is not None
enable_gemma = False

model_config, model_id, model_provider = model_selector(
    enable_gemma=enable_gemma,
    enable_gemini=enable_gemini,
)

client = genai.Client(
    api_key=GEMINI_API_KEY,
)

uploaded_file = st.file_uploader("Upload a Word (.docx) file", type=["docx"])

if uploaded_file:
    try:
        articles = extract_articles_from_docx(uploaded_file.read())
        articles = [article for article in articles if len(article["transitions"]) > 0]
        st.success(f"Found {len(articles)} articles")

        fewshot_examples: list[dict[str, str]] = []
        used_transitions: dict[str, int] = defaultdict(int)
        for article in articles:
            splitters: list[regex.Pattern[str]] = []
            article_transitions: list[str] = []
            for transition in article["transitions"]:
                splitter = gen_splitter(transition)

                if not splitter.search(article["main_para"]):
                    continue
                if used_transitions[transition] > MAX_TRANSITION_USAGE:
                    continue

                splitters.append(splitter)
                article_transitions.append(transition)

            if len(splitters) == 0:
                continue

            master_pattern = regex.compile(
                "|".join(f"(?:{r.pattern})" for r in splitters),
                flags=regex.IGNORECASE | regex.UNICODE,
            )
            parts = regex.split(master_pattern, article["main_para"])
            if MIN_ARTICLE_PARTS <= len(parts) <= MAX_ARTICLE_PARTS:
                fewshot_examples.extend(
                    {
                        "paragraph_a": parts[i],
                        "transition": article_transitions[i],
                        "paragraph_b": parts[i + 1],
                    }
                    for i in range(len(parts) - 1)
                )
            else:
                msg = (
                    f"Unexpected number of parts: {len(parts)}, "
                    f"Article: {article['main_para_intro']}"
                )
                raise ValueError(msg)  # noqa: TRY301

        total_prompt_tokens = 0
        total_completion_tokens = 0

        progress_bar = st.progress(0, "Summarizing examples...")
        short_examples: list[dict[str, str]] = []
        for i, example in enumerate(fewshot_examples):
            time.sleep(SLEEP_SECONDS)
            progress = int((i + 1) / len(fewshot_examples) * 100)
            progress_bar.progress(
                progress, f"Summarizing example {i + 1}/{len(fewshot_examples)}"
            )
            short_full_para = ""
            t_prompt = None
            t_completion = None

            if model_provider == "gemini":
                short_full_para, t_prompt, t_completion = summarize_example_gemini(
                    example["transition"],
                    example["paragraph_a"],
                    example["paragraph_b"],
                    client,
                    model_id,
                )
            elif model_provider == "gemma":
                short_full_para, t_prompt, t_completion = summarize_example_gemma(
                    example["transition"],
                    example["paragraph_a"],
                    example["paragraph_b"],
                    client,
                    model_id,
                )

            if t_prompt is not None:
                total_prompt_tokens += t_prompt
            if t_completion is not None:
                total_completion_tokens += t_completion

            short_para_parts = (
                short_full_para.replace("{", "")
                .replace("}", "")
                .split(example["transition"])
            )
            EXPECTED_SHORT_PARA_PARTS = 2
            if len(short_para_parts) != EXPECTED_SHORT_PARA_PARTS:
                continue
            short_para_a = short_para_parts[0].strip()
            short_para_b = short_para_parts[1].strip()
            if not short_para_a or not short_para_b:
                continue
            short_examples.append(
                {
                    "input": f"{short_para_a}\n{short_para_b}",
                    "output": example["transition"],
                }
            )

        summarized_examples_result()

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
    except Exception as e:  # noqa: BLE001
        st.error(f"An error occurred while processing the document: {e}")
