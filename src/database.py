import sqlite3
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS refined_trends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_raw_id TEXT,
    raw_topic TEXT NOT NULL,
    normalized_topic TEXT NOT NULL,
    category TEXT NOT NULL,
    region TEXT NOT NULL,
    trend_score REAL,
    growth_status TEXT NOT NULL,
    explanation TEXT NOT NULL,
    source_file TEXT NOT NULL,
    processed_at TEXT NOT NULL
);
"""


def create_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.execute(SCHEMA)
        connection.commit()


def save_refined_trends(db_path: Path, records: list[dict[str, Any]]) -> None:
    create_database(db_path)
    with sqlite3.connect(db_path) as connection:
        connection.execute("DELETE FROM refined_trends")
        connection.executemany(
            """
            INSERT INTO refined_trends (
                source_raw_id, raw_topic, normalized_topic, category, region,
                trend_score, growth_status, explanation, source_file, processed_at
            ) VALUES (
                :source_raw_id, :raw_topic, :normalized_topic, :category, :region,
                :trend_score, :growth_status, :explanation, :source_file, :processed_at
            )
            """,
            records,
        )
        connection.commit()


def load_refined_trends(db_path: Path) -> list[dict[str, Any]]:
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT * FROM refined_trends ORDER BY id").fetchall()
    return [dict(row) for row in rows]
