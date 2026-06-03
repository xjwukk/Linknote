"""Generic curl-based downloader.

Replays a pasted curl command (from DevTools "Copy as cURL") and writes the
result to disk. If the response is an HLS playlist (.m3u8), downloads all
.ts segments + AES keys, then muxes them with ffmpeg into a single .mp4.

This is the only downloader needed for "anything not handled by yt-dlp": if
you can capture the network request, you can save the file.
"""

from __future__ import annotations

import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import requests

from app.core.intake.curl_parser import ParsedCurl


def _default_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    scripts_dir = Path(sys.executable).parent
    candidate = scripts_dir / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if candidate.exists():
        return str(candidate)
    return "ffmpeg"


@dataclass
class GenericCurlResult:
    path: Path
    title: str
    content_type: str

    def to_dict(self) -> dict:
        return {
            "filename": self.path.name,
            "title": self.title,
            "size": self.path.stat().st_size if self.path.exists() else 0,
            "path": str(self.path),
            "content_type": self.content_type,
        }


class GenericCurlDownloader:
    def __init__(self, ffmpeg_path: str | None = None):
        self.ffmpeg_path = ffmpeg_path or _default_ffmpeg()

    def download(self, parsed: ParsedCurl, downloads_dir: Path) -> GenericCurlResult:
        downloads_dir.mkdir(parents=True, exist_ok=True)
        session = self._build_session(parsed)
        title_hint = self._title_from_url(parsed.url)

        # Probe: open the response with stream=True, peek at headers + the first
        # chunk to detect an m3u8 manifest before committing to a download mode.
        probe = session.request(
            method=parsed.method,
            url=parsed.url,
            data=parsed.data or None,
            timeout=60,
            stream=True,
        )
        try:
            self._raise_for_bad_response(probe, label="curl 请求")
            content_type = (probe.headers.get("content-type") or "").lower()
            head_iter = probe.iter_content(chunk_size=2048)
            head_bytes = next(head_iter, b"")
        finally:
            probe.close()

        if self._looks_like_m3u8(content_type, head_bytes):
            # Re-fetch without streaming so the HLS materializer can re-issue
            # the same request (the streamed response is already consumed).
            return self._download_hls(
                session=session,
                playlist_url=parsed.url,
                downloads_dir=downloads_dir,
                title_hint=title_hint,
            )

        return self._download_raw(
            session=session,
            method=parsed.method,
            url=parsed.url,
            data=parsed.data,
            downloads_dir=downloads_dir,
            content_type=content_type,
            title_hint=title_hint,
        )

    # ---------- helpers ----------

    def _build_session(self, parsed: ParsedCurl) -> requests.Session:
        session = requests.Session()
        session.headers.update(parsed.headers)
        for name, value in parsed.cookies.items():
            # Apply cookies to all relevant domains so subsequent segment/key
            # requests in the same session are authenticated too.
            for domain in self._domains_for(parsed.url):
                session.cookies.set(name, value, domain=domain, path="/")
        return session

    @staticmethod
    def _domains_for(url: str) -> list[str]:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        if not host:
            return [""]
        domains = {host, f".{host}"}
        # Cover common subdomain roots (e.g. "videos.x.com" → also "x.com").
        parts = host.split(".")
        if len(parts) >= 2:
            domains.add(".".join(parts[-2:]))
        return list(domains)

    @staticmethod
    def _raise_for_bad_response(response: requests.Response, label: str) -> None:
        if not response.ok:
            snippet = response.text[:160].strip().replace("\n", " ")
            raise RuntimeError(f"{label} 失败：HTTP {response.status_code} {snippet}")

    @staticmethod
    def _looks_like_m3u8(content_type: str, head: bytes) -> bool:
        if "vnd.apple.mpegurl" in content_type or "mpegurl" in content_type:
            return True
        try:
            decoded = head.decode("utf-8", errors="ignore").lstrip()
        except Exception:
            return False
        return decoded.startswith("#EXTM3U")

    @staticmethod
    def _title_from_url(url: str) -> str:
        path = urllib.parse.urlparse(url).path
        stem = path.rsplit("/", 1)[-1].rsplit(".", 1)[0].strip()
        return stem or "download"

    @staticmethod
    def _safe_filename(name: str) -> str:
        cleaned = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", name).strip("._ ")
        return cleaned[:120] or "download"

    def _allocate(self, downloads_dir: Path, stem: str, ext: str) -> Path:
        candidate = downloads_dir / f"{stem}.{ext}"
        if not candidate.exists():
            return candidate
        for index in range(1, 1000):
            candidate = downloads_dir / f"{stem}-{index}.{ext}"
            if not candidate.exists():
                return candidate
        raise RuntimeError("无法分配唯一文件名。")

    def _download_raw(
        self,
        session: requests.Session,
        method: str,
        url: str,
        data: str,
        downloads_dir: Path,
        content_type: str,
        title_hint: str,
    ) -> GenericCurlResult:
        ext = self._guess_extension(url, content_type, title_hint)
        target = self._allocate(downloads_dir, self._safe_filename(title_hint), ext)
        # Stream the body straight to disk so large files don't sit in memory.
        with session.request(method=method, url=url, data=data or None, timeout=600, stream=True) as response:
            self._raise_for_bad_response(response, label="curl 请求")
            with target.open("wb") as fp:
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if chunk:
                        fp.write(chunk)
        return GenericCurlResult(path=target, title=target.stem, content_type=content_type)

    @staticmethod
    def _guess_extension(url: str, content_type: str, title_hint: str) -> str:
        # Last resort: take the suffix from the URL path.
        parsed = urllib.parse.urlparse(url)
        suffix = Path(parsed.path).suffix.lstrip(".")
        if suffix:
            return suffix.lower()
        if content_type:
            ext = mimetypes.guess_extension(content_type.split(";")[0].strip())
            if ext:
                return ext.lstrip(".")
        return "bin"

    # ---------- HLS path ----------

    def _download_hls(
        self,
        session: requests.Session,
        playlist_url: str,
        downloads_dir: Path,
        title_hint: str,
    ) -> GenericCurlResult:
        # Materialize segments in a temp dir so the downloads/ folder only
        # contains the final .mp4 (and the original m3u8 for reference).
        with tempfile.TemporaryDirectory(prefix="linknote-hls-") as tmp:
            tmp_dir = Path(tmp)
            playlist_path = tmp_dir / "source.m3u8"
            local_playlist_path = tmp_dir / "local.m3u8"
            playlist_text = self._fetch_text(session, playlist_url, "HLS 播放列表")
            playlist_path.write_text(playlist_text, encoding="utf-8")
            local_playlist = self._materialize_playlist(
                session=session,
                playlist_text=playlist_text,
                playlist_url=playlist_url,
                output_dir=tmp_dir,
            )
            local_playlist_path.write_text(local_playlist, encoding="utf-8")

            output_name = self._safe_filename(title_hint)
            target = self._allocate(downloads_dir, output_name, "mp4")

            command = [
                self.ffmpeg_path,
                "-y",
                "-loglevel",
                "error",
                "-nostdin",
                "-protocol_whitelist",
                "file,crypto",
                "-allowed_extensions",
                "ALL",
                "-i",
                str(local_playlist_path),
                "-c",
                "copy",
                str(target),
            ]
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode != 0 or not target.exists():
                stderr = completed.stderr.strip() or completed.stdout.strip() or "ffmpeg 合成失败"
                raise RuntimeError(f"HLS 视频合成失败：{stderr}")

            return GenericCurlResult(
                path=target,
                title=target.stem,
                content_type="video/mp4",
            )

    @staticmethod
    def _fetch_text(session: requests.Session, url: str, label: str) -> str:
        response = session.get(url, timeout=30)
        if not response.ok:
            raise RuntimeError(f"{label} 失败：HTTP {response.status_code}")
        if "text/html" in (response.headers.get("content-type") or "").lower():
            snippet = response.text[:160].strip().replace("\n", " ")
            raise RuntimeError(f"{label} 返回了 HTML，疑似鉴权失败：{snippet}")
        return response.text

    @staticmethod
    def _fetch_binary(session: requests.Session, url: str, label: str) -> bytes:
        response = session.get(url, timeout=60)
        if not response.ok:
            raise RuntimeError(f"{label} 失败：HTTP {response.status_code}")
        return response.content

    @classmethod
    def _materialize_playlist(
        cls,
        *,
        session: requests.Session,
        playlist_text: str,
        playlist_url: str,
        output_dir: Path,
    ) -> str:
        lines: list[str] = []
        segment_index = 0
        key_index = 0

        for raw_line in playlist_text.splitlines():
            line = raw_line.strip()
            if not line:
                lines.append("")
                continue

            if line.startswith("#EXT-X-KEY"):
                local_key_line, key_index = cls._rewrite_key_line(
                    session=session,
                    line=line,
                    playlist_url=playlist_url,
                    output_dir=output_dir,
                    key_index=key_index,
                )
                lines.append(local_key_line)
                continue

            if line.startswith("#"):
                lines.append(line)
                continue

            segment_index += 1
            segment_url = urllib.parse.urljoin(playlist_url, line)
            segment_name = f"segment_{segment_index:05d}.ts"
            segment_path = output_dir / segment_name
            segment_bytes = cls._fetch_binary(
                session, segment_url, f"视频分片 {segment_index}"
            )
            if len(segment_bytes) < 188:
                raise RuntimeError(
                    f"视频分片 {segment_index} 返回内容异常，长度仅 {len(segment_bytes)} 字节，"
                    "疑似签名或 Cookie 已失效。"
                )
            segment_path.write_bytes(segment_bytes)
            lines.append(segment_name)

        return "\n".join(lines) + "\n"

    @classmethod
    def _rewrite_key_line(
        cls,
        *,
        session: requests.Session,
        line: str,
        playlist_url: str,
        output_dir: Path,
        key_index: int,
    ) -> tuple[str, int]:
        match = re.search(r'URI="([^"]+)"', line)
        if not match:
            return line, key_index

        key_index += 1
        key_url = urllib.parse.urljoin(playlist_url, match.group(1))
        key_bytes = cls._fetch_binary(session, key_url, f"视频密钥 {key_index}")
        if len(key_bytes) != 16:
            raise RuntimeError(
                f"视频密钥 {key_index} 返回异常，长度为 {len(key_bytes)} 字节，疑似鉴权失败。"
            )

        key_name = f"key_{key_index:03d}.bin"
        key_path = output_dir / key_name
        key_path.write_bytes(key_bytes)
        local_uri = key_path.name
        rewritten = line[: match.start(1)] + local_uri + line[match.end(1) :]
        return rewritten, key_index
