from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

from fastapi import UploadFile

from app.core.ai.llm_client import LLMClientError, generate_structured_note
from app.core.ai.note_builder import build_note_sections, normalize_sections
from app.core.ai.summarizer import build_summary, normalize_highlights
from app.core.detector.service import detect_source
from app.core.extractors.asr_transcriber import transcribe_with_asr, write_segments_json
from app.core.extractors.article_parser import extract_article_text
from app.core.extractors.audio_extractor import extract_audio_from_video
from app.core.extractors.post_parser import extract_post_text
from app.core.extractors.video_transcriber import placeholder_transcript
from app.core.intake.zsxq_curl import parse_zsxq_curl
from app.core.providers.generic_video import GenericVideoProvider
from app.core.providers.web_article import WebArticleProvider
from app.core.providers.xiaohongshu import XiaohongshuProvider
from app.core.providers.zsxq_video import ZsxqVideoProvider
from app.core.renderer.markdown_renderer import (
    write_markdown_outputs,
    write_note_json,
    write_summary_json,
)
from app.core.storage.file_manager import ensure_task_dirs
from app.core.storage.task_store import create_task, load_settings, load_task, save_task
from app.models.task import TaskRecord


def _timestamp() -> str:
    return datetime.now(UTC).isoformat()


def _update_step(task: TaskRecord, name: str, status: str, message: str = "") -> None:
    for step in task.steps:
        if step.name == name:
            if status == "processing" and not step.started_at:
                step.started_at = _timestamp()
            if status in {"done", "failed"}:
                if not step.started_at:
                    step.started_at = _timestamp()
                step.finished_at = _timestamp()
            step.status = status
            step.message = message
            return


async def _generate_note_payload(
    settings,
    *,
    title: str,
    content_type: str,
    text: str,
) -> tuple[str, list[str], list[dict[str, str]], str, str, bool]:
    try:
        structured = await generate_structured_note(
            settings,
            title=title,
            content_type=content_type,
            text=text,
        )
        summary = str(structured.get("summary", "")).strip()
        highlights = normalize_highlights(structured.get("highlights"))
        sections = normalize_sections(structured.get("sections"))
        if not summary:
            raise LLMClientError("LLM summary is empty.")
        if not highlights:
            highlights = normalize_highlights(build_summary(text)[1])
        if not sections:
            sections = normalize_sections(build_note_sections(text))
        return (
            summary,
            highlights,
            sections,
            "Generated note content with configured LLM",
            "已使用你配置的 LLM 生成摘要和笔记。",
            False,
        )
    except Exception:
        summary, highlights = build_summary(text)
        sections = build_note_sections(text)
        return (
            summary,
            highlights,
            sections,
            "Configured LLM unavailable, used local fallback",
            "未能使用你配置的 LLM，当前结果由本地 fallback 自动整理，质量会明显下降。",
            True,
        )


async def run_task(url: str) -> TaskRecord:
    settings = load_settings()
    generic_video_provider = GenericVideoProvider(settings.ytdlp_path)
    source = None
    provider = None

    try:
        source = await generic_video_provider.fetch(url)
        provider = generic_video_provider
        platform = source.platform or "generic-video"
        content_type = "video"
    except Exception:
        platform, content_type = detect_source(url)
        provider = {
            "web": WebArticleProvider(),
            "xhs": XiaohongshuProvider(),
            "bilibili": generic_video_provider,
            "generic-video": generic_video_provider,
        }[platform]
        source = await provider.fetch(url)
        platform = source.platform or platform
        content_type = source.content_type or content_type

    task = create_task(url, platform, content_type, input_mode="url")
    ensure_task_dirs(task.task_id)

    try:
        _update_step(task, "detected", "done", f"Detected {platform}:{content_type}")
        save_task(task)

        task.title = source.title
        task.author = source.author
        task.published_at = source.published_at

        directories = ensure_task_dirs(task.task_id)
        if content_type == "video":
            _update_step(task, "fetched", "processing", "Downloading original video")
            save_task(task)
            video_path = provider.download(url, directories["raw"])
            task.files.video = _video_file_url(task.task_id, video_path)
            _update_step(task, "fetched", "done", "Downloaded original video")
            save_task(task)
            await _process_video_file(
                task,
                video_path=video_path,
                source_name=video_path.name,
                settings=settings,
                directories=directories,
            )
            return task
        if source.html:
            html_path = directories["raw"] / "article.html"
            html_path.write_text(source.html, encoding="utf-8")
            task.files.article_html = f"/api/tasks/{task.task_id}/files/article.html"
        _update_step(task, "fetched", "done", "Fetched source content")
        save_task(task)

        if content_type == "article":
            text_content = extract_article_text(source.raw_text)
            text_name = "content.txt"
        elif content_type == "post":
            text_content = extract_post_text(source.raw_text)
            text_name = "content.txt"
        else:
            text_content = placeholder_transcript()
            text_name = "transcript.txt"
        text_path = directories["extracted"] / text_name
        text_path.write_text(text_content, encoding="utf-8")
        task.files.text_file = f"/api/tasks/{task.task_id}/files/{text_name}"
        _update_step(task, "extracted", "done", "Extracted text content")
        save_task(task)

        (
            summary,
            highlights,
            sections,
            summarize_message,
            note_generation_message,
            note_generation_warning,
        ) = await _generate_note_payload(
            settings,
            title=task.title,
            content_type=task.content_type,
            text=text_content,
        )
        summary_path = directories["ai"] / "summary.json"
        note_path = directories["ai"] / "note.json"
        write_summary_json(summary_path, task.title, summary, highlights)
        write_note_json(note_path, summary, highlights, sections)
        task.summary = summary
        task.highlights = highlights
        task.note_sections = sections
        task.transcript_preview = text_content[:1600].strip()
        task.note_generation_mode = (
            "configured_llm" if not note_generation_warning else "local_fallback"
        )
        task.note_generation_message = note_generation_message
        task.note_generation_warning = note_generation_warning
        task.files.summary_json = f"/api/tasks/{task.task_id}/files/summary.json"
        _update_step(task, "summarized", "done", summarize_message)
        save_task(task)

        original_path = directories["rendered"] / "original.md"
        note_md_path = directories["rendered"] / "note.md"
        write_markdown_outputs(
            original_path,
            note_md_path,
            title=task.title,
            source_url=task.source_url,
            platform=task.platform,
            content_type=task.content_type,
            author=task.author,
            published_at=task.published_at,
            summary=summary,
            content=text_content,
            highlights=highlights,
            sections=sections,
        )
        task.files.original_markdown = f"/api/tasks/{task.task_id}/files/original.md"
        task.files.note_markdown = f"/api/tasks/{task.task_id}/files/note.md"
        _update_step(task, "rendered", "done", "Rendered markdown outputs")
        task.status = "done"
        save_task(task)
        return task
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)
        for step in task.steps:
            if step.status == "pending":
                step.status = "failed"
                step.message = str(exc)
                step.finished_at = _timestamp()
                break
        save_task(task)
        return task


def get_task(task_id: str) -> TaskRecord:
    return load_task(task_id)


def _safe_video_name(filename: str | None) -> str:
    if not filename:
        return "video.mp4"
    suffix = Path(filename).suffix.lower()
    if suffix in {".mp4", ".mov", ".m4v", ".webm", ".mkv"}:
        return f"video{suffix}"
    return "video.mp4"


def _build_asr_fallback_payload(
    filename: str, error: str
) -> tuple[str, str, list[str], list[dict[str, str]]]:
    transcript = (
        f"文件名：{filename}\n\n"
        "系统尝试执行真实语音转写，但当前环境未完成 ASR 依赖配置或转写执行失败。\n\n"
        f"失败原因：{error}"
    )
    summary = (
        "视频已成功上传并导出原视频文件，但真实 ASR 转写未完成。"
        "当前内容是失败说明，不代表视频中的实际文本。"
    )
    highlights = [
        "已导出原视频文件",
        "已尝试执行真实 ASR",
        "当前 transcript 为失败说明",
        "需要检查 ffmpeg、SenseVoiceSmall、本地模型路径或依赖环境",
    ]
    sections = [
        {"title": "当前状态", "content": "视频文件已保存，但真实转写未成功生成。"},
        {"title": "失败原因", "content": error},
        {
            "title": "排查建议",
            "content": "确认 ffmpeg 可执行、funasr 已安装、SenseVoiceSmall 已下载到本地，并检查 device、模型路径与运行环境是否匹配。",
        },
    ]
    return transcript, summary, highlights, sections


def _video_file_url(task_id: str, path: Path) -> str:
    return f"/api/tasks/{task_id}/files/{path.name}"


async def _process_video_file(
    task: TaskRecord,
    *,
    video_path: Path,
    source_name: str,
    settings,
    directories: dict[str, Path],
) -> None:
    _update_step(task, "extracted", "processing", "Extracting audio and running ASR")
    save_task(task)

    asr_succeeded = False
    try:
        audio_path = directories["raw"] / "audio.wav"
        extract_audio_from_video(settings.ffmpeg_path, video_path, audio_path)
        asr_payload = transcribe_with_asr(settings, audio_path)
        transcript = asr_payload["text"]
        segments_path = directories["extracted"] / "segments.json"
        write_segments_json(segments_path, asr_payload)
        task.files.segments_json = f"/api/tasks/{task.task_id}/files/segments.json"
        task.asr_status = "succeeded"
        task.asr_message = "Local ASR completed successfully"
        extract_message = "Generated transcript from video with local ASR"
        asr_succeeded = True
    except Exception as exc:
        transcript, summary, highlights, sections = _build_asr_fallback_payload(
            source_name, str(exc)
        )
        task.asr_status = "failed"
        task.asr_message = str(exc)
        extract_message = "ASR failed, generated diagnostic placeholder transcript"

    transcript_path = directories["extracted"] / "transcript.txt"
    transcript_path.write_text(transcript, encoding="utf-8")
    task.files.text_file = f"/api/tasks/{task.task_id}/files/transcript.txt"
    _update_step(task, "extracted", "done", extract_message)
    save_task(task)

    if asr_succeeded:
        (
            summary,
            highlights,
            sections,
            summarize_message,
            note_generation_message,
            note_generation_warning,
        ) = await _generate_note_payload(
            settings,
            title=task.title,
            content_type=task.content_type,
            text=transcript,
        )
    else:
        summarize_message = "Generated diagnostic summary and note structure"
        note_generation_message = "未能使用 LLM，当前结果由本地诊断 fallback 自动生成。"
        note_generation_warning = True

    summary_path = directories["ai"] / "summary.json"
    note_path = directories["ai"] / "note.json"
    write_summary_json(summary_path, task.title, summary, highlights)
    write_note_json(note_path, summary, highlights, sections)
    task.summary = summary
    task.highlights = highlights
    task.note_sections = sections
    task.transcript_preview = transcript[:1600].strip()
    task.note_generation_mode = (
        "configured_llm" if not note_generation_warning else "local_fallback"
    )
    task.note_generation_message = note_generation_message
    task.note_generation_warning = note_generation_warning
    task.files.summary_json = f"/api/tasks/{task.task_id}/files/summary.json"
    _update_step(task, "summarized", "done", summarize_message)
    save_task(task)

    original_path = directories["rendered"] / "original.md"
    note_md_path = directories["rendered"] / "note.md"
    write_markdown_outputs(
        original_path,
        note_md_path,
        title=task.title,
        source_url=task.source_url,
        platform=task.platform,
        content_type=task.content_type,
        author=task.author,
        published_at=task.published_at,
        summary=summary,
        content=transcript,
        highlights=highlights,
        sections=sections,
    )
    task.files.original_markdown = f"/api/tasks/{task.task_id}/files/original.md"
    task.files.note_markdown = f"/api/tasks/{task.task_id}/files/note.md"
    _update_step(task, "rendered", "done", "Rendered markdown outputs")
    task.status = "done"
    save_task(task)


async def run_uploaded_video_task(video_file: UploadFile) -> TaskRecord:
    filename = video_file.filename or "uploaded-video.mp4"
    settings = load_settings()
    task = create_task(
        f"local-upload://{filename}",
        "local",
        "video",
        input_mode="upload",
    )
    directories = ensure_task_dirs(task.task_id)

    try:
        _update_step(task, "detected", "done", "Detected local uploaded video")
        save_task(task)

        output_name = _safe_video_name(filename)
        video_path = directories["raw"] / output_name
        with video_path.open("wb") as destination:
            shutil.copyfileobj(video_file.file, destination)
        await video_file.close()

        task.title = Path(filename).stem or "Uploaded Video"
        task.files.video = _video_file_url(task.task_id, video_path)
        _update_step(task, "fetched", "done", "Saved original uploaded video")
        save_task(task)

        await _process_video_file(
            task,
            video_path=video_path,
            source_name=filename,
            settings=settings,
            directories=directories,
        )
        return task
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)
        for step in task.steps:
            if step.status == "pending":
                step.status = "failed"
                step.message = str(exc)
                step.finished_at = _timestamp()
                break
        save_task(task)
        return task


async def run_zsxq_curl_task(
    curl_text: str,
    *,
    existing_task_id: str | None = None,
    defer_processing: bool = False,
) -> TaskRecord:
    settings = load_settings()
    payload = parse_zsxq_curl(curl_text)
    provider = ZsxqVideoProvider(settings.ffmpeg_path)
    task = (
        get_task(existing_task_id)
        if existing_task_id
        else create_task(
            "zsxq-curl://masked",
            "zsxq",
            "video",
            input_mode="zsxq_curl",
        )
    )
    directories = ensure_task_dirs(task.task_id)

    try:
        _update_step(task, "detected", "done", "Detected ZSXQ authenticated m3u8 curl")
        task.title = payload.title
        save_task(task)

        if defer_processing:
            _update_step(task, "fetched", "processing", "Queued ZSXQ video download")
            task.status = "processing"
            save_task(task)
            return task

        _update_step(task, "fetched", "processing", "Downloading ZSXQ video with authenticated headers")
        save_task(task)
        video_path = provider.download(payload, directories["raw"])
        task.files.video = _video_file_url(task.task_id, video_path)
        _update_step(task, "fetched", "done", "Downloaded original ZSXQ video")
        save_task(task)

        await _process_video_file(
            task,
            video_path=video_path,
            source_name=video_path.name,
            settings=settings,
            directories=directories,
        )
        return task
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)
        for step in task.steps:
            if step.status in {"pending", "processing"}:
                step.status = "failed"
                step.message = str(exc)
                step.finished_at = _timestamp()
                break
        save_task(task)
        return task
