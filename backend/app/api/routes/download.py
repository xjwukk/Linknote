"""HTTP endpoints for the two download paths.

POST /api/download/url   — Bilibili / yt-dlp supported URLs
POST /api/download/curl  — arbitrary curl-pasted authenticated downloads
GET  /api/health         — liveness probe
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, HttpUrl

from app.core.intake.curl_parser import CurlParseError, parse_curl
from app.core.providers.bilibili import BilibiliDownloader
from app.core.providers.generic_curl import GenericCurlDownloader
from app.utils.paths import DOWNLOADS_DIR


router = APIRouter()


class DownloadResult(BaseModel):
    filename: str
    title: str
    size: int
    path: str
    source: str = Field(description="\"url\" or \"curl\"")


class CurlRequest(BaseModel):
    curl: str = Field(min_length=1)


@router.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/api/download/url", response_model=DownloadResult)
async def download_by_url(url: HttpUrl) -> DownloadResult:
    """Resolve and download a single video via yt-dlp."""

    downloader = BilibiliDownloader()
    try:
        result = downloader.download(str(url), DOWNLOADS_DIR)
    except RuntimeError as exc:
        raise _to_http_error(exc, default_status=502) from exc
    except FileNotFoundError as exc:
        # yt-dlp / ffmpeg not on PATH.
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    payload = result.to_dict()
    payload["source"] = "url"
    return DownloadResult(**payload)


@router.post("/api/download/curl", response_model=DownloadResult)
async def download_by_curl(payload: CurlRequest) -> DownloadResult:
    """Replay a pasted curl command and save the resulting file."""

    try:
        parsed = parse_curl(payload.curl)
    except CurlParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    downloader = GenericCurlDownloader()
    try:
        result = downloader.download(parsed, DOWNLOADS_DIR)
    except RuntimeError as exc:
        raise _to_http_error(exc, default_status=502) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    out = result.to_dict()
    out["source"] = "curl"
    return DownloadResult(**out)


def _to_http_error(exc: RuntimeError, *, default_status: int) -> HTTPException:
    message = str(exc).strip() or "下载失败"
    # 4xx-ish errors coming from the upstream site map to 502 (bad gateway);
    # we surface 404 verbatim so callers can tell "missing" from "site down".
    if message.startswith("HTTP 404"):
        return HTTPException(status_code=404, detail=message)
    if message.startswith("HTTP 4"):
        return HTTPException(status_code=502, detail=message)
    return HTTPException(status_code=default_status, detail=message)
