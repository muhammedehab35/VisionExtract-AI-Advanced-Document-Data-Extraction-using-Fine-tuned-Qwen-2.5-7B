import json
import sys
from pathlib import Path
from typing import cast

import spacy
from pydantic import BaseModel

if len(sys.argv) < 2:  # noqa: PLR2004
    print("Usage: python script.py <file_path>")  # noqa: T201
    sys.exit(1)

file_path = sys.argv[1]

nlp = spacy.load("fr_core_news_sm")


class TransitionExample(BaseModel):
    input: str
    output: str


class TransitionExampleNew(BaseModel):
    input: str
    output: str
    keywords: list[str]


with Path(file_path).open("r+", encoding="utf-8") as f:
    data = cast("list[dict[str, str]]", json.load(f))
    examples = [TransitionExample(**ex) for ex in data]

    new_examples: list[TransitionExampleNew] = []
    for example in examples:
        doc = nlp(example.output)
        keywords = [
            token.lemma_
            for token in doc
            if (token.pos_ in {"NOUN", "ADJ", "ADV", "VERB"})
            or (token.pos_ == "ADP" and token.lemma_ == "dans")
        ]
        keywords = list(set(keywords))
        new_examples.append(
            TransitionExampleNew(
                input=example.input, output=example.output, keywords=keywords
            )
        )

    f.seek(0)  # go to the beginning of the file
    json.dump([ex.model_dump() for ex in new_examples], f, ensure_ascii=False, indent=2)
    f.truncate()  # cut off anything that remains from old content
