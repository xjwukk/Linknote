"""Parse a pasted curl command into a requests.Request-like object.

Generalized from the original ZSXQ-specific parser. Accepts any curl command
that targets an HTTP(S) URL. Cookies and headers are preserved as-is so the
downstream session can replay the exact request the user captured in DevTools.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field


class CurlParseError(ValueError):
    """Raised when the pasted curl command cannot be parsed."""


@dataclass
class ParsedCurl:
    method: str = "GET"
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    data: str = ""
    # Optional hint for downstream consumers (e.g. "m3u8" if the URL is a manifest).
    kind_hint: str = ""


# Headers that requests will compute itself, or that conflict with low-level
# connection state. Strip them so the requests session can manage them.
_DISALLOWED_HEADERS = {
    "host",
    "content-length",
    "transfer-encoding",
    "connection",
    "priority",
    "range",
    "accept-encoding",
    "accept-language",
    "sec-fetch-dest",
    "sec-fetch-mode",
    "sec-fetch-site",
    "sec-fetch-user",
    "sec-ch-ua",
    "sec-ch-ua-mobile",
    "sec-ch-ua-platform",
}


def parse_curl(raw: str) -> ParsedCurl:
    """Parse a curl command captured from a browser DevTools "Copy as cURL"."""

    normalized = _normalize_windows_curl(raw)
    try:
        parts = shlex.split(normalized, posix=True)
    except ValueError as exc:
        raise CurlParseError("无法解析 curl 文本，请确认粘贴的是完整命令。") from exc

    if not parts:
        raise CurlParseError("curl 文本为空。")
    if parts[0].lower() != "curl":
        raise CurlParseError("输入内容不是有效的 curl 命令。")

    method = "GET"
    url = ""
    headers: dict[str, str] = {}
    cookies: dict[str, str] = {}
    data = ""

    index = 1
    while index < len(parts):
        part = parts[index]

        if part in {"-X", "--request"}:
            index += 1
            if index >= len(parts):
                break
            method = parts[index].upper()
        elif part in {"-H", "--header"}:
            index += 1
            if index >= len(parts):
                break
            name, value = _parse_header(parts[index])
            if name.lower() == "cookie":
                for raw_cookie in value.split(";"):
                    cookie = raw_cookie.strip()
                    if not cookie or "=" not in cookie:
                        continue
                    c_name, c_value = cookie.split("=", 1)
                    cookies[c_name.strip()] = c_value.strip()
            elif name.lower() not in _DISALLOWED_HEADERS:
                headers[name] = value
        elif part in {"-b", "--cookie"}:
            index += 1
            if index >= len(parts):
                break
            for raw_cookie in parts[index].split(";"):
                cookie = raw_cookie.strip()
                if not cookie or "=" not in cookie:
                    continue
                c_name, c_value = cookie.split("=", 1)
                cookies[c_name.strip()] = c_value.strip()
        elif part in {"-d", "--data", "--data-raw", "--data-binary"}:
            index += 1
            if index >= len(parts):
                break
            data = parts[index]
            if method == "GET":
                method = "POST"
        elif part in {"--data-urlencode"}:
            index += 1
            if index >= len(parts):
                break
            data = parts[index]
            if method == "GET":
                method = "POST"
        elif part in {"-A", "--user-agent"}:
            index += 1
            if index >= len(parts):
                break
            headers["User-Agent"] = parts[index]
        elif part in {"-e", "--referer"}:
            index += 1
            if index >= len(parts):
                break
            headers["Referer"] = parts[index]
        elif part in {"-u", "--user"}:
            index += 1
            if index >= len(parts):
                break
            # requests takes basic auth as a tuple, but we serialize via header.
            import base64

            token = base64.b64encode(parts[index].encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {token}"
        elif part in {"-k", "--insecure", "-L", "--location", "-s", "--silent"}:
            # Behavioural flags handled by the session/demux step; no input.
            pass
        elif part.startswith("-"):
            # Unknown single-letter flag: try to consume a value if it looks
            # like the next token doesn't start with "-" (best-effort).
            if index + 1 < len(parts) and not parts[index + 1].startswith("-"):
                # Heuristic: only consume the next arg for known value flags.
                value_flags = {"--connect-timeout", "--max-time", "--retry", "--output", "-o"}
                if part in value_flags:
                    index += 1
        elif not url:
            url = part

        index += 1

    if not url:
        raise CurlParseError("未在 curl 中识别到 URL。")
    if not url.lower().startswith(("http://", "https://")):
        raise CurlParseError("curl 必须指向 http(s) URL。")

    # Reconstruct a Cookie header so the requests session gets a single source
    # of truth for credentials. (Some sites reject cookie-jar style setting.)
    if cookies:
        cookie_header = "; ".join(f"{n}={v}" for n, v in cookies.items())
        headers["Cookie"] = cookie_header

    headers.setdefault(
        "User-Agent",
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        ),
    )
    headers.setdefault("Accept", "*/*")

    kind_hint = "m3u8" if ".m3u8" in url.lower() else ""

    return ParsedCurl(
        method=method,
        url=url,
        headers=headers,
        cookies=cookies,
        data=data,
        kind_hint=kind_hint,
    )


def _normalize_windows_curl(raw: str) -> str:
    """Best-effort cleanup of a curl command copied from Windows cmd / PowerShell.

    We deliberately do NOT URL-decode the result. The raw %XX sequences in
    cookies, headers, and even URLs must travel verbatim — the receiving
    server expects them in their original encoded form, and Python's http
    client only accepts latin-1 in headers, which would reject any decoded
    non-ASCII characters (e.g. Chinese in a sensorsdata cookie).
    """

    text = raw.strip()
    text = text.replace("\r\n", " ").replace("\n", " ")
    # Strip caret line-continuations used by Windows cmd.
    text = re.sub(r"\^\s*", "", text)
    # Some shells escape quotes; undo the most common variants.
    text = text.replace('\\"', '"')
    text = text.replace('^"', '"')
    text = text.replace("^%", "%")
    text = text.replace("%%", "%")
    return text


def _parse_header(value: str) -> tuple[str, str]:
    if ":" not in value:
        raise CurlParseError("curl 请求头格式不正确。")
    name, raw_value = value.split(":", 1)
    return name.strip(), raw_value.strip()
