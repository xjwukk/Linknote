import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.core.ai.note_builder import build_note_sections
from app.core.ai.summarizer import build_summary
from app.models.settings import AppSettings
from app.models.task import TaskFiles, TaskRecord, TaskStep
from app.utils.paths import MODELS_ROOT, OUTPUT_ROOT, PROJECT_ROOT, TEMP_ROOT


SETTINGS_PATH = PROJECT_ROOT / "backend" / "settings.json"


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def default_steps() -> list[TaskStep]:
    return [
        TaskStep(name="detected"),
        TaskStep(name="fetched"),
        TaskStep(name="extracted"),
        TaskStep(name="summarized"),
        TaskStep(name="rendered"),
    ]


def create_task(
    source_url: str,
    platform: str,
    content_type: str,
    *,
    input_mode: str = "url",
) -> TaskRecord:
    task = TaskRecord(
        task_id=f"task_{uuid4().hex[:10]}",
        source_url=source_url,
        input_mode=input_mode,
        platform=platform,
        content_type=content_type,
        created_at=now_iso(),
        status="processing",
        steps=default_steps(),
        files=TaskFiles(),
    )
    save_task(task)
    return task


def task_json_path(task_id: str) -> Path:
    return OUTPUT_ROOT / task_id / "task.json"


def save_task(task: TaskRecord) -> None:
    path = task_json_path(task.task_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(task.model_dump_json(indent=2), encoding="utf-8")


def load_task(task_id: str) -> TaskRecord:
    data = json.loads(task_json_path(task_id).read_text(encoding="utf-8"))
    task = TaskRecord.model_validate(data)
    if _hydrate_task_record(task):
        save_task(task)
    return task


def list_tasks() -> list[TaskRecord]:
    items: list[TaskRecord] = []
    if not OUTPUT_ROOT.exists():
        return items
    for path in OUTPUT_ROOT.glob("*/task.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        items.append(TaskRecord.model_validate(data))
    return sorted(items, key=lambda item: item.created_at, reverse=True)


def load_settings() -> AppSettings:
    if not SETTINGS_PATH.exists():
        settings = _default_settings()
        save_settings(settings)
        return settings
    data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    data = _normalize_settings_data(data)
    return AppSettings.model_validate(data)


def save_settings(settings: AppSettings) -> AppSettings:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
    return settings


def _default_settings() -> AppSettings:
    return AppSettings(
        output_directory=str(OUTPUT_ROOT),
        temp_directory=str(TEMP_ROOT),
        models_directory=str(MODELS_ROOT),
        asr_model_local_path=str(MODELS_ROOT / "asr" / "SenseVoiceSmall"),
    )


def _normalize_settings_data(data: dict) -> dict:
    normalized = dict(data)
    defaults = _default_settings()

    if not str(normalized.get("output_directory", "")).strip():
        normalized["output_directory"] = defaults.output_directory
    if not str(normalized.get("temp_directory", "")).strip():
        normalized["temp_directory"] = defaults.temp_directory
    if not str(normalized.get("models_directory", "")).strip():
        normalized["models_directory"] = defaults.models_directory

    asr_path = str(normalized.get("asr_model_local_path", "")).strip()
    output_dir = str(normalized.get("output_directory", ""))
    temp_dir = str(normalized.get("temp_directory", ""))
    models_dir = str(normalized.get("models_directory", ""))

    if output_dir.startswith("/Users/rawley/Desktop/Linknote"):
        normalized["output_directory"] = defaults.output_directory
    if temp_dir.startswith("/Users/rawley/Desktop/Linknote"):
        normalized["temp_directory"] = defaults.temp_directory
    if models_dir.startswith("/Users/rawley/Desktop/Linknote"):
        normalized["models_directory"] = defaults.models_directory
    if asr_path.startswith("/Users/rawley/Desktop/Linknote") or not asr_path:
        normalized["asr_model_local_path"] = str(
            Path(normalized["models_directory"]) / "asr" / (normalized.get("asr_model") or "SenseVoiceSmall")
        )

    return normalized


def delete_task(task_id: str) -> None:
    task_dir = OUTPUT_ROOT / task_id
    if not task_dir.exists():
        raise FileNotFoundError(task_id)
    shutil.rmtree(task_dir)


def _hydrate_task_record(task: TaskRecord) -> bool:
    updated = False
    task_root = OUTPUT_ROOT / task.task_id

    transcript_path = task_root / "extracted" / "transcript.txt"
    note_json_path = task_root / "ai" / "note.json"

    transcript_text = ""
    if transcript_path.exists():
        transcript_text = transcript_path.read_text(encoding="utf-8").strip()

    if transcript_text and not task.transcript_preview:
        task.transcript_preview = transcript_text[:1600].strip()
        updated = True

    if note_json_path.exists():
        note_payload = json.loads(note_json_path.read_text(encoding="utf-8"))
        if not task.note_sections and note_payload.get("sections"):
            task.note_sections = note_payload.get("sections") or []
            updated = True
        if not task.summary and note_payload.get("summary"):
            task.summary = str(note_payload.get("summary", "")).strip()
            updated = True
        if not task.highlights and note_payload.get("highlights"):
            task.highlights = [
                str(item).strip()
                for item in note_payload.get("highlights", [])
                if str(item).strip()
            ]
            updated = True

    fallback_is_weak = (
        any(str(item).startswith("Key topic:") for item in task.highlights)
        or not task.note_sections
    )
    if (
        transcript_text
        and fallback_is_weak
        and any(
            step.name == "summarized" and "local fallback" in step.message.lower()
            for step in task.steps
        )
    ):
        summary, highlights = build_summary(transcript_text)
        sections = build_note_sections(transcript_text)
        task.summary = summary
        task.highlights = highlights
        task.note_sections = sections
        task.transcript_preview = transcript_text[:1600].strip()
        task.note_generation_mode = "local_fallback"
        task.note_generation_message = (
            "未能使用你配置的 LLM，当前结果由本地 fallback 自动整理，质量会明显下降。"
        )
        task.note_generation_warning = True
        updated = True

    if not task.note_generation_message:
        summarized_step = next(
            (step for step in task.steps if step.name == "summarized"), None
        )
        if summarized_step and "configured llm" in summarized_step.message.lower():
            task.note_generation_mode = "configured_llm"
            task.note_generation_message = "已使用你配置的 LLM 生成摘要和笔记。"
            task.note_generation_warning = False
            updated = True
        elif summarized_step and "local fallback" in summarized_step.message.lower():
            task.note_generation_mode = "local_fallback"
            task.note_generation_message = "未能使用你配置的 LLM，当前结果由本地 fallback 自动整理，质量会明显下降。"
            task.note_generation_warning = True
            updated = True

    return updated
