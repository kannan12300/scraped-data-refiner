# Trend Refinement Agent

A small standalone Python automation script that reads raw Google Trends data, cleans it into understandable trend records, saves SQLite/JSON/CSV outputs, and uploads the refined files to another GitHub repository.

This is intentionally not a web app, SaaS backend, dashboard, queue worker, or content strategy tool.

## What It Does

1. Downloads raw files from a source GitHub repository.
2. Supports `.json`, `.jsonl`, `.csv`, `.db`, and `.sqlite` files.
3. Extracts flexible fields like `topic`, `title`, `query`, `keyword`, `score`, `region`, and `geo`.
4. Normalizes raw trend names into clean topics.
5. Removes duplicate normalized topics per region.
6. Assigns broad categories with simple rules.
7. Assigns growth status from raw hints or score thresholds.
8. Writes:
   - `data/output/refined_trends.sqlite`
   - `data/output/refined_trends.json`
   - `data/output/refined_trends.csv`
   - `data/output/run_summary.json`
9. Uploads output files to the configured refined GitHub repository.

## Files Created

```text
trend_refinement_agent/
  README.md
  requirements.txt
  .env.example
  .gitignore
  main.py
  config.py
  src/
    __init__.py
    ai_refiner.py
    github_io.py
    raw_loader.py
    normalizer.py
    classifier.py
    database.py
    exporter.py
    logger.py
  data/
    raw/.gitkeep
    output/.gitkeep
  tests/
    test_normalizer.py
    test_classifier.py
    test_database.py
  .github/
    workflows/
      refine.yml
```

## Environment Variables

Copy `.env.example` to `.env` for local runs.

```env
SOURCE_GITHUB_REPO=owner/raw-trends-repo
SOURCE_GITHUB_BRANCH=main
SOURCE_DATA_PATH=data/output

OUTPUT_GITHUB_REPO=owner/refined-trends-repo
OUTPUT_GITHUB_BRANCH=main
OUTPUT_DATA_PATH=data/refined

GITHUB_TOKEN=ghp_your_token_here

USE_AI_REFINEMENT=false
OPENAI_API_KEY=
```

`OPENAI_API_KEY` is optional. The project works without it. If `USE_AI_REFINEMENT=true` and the `openai` package/API key are available, AI is used only to improve the normalized topic, category, and explanation. If AI fails, the rule-based result is kept.

## GitHub Secrets

Add these secrets to the repository where the workflow runs:

```text
SOURCE_GITHUB_REPO
SOURCE_GITHUB_BRANCH
SOURCE_DATA_PATH
OUTPUT_GITHUB_REPO
OUTPUT_GITHUB_BRANCH
OUTPUT_DATA_PATH
REFINED_OUTPUT_GITHUB_TOKEN
USE_AI_REFINEMENT
OPENAI_API_KEY
```

Use `REFINED_OUTPUT_GITHUB_TOKEN` for a token that can read the source repo and write to the output repo. If both repos are public and output is the same repository, GitHub's default token may be enough, but a fine-grained token with contents read/write is clearer.

## Local Commands

```bash
cd trend_refinement_agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py validate
python main.py run
python main.py run --limit 100
python main.py run --region US
python main.py run --no-upload
python main.py export
pytest
```

For a fully local test without GitHub, leave `SOURCE_GITHUB_REPO` and `SOURCE_DATA_PATH` empty, put raw files in `data/raw/`, and run:

```bash
python main.py run --no-upload
```

## GitHub Actions Setup

1. Put this project in its own repository, or make `trend_refinement_agent/` the root of the repository you want to run.
2. Add the secrets listed above.
3. Confirm the output token can write to `OUTPUT_GITHUB_REPO`.
4. Open the Actions tab.
5. Run `Refine Trends` manually with `workflow_dispatch`, or wait for the daily schedule.

The workflow runs daily at `03:00 UTC`.

## Example Input

`data/raw/sample.json`

```json
[
  {
    "id": "raw-1",
    "query": "chatgpt image generator",
    "score": 92,
    "geo": "US"
  },
  {
    "id": "raw-2",
    "topic": "openai sora",
    "value": 75,
    "country": "US"
  }
]
```

## Example Output

`data/output/refined_trends.json`

```json
[
  {
    "id": 1,
    "source_raw_id": "raw-1",
    "raw_topic": "chatgpt image generator",
    "normalized_topic": "AI Image Generation",
    "category": "AI",
    "region": "US",
    "trend_score": 92.0,
    "growth_status": "exploding",
    "explanation": "AI Image Generation is an AI trend in US with exploding interest.",
    "source_file": "sample.json",
    "processed_at": "2026-05-16T00:00:00+00:00"
  }
]
```

## Assumptions

- Raw GitHub files live under one configured path.
- Unknown file types should be skipped.
- Duplicate detection is based on `normalized_topic + region`.
- Categories are broad and rule-based by default.
- Missing score means `trend_score=null` and `growth_status=unknown`.
- Uploads use serial GitHub Contents API writes to avoid file update conflicts.
