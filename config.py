import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
OUTPUT_DIR = DATA_DIR / "output"


@dataclass(frozen=True)
class Settings:
    source_github_repo: str
    source_github_branch: str
    source_data_path: str
    output_github_repo: str
    output_github_branch: str
    output_data_path: str
    github_token: str
    openai_api_key: str
    use_ai_refinement: bool


def load_settings() -> Settings:
    if load_dotenv:
        load_dotenv(BASE_DIR / ".env")

    return Settings(
        source_github_repo=os.getenv("SOURCE_GITHUB_REPO", "").strip(),
        source_github_branch=os.getenv("SOURCE_GITHUB_BRANCH", "main").strip(),
        source_data_path=os.getenv("SOURCE_DATA_PATH", "").strip("/"),
        output_github_repo=os.getenv("OUTPUT_GITHUB_REPO", "").strip(),
        output_github_branch=os.getenv("OUTPUT_GITHUB_BRANCH", "main").strip(),
        output_data_path=os.getenv("OUTPUT_DATA_PATH", "data/refined").strip("/"),
        github_token=os.getenv("GITHUB_TOKEN", "").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        use_ai_refinement=os.getenv("USE_AI_REFINEMENT", "false").lower() == "true",
    )


def ensure_data_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
