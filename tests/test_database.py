import json

from src.database import create_database, load_refined_trends, save_refined_trends
from src.exporter import export_json


def sample_record():
    return {
        "source_raw_id": "raw-1",
        "raw_topic": "chatgpt images",
        "normalized_topic": "AI Image Generation",
        "category": "AI",
        "region": "US",
        "trend_score": 90,
        "growth_status": "exploding",
        "explanation": "AI Image Generation is an AI trend in US with exploding interest.",
        "source_file": "sample.json",
        "processed_at": "2026-05-16T00:00:00+00:00",
    }


def test_create_database_and_save_records(tmp_path):
    db_path = tmp_path / "refined.sqlite"
    create_database(db_path)
    save_refined_trends(db_path, [sample_record()])

    rows = load_refined_trends(db_path)

    assert len(rows) == 1
    assert rows[0]["id"] == 1
    assert rows[0]["normalized_topic"] == "AI Image Generation"


def test_json_export(tmp_path):
    output_path = tmp_path / "refined.json"
    export_json([{"id": 1, "normalized_topic": "AI Image Generation"}], output_path)

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload[0]["normalized_topic"] == "AI Image Generation"
