import json
import os
import random
from pathlib import Path
from typing import cast

from pydantic import BaseModel


class TransitionExample(BaseModel):
    input: str
    output: str
    keywords: list[str]


def load_examples() -> list[TransitionExample]:
    with Path("transitions.json").open("r", encoding="utf-8") as f:
        data = json.load(f)
    examples = [TransitionExample(**ex) for ex in data]

    # Filter out examples with "[XXX]" in output
    examples = [ex for ex in examples if "[XXX]" not in ex.output]

    # shuffle examples
    random.shuffle(examples)

    # Filter unique by keywords (regardless of order)
    seen: set[frozenset[str]] = set()
    unique_examples: list[TransitionExample] = []
    for ex in examples:
        key = frozenset(ex.keywords)
        if key not in seen:
            seen.add(key)
            unique_examples.append(ex)
    # print(f"Loaded {len(unique_examples)} unique examples from transitions.json")

    return unique_examples


class ServiceAccountKey(BaseModel):
    type: str
    project_id: str
    private_key_id: str
    private_key: str
    client_email: str
    client_id: str
    auth_uri: str
    token_uri: str
    auth_provider_x509_cert_url: str
    client_x509_cert_url: str
    universe_domain: str | None = None


def load_service_account() -> ServiceAccountKey:
    json_str = os.environ["GCP_SERVICE_ACCOUNT"]
    data = cast("dict[str, str]", json.loads(json_str))
    return ServiceAccountKey(**data)
