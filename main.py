import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import (
    OUTPUT_DIR,
    RAW_DIR,
    ensure_data_dirs,
    load_settings,
    missing_required_ci_settings,
    running_in_github_actions,
    validate_ci_settings,
)
from src.database import load_refined_trends, save_refined_trends
from src.exporter import export_csv, export_json, write_summary
from src.github_io import GitHubIO
from src.logger import get_logger
from src.normalizer import refine_records
from src.raw_loader import load_raw_records


DB_PATH = OUTPUT_DIR / "refined_trends.sqlite"
JSON_PATH = OUTPUT_DIR / "refined_trends.json"
CSV_PATH = OUTPUT_DIR / "refined_trends.csv"
SUMMARY_PATH = OUTPUT_DIR / "run_summary.json"


def run(limit: int | None = None, region: str | None = None, upload: bool = True) -> dict[str, Any]:
    ensure_data_dirs()
    logger = get_logger(__name__)
    settings = load_settings()
    validate_ci_settings(settings)
    github = GitHubIO(settings.github_token)
    errors: list[str] = []

    source_files = github.download_source_files(
        settings.source_github_repo,
        settings.source_github_branch,
        settings.source_data_path,
        RAW_DIR,
    )
    source_files = [path for path in source_files if path.is_file()]

    raw_records, load_errors = load_raw_records(source_files)
    errors.extend(load_errors)

    refined, duplicates_removed = refine_records(
        raw_records,
        limit=limit,
        region=region,
        openai_api_key=settings.openai_api_key,
        use_ai_refinement=settings.use_ai_refinement,
    )
    logger.info("Records refined: %s", len(refined))
    logger.info("Duplicates removed: %s", duplicates_removed)

    save_refined_trends(DB_PATH, refined)
    records_with_ids = load_refined_trends(DB_PATH)
    export_json(records_with_ids, JSON_PATH)
    export_csv(records_with_ids, CSV_PATH)

    uploaded = []
    summary = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "source_files": [path.name for path in source_files],
        "raw_records_loaded": len(raw_records),
        "records_refined": len(refined),
        "duplicates_removed": duplicates_removed,
        "output_files": [str(DB_PATH), str(JSON_PATH), str(CSV_PATH), str(SUMMARY_PATH)],
        "uploads": uploaded,
        "errors": errors,
    }
    write_summary(summary, SUMMARY_PATH)

    uploaded = []
    if upload:
        uploaded = github.upload_output_files(
            settings.output_github_repo,
            settings.output_github_branch,
            settings.output_data_path,
            [DB_PATH, JSON_PATH, CSV_PATH, SUMMARY_PATH],
        )
        summary["uploads"] = uploaded
        write_summary(summary, SUMMARY_PATH)
    logger.info("Output files created: %s", ", ".join(summary["output_files"]))
    logger.info("Final summary: %s refined records, %s errors", len(refined), len(errors))
    return summary


def validate() -> int:
    settings = load_settings()
    missing = missing_required_ci_settings(settings)

    if missing:
        print("Missing optional/required GitHub run settings:", ", ".join(missing))
        if running_in_github_actions():
            print("GitHub Actions runs require these settings. Failing validation.")
            return 1
        print("Local runs can still work if files are placed in data/raw.")
    else:
        print("Configuration looks ready for GitHub input and output.")
    return 0


def export_existing() -> dict[str, Any]:
    records = load_refined_trends(DB_PATH)
    export_json(records, JSON_PATH)
    export_csv(records, CSV_PATH)
    summary = {"exported_records": len(records), "exported_at": datetime.now(timezone.utc).isoformat()}
    write_summary(summary, SUMMARY_PATH)
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Trend Refinement Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Download, refine, export, and upload trends")
    run_parser.add_argument("--limit", type=int, default=None)
    run_parser.add_argument("--region", type=str, default=None)
    run_parser.add_argument("--no-upload", action="store_true")

    subparsers.add_parser("validate", help="Validate configuration")
    subparsers.add_parser("export", help="Export JSON and CSV from existing SQLite database")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "run":
        run(limit=args.limit, region=args.region, upload=not args.no_upload)
    elif args.command == "validate":
        raise SystemExit(validate())
    elif args.command == "export":
        export_existing()


if __name__ == "__main__":
    main()
