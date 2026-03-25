from __future__ import annotations

import json
import re
from html import unescape
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.models.source import SourceDocument


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)


class XiaohongshuProvider:
    async def fetch(self, url: str) -> SourceDocument:
        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=20.0,
                verify=False,
                headers={
                    "User-Agent": DEFAULT_USER_AGENT,
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

            html = response.text
            final_url = str(response.url)
            return _parse_xhs_document(final_url, html)
        except Exception as exc:
            return SourceDocument(
                source_url=url,
                platform="xhs",
                content_type="post",
                title="Xiaohongshu post",
                raw_text=(
                    "Failed to fetch and parse Xiaohongshu post content.\n\n"
                    f"Reason: {exc}"
                ),
            )


def _parse_xhs_document(url: str, html: str) -> SourceDocument:
    soup = BeautifulSoup(html, "html.parser")
    json_ld_items = _json_ld_items(soup)
    state_payloads = _extract_embedded_state_payloads(soup)

    title = _pick_first(
        _meta_content(soup, "property", "og:title"),
        _meta_content(soup, "name", "twitter:title"),
        _meta_content(soup, "name", "title"),
        _json_ld_value(json_ld_items, ("headline", "name")),
        _extract_title_from_embedded_state(state_payloads),
        soup.title.string.strip() if soup.title and soup.title.string else "",
    )
    if not title:
        title = "Xiaohongshu post"

    description = _pick_first(
        _meta_content(soup, "property", "og:description"),
        _meta_content(soup, "name", "description"),
        _meta_content(soup, "name", "twitter:description"),
        _json_ld_value(json_ld_items, ("description",)),
        _extract_description_from_embedded_state(state_payloads),
    )

    author = _pick_first(
        _meta_content(soup, "name", "author"),
        _meta_content(soup, "property", "article:author"),
        _meta_content(soup, "property", "og:article:author"),
        _json_ld_author(json_ld_items),
        _extract_author_from_embedded_state(state_payloads),
    )

    published_at = _pick_first(
        _meta_content(soup, "property", "article:published_time"),
        _meta_content(soup, "name", "publish-time"),
        _meta_content(soup, "name", "publish_date"),
        _json_ld_value(json_ld_items, ("datePublished", "dateCreated")),
        _extract_published_from_embedded_state(state_payloads),
    )

    body = _pick_first(
        _json_ld_value(json_ld_items, ("articleBody", "text")),
        _extract_note_text_from_embedded_state(state_payloads),
    )

    visible_text = _extract_visible_text(html)
    raw_text = _merge_blocks([description, body, visible_text])
    if not raw_text:
        raw_text = title

    return SourceDocument(
        source_url=url,
        platform="xhs",
        content_type="post",
        title=title,
        author=author,
        published_at=published_at,
        raw_text=raw_text,
        html=html,
        description=description,
    )


def _meta_content(soup: BeautifulSoup, attr_name: str, attr_value: str) -> str:
    tag = soup.find("meta", attrs={attr_name: attr_value})
    if not tag:
        return ""
    return _clean_text(str(tag.get("content", "")))


def _json_ld_items(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        content = tag.string or tag.get_text() or ""
        payload = _safe_json_loads(content)
        if payload is None:
            continue
        for obj in _walk_json_objects(payload, limit=1200):
            if isinstance(obj, dict):
                items.append(obj)
    return items


def _json_ld_value(items: list[dict[str, Any]], keys: tuple[str, ...]) -> str:
    wanted = {key.lower() for key in keys}
    for item in items:
        for key, value in item.items():
            if key.lower() in wanted and isinstance(value, str):
                cleaned = _clean_text(value)
                if cleaned:
                    return cleaned
    return ""


def _json_ld_author(items: list[dict[str, Any]]) -> str:
    for item in items:
        value = item.get("author")
        if isinstance(value, str):
            cleaned = _clean_text(value)
            if cleaned:
                return cleaned
        if isinstance(value, dict):
            name = value.get("name")
            if isinstance(name, str):
                cleaned = _clean_text(name)
                if cleaned:
                    return cleaned
        if isinstance(value, list):
            for author in value:
                if isinstance(author, dict) and isinstance(author.get("name"), str):
                    cleaned = _clean_text(author["name"])
                    if cleaned:
                        return cleaned
    return ""


def _extract_embedded_state_payloads(soup: BeautifulSoup) -> list[Any]:
    payloads: list[Any] = []
    next_data = soup.find("script", attrs={"id": "__NEXT_DATA__"})
    if next_data:
        parsed = _safe_json_loads(next_data.string or next_data.get_text() or "")
        if parsed is not None:
            payloads.append(parsed)

    markers = ("__INITIAL_STATE__", "__INITIAL_SSR_STATE__", "__INITIAL_SSR_DATA__")
    for script in soup.find_all("script"):
        content = script.string or script.get_text() or ""
        if not any(marker in content for marker in markers):
            continue
        for marker in markers:
            if marker not in content:
                continue
            start = content.find(marker)
            equals = content.find("=", start)
            if equals == -1:
                continue
            blob = _extract_balanced_json(content[equals + 1 :])
            if not blob:
                continue
            parsed = _safe_json_loads(blob)
            if parsed is not None:
                payloads.append(parsed)
    return payloads


def _extract_title_from_embedded_state(payloads: list[Any]) -> str:
    return _extract_first_value_from_payloads(
        payloads,
        {"title", "noteTitle", "shareTitle"},
    )


def _extract_description_from_embedded_state(payloads: list[Any]) -> str:
    return _extract_first_value_from_payloads(
        payloads,
        {"desc", "description", "noteDesc"},
    )


def _extract_author_from_embedded_state(payloads: list[Any]) -> str:
    return _extract_first_value_from_payloads(
        payloads,
        {"nickname", "userName", "authorName"},
    )


def _extract_published_from_embedded_state(payloads: list[Any]) -> str:
    return _extract_first_value_from_payloads(
        payloads,
        {"publishTime", "publishDate", "createdAt", "time"},
    )


def _extract_note_text_from_embedded_state(payloads: list[Any]) -> str:
    return _extract_first_value_from_payloads(
        payloads,
        {"content", "articleBody", "text", "noteContent", "desc"},
    )


def _extract_first_value_from_payloads(payloads: list[Any], keys: set[str]) -> str:
    lowered = {key.lower() for key in keys}
    for payload in payloads:
        for obj in _walk_json_objects(payload, limit=2500):
            if not isinstance(obj, dict):
                continue
            for key, value in obj.items():
                if key.lower() not in lowered:
                    continue
                if isinstance(value, (str, int, float)):
                    cleaned = _clean_text(value)
                    if cleaned:
                        return cleaned
    return ""


def _extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    lines: list[str] = []
    for raw_line in text.splitlines():
        line = _clean_text(raw_line)
        if len(line) < 3:
            continue
        lines.append(line)
        if len(lines) >= 120:
            break
    return "\n".join(lines)


def _merge_blocks(blocks: list[str], max_chars: int = 12000) -> str:
    result: list[str] = []
    seen: set[str] = set()
    current_size = 0

    for block in blocks:
        cleaned = _clean_text(block)
        if not cleaned:
            continue
        dedupe_key = re.sub(r"\s+", " ", cleaned).lower()
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        result.append(cleaned)
        current_size += len(cleaned)
        if current_size >= max_chars:
            break

    merged = "\n\n".join(result).strip()
    return merged[:max_chars].strip()


def _pick_first(*values: str) -> str:
    for value in values:
        cleaned = _clean_text(value)
        if cleaned:
            return cleaned
    return ""


def _clean_text(value: Any) -> str:
    if not value:
        return ""
    text = unescape(str(value)).replace("\u3000", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\n")]
    compact = "\n".join(line for line in lines if line)
    return compact.strip()


def _safe_json_loads(value: str) -> Any | None:
    raw = value.strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def _extract_balanced_json(value: str) -> str:
    text = value.strip()
    if not text:
        return ""
    start = -1
    for i, char in enumerate(text):
        if char in "{[":
            start = i
            break
    if start == -1:
        return ""

    opening = text[start]
    closing = "}" if opening == "{" else "]"
    depth = 0
    in_string = False
    escape = False

    for i in range(start, len(text)):
        char = text[i]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
            continue
        if char == opening:
            depth += 1
            continue
        if char == closing:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return ""


def _walk_json_objects(root: Any, *, limit: int) -> list[Any]:
    items: list[Any] = []
    stack: list[Any] = [root]
    while stack and len(items) < limit:
        current = stack.pop()
        items.append(current)
        if isinstance(current, dict):
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)
    return items
