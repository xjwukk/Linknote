from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document

from app.models.task import TaskRecord
from app.utils.paths import OUTPUT_ROOT


def build_export_payload(task: TaskRecord, kind: str, export_format: str) -> tuple[bytes, str, str]:
    source_text = _load_source_text(task.task_id, kind)
    if export_format == "md":
        filename = f"{task.title or task.task_id}-{kind}.md"
        return source_text.encode("utf-8"), filename, "text/markdown; charset=utf-8"
    if export_format == "txt":
        filename = f"{task.title or task.task_id}-{kind}.txt"
        return _markdown_to_text(source_text).encode("utf-8"), filename, "text/plain; charset=utf-8"
    if export_format == "docx":
        filename = f"{task.title or task.task_id}-{kind}.docx"
        return _markdown_to_docx_bytes(source_text), filename, (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    raise ValueError(f"Unsupported export format: {export_format}")


def _load_source_text(task_id: str, kind: str) -> str:
    task_root = OUTPUT_ROOT / task_id
    source_map = {
        "note": task_root / "rendered" / "note.md",
        "original": task_root / "rendered" / "original.md",
        "transcript": task_root / "extracted" / "transcript.txt",
    }
    if kind not in source_map:
        raise ValueError(f"Unsupported export kind: {kind}")
    path = source_map[kind]
    if not path.exists():
        raise FileNotFoundError(str(path))
    return path.read_text(encoding="utf-8")


def _markdown_to_text(markdown: str) -> str:
    lines = []
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            lines.append("")
            continue
        if line.startswith("### "):
            lines.append(line[4:])
        elif line.startswith("## "):
            lines.append(line[3:])
        elif line.startswith("# "):
            lines.append(line[2:])
        elif line.startswith("- "):
            lines.append(f"• {line[2:]}")
        else:
            lines.append(line)
    return "\n".join(lines).strip() + "\n"


def _markdown_to_docx_bytes(markdown: str) -> bytes:
    document = Document()
    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            document.add_paragraph("")
            continue
        if line.startswith("# "):
            document.add_heading(line[2:].strip(), level=1)
            continue
        if line.startswith("## "):
            document.add_heading(line[3:].strip(), level=2)
            continue
        if line.startswith("### "):
            document.add_heading(line[4:].strip(), level=3)
            continue
        if line.startswith("- "):
            document.add_paragraph(line[2:].strip(), style="List Bullet")
            continue
        document.add_paragraph(line)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()
