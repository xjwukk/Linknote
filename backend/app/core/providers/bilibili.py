"""Download a video via yt-dlp.

Only one responsibility: take a URL (typically Bilibili, but works for any
yt-dlp-supported site), let yt-dlp resolve metadata + media, and copy the
final file into the downloads directory.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _default_ytdlp() -> str:
    """Find yt-dlp in PATH, or fall back to the active venv's Scripts dir.

    On Windows the venv's `Scripts/yt-dlp.exe` is not on PATH by default, so we
    explicitly check next to the running interpreter before giving up.
    """

    found = shutil.which("yt-dlp")
    if found:
        return found
    scripts_dir = Path(sys.executable).parent
    candidate = scripts_dir / ("yt-dlp.exe" if os.name == "nt" else "yt-dlp")
    if candidate.exists():
        return str(candidate)
    return "yt-dlp"


class BilibiliDownloader:
    def __init__(self, ytdlp_path: str | None = None):
        self.ytdlp_path = ytdlp_path or _default_ytdlp()

    def download(self, url: str, downloads_dir: Path) -> DownloadResult:
        """Run yt-dlp and place the result inside `downloads_dir`.

        Returns the absolute file path and the resolved title. Filename uses
        the sanitized title; collisions get a `-1`, `-2` suffix.
        """

        downloads_dir.mkdir(parents=True, exist_ok=True)
        metadata = self._extract_metadata(url)
        title = metadata.get("title") or self._fallback_title(url)
        ext = self._pick_extension(metadata)
        target = self._allocate_filename(downloads_dir, title, ext)

        # Common headers that keep yt-dlp's bare-URL path working on sites
        # that 412-reject generic clients (Bilibili is the usual offender).
        # A logged-in cookie is still required for premium / region-locked
        # content — that's what the curl path is for.
        headers = [
            "--add-header",
            "User-Agent:Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 "
            "Safari/537.36",
            "--add-header",
            "Referer:https://www.bilibili.com/",
            "--add-header",
            "Accept-Language:zh-CN,zh;q=0.9,en;q=0.8",
        ]

        command = [
            self.ytdlp_path,
            "--no-playlist",
            "--no-progress",
            "--newline",
            "--merge-output-format",
            ext,
            *headers,
            "-o",
            str(target),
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

        if not target.exists():
            # yt-dlp sometimes adjusts the extension (e.g. mkv fallback); find it.
            siblings = [
                p
                for p in downloads_dir.glob(f"{target.stem}.*")
                if p.suffix.lower() not in {".part", ".ytdl"}
            ]
            if not siblings:
                raise RuntimeError("yt-dlp finished without producing a video file")
            return DownloadResult(path=siblings[0], title=title)

        return DownloadResult(path=target, title=title)

    def _extract_metadata(self, url: str) -> dict:
        command = [
            self.ytdlp_path,
            "--dump-single-json",
            "--no-playlist",
            "--skip-download",
            "--add-header",
            "User-Agent:Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 "
            "Safari/537.36",
            "--add-header",
            "Referer:https://www.bilibili.com/",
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
        try:
            return json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError("yt-dlp 返回的元数据不是合法 JSON。") from exc

    @staticmethod
    def _pick_extension(metadata: dict) -> str:
        ext = (metadata.get("ext") or "mp4").lower()
        return "mp4" if ext not in {"mp4", "mkv", "webm", "mov", "m4a", "mp3"} else ext

    @staticmethod
    def _fallback_title(url: str) -> str:
        # Last-resort: derive a slug from the URL path so the file still has
        # a meaningful name even when metadata is missing.
        match = re.search(r"/([^/?#]+)", url)
        return match.group(1) if match else "video"

    @staticmethod
    def _allocate_filename(directory: Path, title: str, ext: str) -> Path:
        safe = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", title).strip("._ ")
        if not safe:
            safe = "video"
        safe = safe[:120]  # keep paths sane on Windows

        candidate = directory / f"{safe}.{ext}"
        if not candidate.exists():
            return candidate
        for index in range(1, 1000):
            candidate = directory / f"{safe}-{index}.{ext}"
            if not candidate.exists():
                return candidate
        raise RuntimeError("无法为视频分配唯一文件名。")


class DownloadResult:
    __slots__ = ("path", "title")

    def __init__(self, path: Path, title: str):
        self.path = path
        self.title = title

    def to_dict(self) -> dict:
        return {
            "filename": self.path.name,
            "title": self.title,
            "size": self.path.stat().st_size if self.path.exists() else 0,
            "path": str(self.path),
        }
