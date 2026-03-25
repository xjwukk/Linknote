from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

from app.models.source import SourceDocument


class GenericVideoProvider:
    def __init__(self, ytdlp_path: str = "yt-dlp"):
        self.ytdlp_path = ytdlp_path

    async def fetch(self, url: str) -> SourceDocument:
        metadata = self._extract_metadata(url)
        upload_date = metadata.get("upload_date", "")
        published_at = ""
        if upload_date:
            try:
                published_at = datetime.strptime(upload_date, "%Y%m%d").date().isoformat()
            except ValueError:
                published_at = upload_date

        platform = (
            metadata.get("extractor_key")
            or metadata.get("extractor")
            or metadata.get("webpage_url_domain")
            or "generic-video"
        )
        description = metadata.get("description") or ""
        return SourceDocument(
            source_url=url,
            platform=str(platform).lower(),
            content_type="video",
            title=metadata.get("title") or "Video",
            author=metadata.get("uploader") or metadata.get("channel") or metadata.get("creator") or "",
            published_at=published_at,
            raw_text=description,
            description=description,
        )

    def download(self, url: str, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_template = str(output_dir / "video.%(ext)s")
        command = [
            self.ytdlp_path,
            "--no-playlist",
            "--no-progress",
            "--newline",
            "--merge-output-format",
            "mp4",
            "-o",
            output_template,
            url,
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip() or completed.stdout.strip() or "yt-dlp download failed"
            raise RuntimeError(stderr)

        candidates = sorted(output_dir.glob("video.*"))
        media_files = [path for path in candidates if path.suffix.lower() not in {".part", ".ytdl"}]
        if not media_files:
            raise RuntimeError("yt-dlp finished without producing a video file")
        return media_files[0]

    def can_handle(self, url: str) -> bool:
        try:
            self._extract_metadata(url)
            return True
        except Exception:
            return False

    def _extract_metadata(self, url: str) -> dict:
        command = [
            self.ytdlp_path,
            "--dump-single-json",
            "--no-playlist",
            "--skip-download",
            url,
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip() or completed.stdout.strip() or "yt-dlp metadata extraction failed"
            raise RuntimeError(stderr)
        return json.loads(completed.stdout)
