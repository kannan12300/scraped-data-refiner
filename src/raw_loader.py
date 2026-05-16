import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

from src.logger import get_logger


TOPIC_FIELDS = ("topic", "title", "query", "keyword", "name", "trend")
SCORE_FIELDS = ("score", "value", "trend_score", "traffic", "interest")
REGION_FIELDS = ("region", "geo", "country")
DATE_FIELDS = ("timestamp", "date", "created_at", "updated_at")
ID_FIELDS = ("id", "raw_id", "source_raw_id")


def load_raw_records(files: list[Path]) -> tuple[list[dict[str, Any]], list[str]]:
    logger = get_logger(__name__)
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for file_path in files:
        if not file_path.is_file():
            continue
        try:
            loaded = load_file(file_path)
            records.extend(loaded)
            logger.info("Loaded %s records from %s", len(loaded), file_path.name)
        except Exception as exc:
            message = f"{file_path.name}: {exc}"
            errors.append(message)
            logger.error("Failed to load %s: %s", file_path.name, exc)

    logger.info("Raw records loaded: %s", len(records))
    return records, errors


def load_file(file_path: Path) -> list[dict[str, Any]]:
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        return _load_json(file_path)
    if suffix == ".jsonl":
        return _load_jsonl(file_path)
    if suffix == ".csv":
        return _load_csv(file_path)
    if suffix in {".db", ".sqlite"}:
        return _load_sqlite(file_path)
    return []


def standardize_raw_record(raw: dict[str, Any], source_file: str) -> dict[str, Any] | None:
    topic = _first_value(raw, TOPIC_FIELDS)
    if not topic:
        return None

    return {
        "source_raw_id": _first_value(raw, ID_FIELDS),
        "raw_topic": str(topic).strip(),
        "trend_score": _to_number(_first_value(raw, SCORE_FIELDS)),
        "region": _first_value(raw, REGION_FIELDS) or "Unknown",
        "growth_hint": _extract_growth_hint(raw),
        "source_file": source_file,
        "raw": raw,
    }


def _load_json(file_path: Path) -> list[dict[str, Any]]:
    payload = json.loads(file_path.read_text(encoding="utf-8"))
    rows = _extract_rows(payload)
    return _standardize_rows(rows, file_path.name)


def _load_jsonl(file_path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in file_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return _standardize_rows(rows, file_path.name)


def _load_csv(file_path: Path) -> list[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return _standardize_rows(rows, file_path.name)


def _load_sqlite(file_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with sqlite3.connect(file_path) as connection:
        connection.row_factory = sqlite3.Row
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for table in tables:
            table_name = table["name"]
            try:
                for row in connection.execute(f'SELECT * FROM "{table_name}"'):
                    rows.append(dict(row))
            except sqlite3.DatabaseError:
                continue
    return _standardize_rows(rows, file_path.name)


def _extract_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("trends", "data", "items", "records", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        return [payload]
    return []


def _standardize_rows(rows: list[dict[str, Any]], source_file: str) -> list[dict[str, Any]]:
    standardized = []
    for row in rows:
        item = standardize_raw_record(row, source_file)
        if item:
            standardized.append(item)
    return standardized


def _first_value(raw: dict[str, Any], names: tuple[str, ...]) -> Any:
    lowered = {str(key).lower(): value for key, value in raw.items()}
    for name in names:
        value = lowered.get(name)
        if value not in (None, ""):
            return value
    return None


def _to_number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        text = str(value).replace(",", "").replace("+", "").strip()
        if text.endswith("%"):
            text = text[:-1]
        return float(text)
    except (TypeError, ValueError):
        return None


def _extract_growth_hint(raw: dict[str, Any]) -> str | None:
    haystack = " ".join(str(value).lower() for value in raw.values() if value is not None)
    for status in ("exploding", "breakout", "rising", "stable", "declining"):
        if status in haystack:
            return "exploding" if status == "breakout" else status
    return None
