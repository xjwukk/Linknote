from __future__ import annotations

import re
import shlex
import urllib.parse
from dataclasses import dataclass


class ZsxqCurlParseError(ValueError):
    pass


@dataclass
class ParsedZsxqCurl:
    url: str
    headers: dict[str, str]
    title: str


_DISALLOWED_HEADERS = {
    "host",
    "content-length",
    "priority",
    "range",
    "accept-language",
    "sec-fetch-dest",
    "sec-fetch-mode",
    "sec-fetch-site",
    "sec-ch-ua",
    "sec-ch-ua-mobile",
    "sec-ch-ua-platform",
}


def parse_zsxq_curl(raw: str) -> ParsedZsxqCurl:
    normalized = _normalize_windows_curl(raw)
    try:
        parts = shlex.split(normalized, posix=True)
    except ValueError as exc:
        raise ZsxqCurlParseError("无法解析 curl 文本，请确认粘贴的是完整命令。") from exc

    if not parts or parts[0].lower() != "curl":
        raise ZsxqCurlParseError("输入内容不是有效的 curl 命令。")

    url = ""
    headers: dict[str, str] = {}
    cookies = ""
    index = 1
    while index < len(parts):
        part = parts[index]
        if part in {"-H", "--header"}:
            index += 1
            if index >= len(parts):
                break
            name, value = _parse_header(parts[index])
            if name.lower() == "cookie":
                cookies = value
            elif name.lower() not in _DISALLOWED_HEADERS:
                headers[name] = value
        elif part in {"-b", "--cookie"}:
            index += 1
            if index >= len(parts):
                break
            cookies = parts[index]
        elif not part.startswith("-") and not url:
            url = part
        index += 1

    if not url or ".m3u8" not in url.lower():
        raise ZsxqCurlParseError("未在 curl 中识别到知识星球 m3u8 地址。")
    if "videos.zsxq.com" not in url.lower():
        raise ZsxqCurlParseError("当前仅支持知识星球 videos.zsxq.com 的 m3u8 curl。")

    if cookies:
        headers["Cookie"] = cookies
    headers.setdefault("Referer", "https://wx.zsxq.com/")
    headers.setdefault(
        "User-Agent",
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        ),
    )
    headers.setdefault("Accept", "*/*")

    return ParsedZsxqCurl(url=url, headers=headers, title=_title_from_url(url))


def _normalize_windows_curl(raw: str) -> str:
    text = raw.strip()
    text = text.replace("\r\n", " ").replace("\n", " ")
    text = re.sub(r"\^\s*", "", text)
    text = text.replace('\\"', '"')
    text = text.replace("^\"", '"')
    text = text.replace("^%", "%")
    text = text.replace("%%", "%")
    return urllib.parse.unquote(text)


def _parse_header(value: str) -> tuple[str, str]:
    if ":" not in value:
        raise ZsxqCurlParseError("curl 请求头格式不正确。")
    name, raw_value = value.split(":", 1)
    return name.strip(), raw_value.strip()


def _title_from_url(url: str) -> str:
    path = urllib.parse.urlparse(url).path
    stem = path.rsplit("/", 1)[-1].split(".", 1)[0].strip()
    if not stem:
        return "ZSXQ Video"
    return f"ZSXQ {stem[:24]}"
