def rebuild_article_with_transitions(
    user_input: str, transitions: list[str]
) -> tuple[str, None] | tuple[None, str]:
    parts = user_input.split("TRANSITION")

    if len(parts) != len(transitions) + 1:
        return (
            None,
            "Mismatch between number of TRANSITION markers and generated transitions.",
        )

    rebuilt_article = parts[0].strip()
    for i, t in enumerate(transitions):
        rebuilt_article += f"\n\n{t}\n\n{parts[i + 1].strip()}"

    return rebuilt_article, None
