import json
from pathlib import Path
from typing import Any
from config import DATA_DIR, FORBIDDEN_FILES


def _assert_allowed_path(path: Path) -> None:
    resolved = path.resolve()
    if resolved in FORBIDDEN_FILES:
        raise PermissionError(f"Access denied to evaluation-only file: {resolved.name}")


def load_json(rel_path: str) -> Any:
    path = DATA_DIR / rel_path
    _assert_allowed_path(path)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(rel_path: str) -> list[dict]:
    path = DATA_DIR / rel_path
    _assert_allowed_path(path)
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def load_characters() -> dict:
    return load_json("story/characters.json")


def load_story_documents() -> list[dict]:
    return load_jsonl("story/documents.jsonl")


def load_story_requests() -> list[dict]:
    return load_jsonl("story/requests.jsonl")


def load_annotations_metadata() -> list[dict]:
    return load_jsonl("annotations/metadata.jsonl")


def load_document_types() -> list[dict]:
    return load_jsonl("annotations/document_type.jsonl")


def check_data_connection() -> dict:
    chars = load_characters()
    docs = load_story_documents()
    reqs = load_story_requests()
    meta = load_annotations_metadata()
    return {
        "data_dir_exists": DATA_DIR.exists(),
        "characters_loaded": len(chars) if isinstance(chars, (list, dict)) else 0,
        "story_documents": len(docs),
        "story_requests": len(reqs),
        "metadata_records": len(meta),
    }


if __name__ == "__main__":
    print(json.dumps(check_data_connection(), indent=2))