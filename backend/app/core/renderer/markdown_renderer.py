import json
from pathlib import Path

from app.core.renderer.templates import render_note_template, render_original_template


def write_summary_json(path: Path, title: str, summary: str, highlights: list[str]) -> None:
    payload = {
        "title": title,
        "summary": summary,
        "highlights": highlights,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_note_json(path: Path, summary: str, highlights: list[str], sections: list[dict[str, str]]) -> None:
    payload = {
        "summary": summary,
        "highlights": highlights,
        "sections": sections,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_markdown_outputs(
    original_path: Path,
    note_path: Path,
    *,
    title: str,
    source_url: str,
    platform: str,
    content_type: str,
    author: str,
    published_at: str,
    summary: str,
    content: str,
    highlights: list[str],
    sections: list[dict[str, str]],
) -> None:
    original = render_original_template(
        title=title,
        source_url=source_url,
        platform=platform,
        content_type=content_type,
        author=author,
        published_at=published_at,
        summary=summary,
        content=content,
    )
    note = render_note_template(
        title=title,
        source_url=source_url,
        platform=platform,
        author=author,
        published_at=published_at,
        summary=summary,
        highlights=highlights,
        sections=sections,
    )
    original_path.write_text(original, encoding="utf-8")
    note_path.write_text(note, encoding="utf-8")

