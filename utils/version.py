import hashlib
from pathlib import Path


def get_file_hash(filepath: str) -> str:
    with Path(filepath).open("rb") as f:
        file_bytes = f.read()
    return hashlib.sha256(file_bytes).hexdigest()


def compute_version_hash(files_to_check: list[str]) -> str:
    combined = ""
    for path in files_to_check:
        if Path(path).exists():
            combined += get_file_hash(path)
    return hashlib.sha256(combined.encode()).hexdigest()[:10]  # Short signature
