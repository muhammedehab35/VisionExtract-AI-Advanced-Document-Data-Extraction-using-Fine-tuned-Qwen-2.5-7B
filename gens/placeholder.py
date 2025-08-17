from google import genai
from google.genai.types import GenerateContentConfig

PROMPT = (
    "Remplacez [XXX] dans la phrase entourée de {{ et }} par le mot ou groupe de mots "
    "le plus approprié en tenant compte du contexte global. Assurez-vous que la phrase "
    "modifiée reste naturelle et cohérente avec le paragraphe, y compris la "
    "ponctuation et le ton. Renvoyez uniquement cette phrase avec [XXX] remplacé. "
    "Si aucun remplacement pertinent n'est possible, renvoyez DELETE_IT sans aucun "
    "autre texte."
)


def resolve_placeholder_gemini(
    transition: str,
    para_a: str,
    para_b: str,
    client: genai.Client,
    model: str = "gemini-2.0-flash",
) -> tuple[str, int | None, int | None]:
    if "[XXX]" not in transition:
        return transition, None, None
    response = client.models.generate_content(
        model=model,
        contents=f"{para_a.strip()}\n\n{{{{{transition}}}}}\n\n{para_b.strip()}",
        config=GenerateContentConfig(system_instruction=PROMPT),
    )
    res_text = response.text
    if res_text is None:
        raise ValueError("Response text is None")
    content = res_text.strip()

    usage_metadata = response.usage_metadata
    if usage_metadata is None:
        raise ValueError("Usage metadata is None")
    prompt_tokens = usage_metadata.prompt_token_count
    completion_tokens = usage_metadata.candidates_token_count

    if "DELETE_IT" in content:
        return transition.split("[XXX]")[0].strip(), None, None

    content = (
        content.replace("{", "")
        .replace("}", "")
        .replace("[", "")
        .replace("]", "")
        .strip()
    )
    return content, prompt_tokens, completion_tokens


def resolve_placeholder_gemma(
    transition: str,
    para_a: str,
    para_b: str,
    client: genai.Client,
    model: str = "gemma-3-27b-it",
) -> tuple[str, int | None, int | None]:
    if "[XXX]" not in transition:
        return transition, None, None
    response = client.models.generate_content(
        model=model,
        contents=f"{PROMPT}\n\n\n{para_a.strip()}\n\n{transition}\n\n{para_b.strip()}",
    )
    res_text = response.text
    if res_text is None:
        raise ValueError("Response text is None")
    content = res_text.strip()

    usage_metadata = response.usage_metadata
    if usage_metadata is None:
        raise ValueError("Usage metadata is None")
    prompt_tokens = usage_metadata.prompt_token_count
    completion_tokens = usage_metadata.candidates_token_count

    if "DELETE_IT" in content:
        return transition.split("[XXX]")[0].strip(), None, None
    content = (
        content.replace("{", "")
        .replace("}", "")
        .replace("[", "")
        .replace("]", "")
        .strip()
    )
    return content, prompt_tokens, completion_tokens
