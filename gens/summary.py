from google import genai
from google.genai import types

PROMPT6 = (
    "Vous êtes un assistant spécialisé dans la synthèse de textes. "
    "Votre mission est de résumer le texte fourni pour le raccourcir "
    "autant que possible "
    "tout en préservant intégralement et sans la moindre modification "
    "tout segment entouré par {{…}} "
    "(orthographe, casse, ponctuation). Le résumé final doit rester cohérent et "
    "compréhensible dans son ensemble. "
    "Ne fournissez que le texte résumé, sans explications supplémentaires."
)

PROMPT = (
    "Vous êtes un assistant spécialisé dans la synthèse de textes. "
    "Votre mission est de "
    "résumer le texte fourni pour le raccourcir autant que possible, tout en "
    "respectant les consignes suivantes :\n"
    "- Ne modifiez en aucun cas le contenu entouré par {{…}} (orthographe, casse, "
    "ponctuation).\n"
    "- Seul le texte déjà entouré par {{ }} doit rester entouré — n'ajoutez jamais de "
    "{{ }} autour d'autres parties du texte.\n"
    "- Le texte résultant doit rester fluide, cohérent et compréhensible dans son "
    "ensemble.\n\n"
    "Ne fournissez que le texte résumé, sans explications supplémentaires."
)


def summarize_example_gemini(
    transition: str,
    para_a: str,
    para_b: str,
    client: genai.Client,
    model: str = "gemini-2.0-flash",
) -> tuple[str, int | None, int | None]:
    response = client.models.generate_content(
        model=model,
        contents=f"{para_a} {{{{{transition}}}}} {para_b}",
        config=types.GenerateContentConfig(
            system_instruction=PROMPT,
            temperature=0,
        ),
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

    return content, prompt_tokens, completion_tokens


def summarize_example_gemma(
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
        contents=(
            f"{PROMPT}\n\nTexte à résumer :\n{para_a} {{{{{transition}}}}} {para_b}"
        ),
        config=types.GenerateContentConfig(
            temperature=0,
        ),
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

    return content, prompt_tokens, completion_tokens
