from __future__ import annotations

import re
import subprocess
import urllib.parse
from pathlib import Path

import requests

from app.core.intake.zsxq_curl import ParsedZsxqCurl


class ZsxqVideoProvider:
    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self.ffmpeg_path = ffmpeg_path

    def download(self, payload: ParsedZsxqCurl, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "video.mp4"
        session = _build_session(payload)

        playlist_text = _fetch_text(session, payload.url, "知识星球 m3u8")
        playlist_path = output_dir / "source.m3u8"
        local_playlist_path = output_dir / "local.m3u8"

        playlist_path.write_text(playlist_text, encoding="utf-8")
        local_playlist = _materialize_playlist(
            session=session,
            playlist_text=playlist_text,
            playlist_url=payload.url,
            output_dir=output_dir,
        )
        local_playlist_path.write_text(local_playlist, encoding="utf-8")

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
            str(output_path),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0 or not output_path.exists():
            stderr = completed.stderr.strip() or completed.stdout.strip() or "ffmpeg video download failed"
            raise RuntimeError(f"知识星球视频下载失败：{stderr}")
        return output_path


def _build_session(payload: ParsedZsxqCurl) -> requests.Session:
    session = requests.Session()
    safe_headers = {
        name: value
        for name, value in payload.headers.items()
        if name.lower() != "cookie"
    }
    session.headers.update(safe_headers)
    cookie_header = payload.headers.get("Cookie", "")
    for raw_cookie in cookie_header.split(";"):
        cookie = raw_cookie.strip()
        if not cookie or "=" not in cookie:
            continue
        name, value = cookie.split("=", 1)
        if name.strip() not in {"zsxq_access_token", "abtest_env"}:
            continue
        for domain in (".zsxq.com", "videos.zsxq.com", "auth.zsxq.com", "wx.zsxq.com"):
            session.cookies.set(name.strip(), value.strip(), domain=domain, path="/")
    return session


def _fetch_text(session: requests.Session, url: str, label: str) -> str:
    response = session.get(url, timeout=30)
    _raise_for_bad_response(response, label)
    return response.text


def _fetch_binary(session: requests.Session, url: str, label: str) -> bytes:
    response = session.get(url, timeout=60)
    _raise_for_bad_response(response, label)
    return response.content


def _raise_for_bad_response(response: requests.Response, label: str) -> None:
    if not response.ok:
        raise RuntimeError(f"{label} 请求失败：HTTP {response.status_code}")
    content_type = (response.headers.get("content-type") or "").lower()
    if "text/html" in content_type:
        snippet = response.text[:160].strip().replace("\n", " ")
        raise RuntimeError(f"{label} 返回了 HTML，疑似鉴权失败：{snippet}")


def _materialize_playlist(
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
            local_key_line, key_index = _rewrite_key_line(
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
        segment_bytes = _fetch_binary(session, segment_url, f"视频分片 {segment_index}")
        if len(segment_bytes) < 188:
            raise RuntimeError(
                f"视频分片 {segment_index} 返回内容异常，长度仅 {len(segment_bytes)} 字节，疑似签名或 Cookie 已失效。"
            )
        segment_path.write_bytes(segment_bytes)
        lines.append(segment_name)

    return "\n".join(lines) + "\n"


def _rewrite_key_line(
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
    key_bytes = _fetch_binary(session, key_url, f"视频密钥 {key_index}")
    if len(key_bytes) != 16:
        raise RuntimeError(
            f"视频密钥 {key_index} 返回异常，长度为 {len(key_bytes)} 字节，疑似鉴权失败。"
        )

    key_name = f"key_{key_index:03d}.bin"
    key_path = output_dir / key_name
    key_path.write_bytes(key_bytes)
    local_uri = key_path.as_posix().split("/")[-1]
    rewritten = line[: match.start(1)] + local_uri + line[match.end(1) :]
    return rewritten, key_index
