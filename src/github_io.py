import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from src.logger import get_logger


SUPPORTED_SUFFIXES = {".json", ".jsonl", ".csv", ".db", ".sqlite"}


def is_supported_data_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES


class GitHubIO:
    def __init__(self, token: str | None = None) -> None:
        self.token = token or ""
        self.logger = get_logger(__name__)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _api_url(self, repo: str, path: str) -> str:
        clean_path = path.strip("/")
        return f"https://api.github.com/repos/{repo}/contents/{clean_path}"

    def download_source_files(
        self,
        repo: str,
        branch: str,
        source_path: str,
        destination_dir: Path,
    ) -> list[Path]:
        if not repo or not source_path:
            self.logger.info("GitHub source is not configured; using existing data/raw files.")
            return [path for path in destination_dir.rglob("*") if is_supported_data_file(path)]

        destination_dir.mkdir(parents=True, exist_ok=True)
        found = self._list_files(repo, branch, source_path)
        downloaded: list[Path] = []

        for item in found:
            name = item.get("name", "")
            suffix = Path(name).suffix.lower()
            if suffix not in SUPPORTED_SUFFIXES:
                self.logger.info("Skipping unsupported source file: %s", item.get("path", name))
                continue

            try:
                response = requests.get(item["download_url"], headers=self._headers(), timeout=30)
                response.raise_for_status()
                local_path = destination_dir / Path(item["path"]).name
                local_path.write_bytes(response.content)
                downloaded.append(local_path)
            except Exception as exc:
                self.logger.error("Failed to download %s: %s", item.get("path", name), exc)

        self.logger.info("Files found: %s", len(downloaded))
        return downloaded

    def _list_files(self, repo: str, branch: str, path: str) -> list[dict[str, Any]]:
        url = self._api_url(repo, path)
        response = requests.get(url, headers=self._headers(), params={"ref": branch}, timeout=30)
        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, dict) and payload.get("type") == "file":
            return [payload]

        files: list[dict[str, Any]] = []
        for item in payload:
            if item.get("type") == "file":
                files.append(item)
            elif item.get("type") == "dir":
                files.extend(self._list_files(repo, branch, item["path"]))
        return files

    def upload_output_files(
        self,
        repo: str,
        branch: str,
        output_path: str,
        files: list[Path],
    ) -> list[dict[str, str]]:
        if not repo or not self.token:
            self.logger.info("GitHub output upload skipped; OUTPUT_GITHUB_REPO or GITHUB_TOKEN missing.")
            return []

        commit_message = "Update refined trends database - " + datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
        uploaded: list[dict[str, str]] = []

        for file_path in files:
            target_path = f"{output_path.strip('/')}/{file_path.name}"
            try:
                self._upload_one(repo, branch, target_path, file_path, commit_message)
                uploaded.append({"file": file_path.name, "status": "uploaded"})
                self.logger.info("Uploaded output file: %s", target_path)
            except Exception as exc:
                uploaded.append({"file": file_path.name, "status": "failed", "error": str(exc)})
                self.logger.error("Upload failed for %s: %s", file_path.name, exc)

        return uploaded

    def _upload_one(self, repo: str, branch: str, target_path: str, file_path: Path, message: str) -> None:
        url = self._api_url(repo, target_path)
        existing_sha = None

        existing = requests.get(url, headers=self._headers(), params={"ref": branch}, timeout=30)
        if existing.status_code == 200:
            existing_sha = existing.json().get("sha")
        elif existing.status_code != 404:
            existing.raise_for_status()

        content = base64.b64encode(file_path.read_bytes()).decode("ascii")
        payload: dict[str, Any] = {
            "message": message,
            "content": content,
            "branch": branch,
        }
        if existing_sha:
            payload["sha"] = existing_sha

        response = requests.put(url, headers=self._headers(), json=payload, timeout=30)
        response.raise_for_status()
