from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable


SUPPORTED_RESUME_EXTENSIONS = {".pdf", ".docx"}


def normalize_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def normalize_text_for_matching(text: str) -> str:
    """
    Lowercase and replace punctuation with spaces so phrase matching is easier.
    """
    if not text:
        return ""
    text = text.replace("\x00", " ")
    text = re.sub(r"[^a-zA-Z0-9+#./\-\s]", " ", text)
    text = re.sub(r"[\s_]+", " ", text)
    return text.strip().lower()


def dedupe_preserve_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        value = normalize_text(item)
        if value and value not in seen:
            seen.add(value)
            output.append(value)
    return output


def split_comma_list(value: Any) -> list[str]:
    """
    Accepts:
      - list[str]
      - comma-separated string
      - single string
      - None
    Returns a cleaned list of strings.
    """
    if value is None:
        return []

    if isinstance(value, list):
        raw_items = value
    elif isinstance(value, str):
        raw_items = value.split(",")
    else:
        raw_items = [str(value)]

    cleaned = []
    for item in raw_items:
        item = str(item).strip()
        if item:
            cleaned.append(item)

    return cleaned


def require_keys(config: dict[str, Any], keys: list[str]) -> None:
    missing = [k for k in keys if k not in config or config[k] in (None, "", [], {})]
    if missing:
        raise ValueError(f"Missing required config field(s): {', '.join(missing)}")


def resolve_existing_path(path_value: str | Path, root_dir: Path | None = None) -> Path:
    """
    Resolve a path robustly:
    - absolute path as-is
    - relative to cwd
    - relative to project root
    """
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    candidate = Path(path_value).expanduser()

    possible_paths = [
        candidate,
        Path.cwd() / candidate,
        root_dir / candidate,
    ]

    for path in possible_paths:
        try:
            if path.exists():
                return path.resolve()
        except OSError:
            continue

    raise FileNotFoundError(f"Resume file not found: {path_value}")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in file {path}: {e}") from e

    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(data).__name__}")

    return data


def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")

    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    tmp_path.replace(path)


def count_words(text: str) -> int:
    if not text:
        return 0
    return len(re.findall(r"\b\w+\b", text))


def count_lines(text: str) -> int:
    if not text:
        return 0
    return len([line for line in text.splitlines() if line.strip()])


def extract_years_experience(text: str) -> float | None:
    """
    Best-effort extraction from text like:
    - 2 years experience
    - 2+ years
    - 1.5 years
    """
    text = normalize_text_for_matching(text)
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", text)
    if not matches:
        return None
    try:
        values = [float(x) for x in matches]
        return max(values)
    except ValueError:
        return None


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    normalized = normalize_text_for_matching(text)
    for phrase in phrases:
        if normalize_text_for_matching(phrase) in normalized:
            return True
    return False


def find_matching_labels(text: str, taxonomy: dict[str, list[str]]) -> list[str]:
    """
    Returns canonical labels whose aliases appear in text.
    """
    normalized = normalize_text_for_matching(text)
    labels: list[str] = []

    # Check longer aliases first so "machine learning" wins over "learning"
    for canonical, aliases in taxonomy.items():
        for alias in sorted(aliases, key=len, reverse=True):
            alias_norm = normalize_text_for_matching(alias)
            if alias_norm and alias_norm in normalized:
                labels.append(canonical)
                break

    return dedupe_preserve_order(labels)


def build_search_phrases(*parts: Iterable[str]) -> list[str]:
    """
    Build clean search phrases from multiple input lists.
    Example:
      parts = (["backend", "ml"], ["intern", "internship"])
    returns:
      ["backend intern", "backend internship", "ml intern", "ml internship"]
    """
    lists = [split_comma_list(p) if isinstance(p, str) else list(p) for p in parts]
    if not lists:
        return []

    phrases = [""]
    for group in lists:
        next_phrases = []
        for prefix in phrases:
            for item in group:
                item = item.strip()
                if not item:
                    continue
                combined = f"{prefix} {item}".strip()
                next_phrases.append(combined)
        phrases = next_phrases

    return dedupe_preserve_order(phrases)


def extract_pdf_text(pdf_path: str | Path) -> str:
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF resume not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Unsupported file type for PDF parser: {path.suffix}")

    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise ImportError(
            "Missing dependency: pypdf. Install it with: pip install pypdf"
        ) from e

    try:
        reader = PdfReader(str(path))
        parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                parts.append(text.strip())
        text_full = "\n".join(parts).strip()
    except Exception as e:
        raise ValueError(f"Unexpected error opening PDF: {path} ({e})") from e

    if len(text_full) < 50:
        raise ValueError(f"PDF resume contains no extractable text: {path}")

    return text_full