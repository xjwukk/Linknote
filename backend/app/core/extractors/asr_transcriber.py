from __future__ import annotations

import json
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.models.settings import AppSettings


def test_asr_configuration(settings: AppSettings) -> dict[str, str | bool]:
    provider = settings.asr_provider.strip().lower()
    if provider != "sensevoice":
        return {
            "ok": False,
            "message": f"Unsupported ASR provider: {settings.asr_provider}. This project now supports sensevoice only.",
        }

    model_ref = settings.asr_model_local_path.strip() or settings.asr_model_id.strip()
    if not model_ref:
        return {
            "ok": False,
            "message": "缺少 ASR 模型路径或模型 ID。",
        }

    try:
        from funasr import AutoModel
    except ImportError as exc:
        return {
            "ok": False,
            "message": f"funasr 不可用：{exc}",
        }

    try:
        model_kwargs = _build_sensevoice_model_kwargs(model_ref, settings)
        AutoModel(
            model=model_ref,
            **model_kwargs,
        )
        return {
            "ok": True,
            "message": f"ASR 配置测试成功，可加载模型：{model_ref}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "message": f"ASR 配置测试失败：{exc}",
        }


def transcribe_with_asr(settings: AppSettings, audio_path: Path) -> dict[str, Any]:
    duration = _probe_duration_seconds(settings.ffmpeg_path, audio_path)
    if duration >= settings.whisper_threshold_minutes * 60:
        return _transcribe_with_faster_whisper(settings, audio_path)

    provider = settings.asr_provider.strip().lower()
    if provider != "sensevoice":
        raise RuntimeError(
            f"Unsupported ASR provider: {settings.asr_provider}. This project now supports sensevoice only."
        )
    return _transcribe_with_sensevoice(settings, audio_path)


def write_segments_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _transcribe_with_sensevoice(
    settings: AppSettings, audio_path: Path
) -> dict[str, Any]:
    model_ref = settings.asr_model_local_path.strip() or settings.asr_model_id.strip()
    if not model_ref:
        raise RuntimeError(
            "SenseVoiceSmall is not configured. Please set a local model path or model id."
        )

    try:
        from funasr import AutoModel
        from funasr.utils.postprocess_utils import rich_transcription_postprocess
    except ImportError as exc:
        raise RuntimeError(
            "funasr is not installed. Install backend dependencies again to enable SenseVoiceSmall."
        ) from exc

    model = _load_sensevoice_model(
        model_ref,
        settings.asr_model_id,
        settings.asr_device,
    )
    language = _normalize_sensevoice_language(settings.asr_language)

    merged_texts: list[str] = []
    merged_segments: list[dict[str, Any]] = []
    detected_language = settings.asr_language
    segment_id = 1

    for chunk_path, offset_seconds in _split_audio_chunks(settings.ffmpeg_path, audio_path):
        result = model.generate(
            input=str(chunk_path),
            cache={},
            language=language,
            use_itn=True,
            batch_size=1,
        )
        if not result:
            continue

        first = result[0]
        detected_language = first.get("lang") or detected_language
        raw_text = str(first.get("text", "")).strip()
        text = _clean_sensevoice_text(raw_text, rich_transcription_postprocess)
        if text:
            merged_texts.append(text)

        raw_segments = first.get("sentence_info") or first.get("segments") or []
        if raw_segments:
            for segment in raw_segments:
                segment_text = _clean_sensevoice_text(
                    str(
                        segment.get("text")
                        or segment.get("sentence")
                        or segment.get("raw_text")
                        or ""
                    ).strip(),
                    rich_transcription_postprocess,
                )
                if not segment_text:
                    continue
                start = round(float(segment.get("start", 0.0)) + offset_seconds, 3)
                end = round(float(segment.get("end", 0.0)) + offset_seconds, 3)
                merged_segments.append(
                    {
                        "id": segment_id,
                        "start": start,
                        "end": end,
                        "text": segment_text,
                    }
                )
                segment_id += 1
        elif text:
            duration = _probe_duration_seconds(settings.ffmpeg_path, chunk_path)
            merged_segments.append(
                {
                    "id": segment_id,
                    "start": round(offset_seconds, 3),
                    "end": round(offset_seconds + duration, 3),
                    "text": text,
                }
            )
            segment_id += 1

    text = "\n".join(part for part in merged_texts if part).strip()
    if not text:
        text = "ASR completed but produced an empty transcript."

    return {
        "text": text,
        "segments": merged_segments,
        "language": detected_language,
        "duration": None,
    }


def _transcribe_with_faster_whisper(
    settings: AppSettings, audio_path: Path
) -> dict[str, Any]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Install backend dependencies again to enable long-video ASR."
        ) from exc

    model = _load_whisper_model(
        settings.whisper_model_size,
        settings.asr_device,
        settings.asr_compute_type,
    )
    language = None if _normalize_sensevoice_language(settings.asr_language) == "auto" else "zh"
    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
        beam_size=5,
        condition_on_previous_text=False,
    )

    merged_segments: list[dict[str, Any]] = []
    texts: list[str] = []
    for index, segment in enumerate(segments, start=1):
        text = str(segment.text or "").strip()
        if not text:
            continue
        texts.append(text)
        merged_segments.append(
            {
                "id": index,
                "start": round(float(segment.start), 3),
                "end": round(float(segment.end), 3),
                "text": text,
            }
        )

    text = "\n".join(texts).strip() or "ASR completed but produced an empty transcript."
    detected_language = getattr(info, "language", None) or settings.asr_language
    return {
        "text": text,
        "segments": merged_segments,
        "language": detected_language,
        "duration": None,
    }


def _normalize_sensevoice_language(language: str) -> str:
    value = (language or "").strip().lower()
    if not value or value == "auto":
        return "auto"
    if value in {"zh", "zh-cn", "cmn", "mandarin", "chinese"}:
        return "zn"
    return value


def _build_sensevoice_model_kwargs(model_ref: str, settings: AppSettings) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "trust_remote_code": True,
        "vad_model": "fsmn-vad",
        "vad_kwargs": {"max_single_segment_time": 30000},
        "device": settings.asr_device,
    }

    path = Path(model_ref)
    if path.exists():
        return kwargs

    repo = (settings.asr_model_id or model_ref).strip().lower()
    kwargs["hub"] = "ms" if repo.startswith("iic/") else "hf"
    return kwargs


@lru_cache(maxsize=4)
def _load_sensevoice_model(model_ref: str, model_id: str, asr_device: str):
    from funasr import AutoModel

    settings = AppSettings(asr_model_id=model_id, asr_device=asr_device)
    return AutoModel(model=model_ref, **_build_sensevoice_model_kwargs(model_ref, settings))


@lru_cache(maxsize=3)
def _load_whisper_model(model_size: str, asr_device: str, compute_type: str):
    from faster_whisper import WhisperModel

    return WhisperModel(model_size, device=asr_device, compute_type=compute_type)


def _split_audio_chunks(ffmpeg_path: str, audio_path: Path) -> list[tuple[Path, float]]:
    duration = _probe_duration_seconds(ffmpeg_path, audio_path)
    if duration <= 30:
        return [(audio_path, 0.0)]

    chunks: list[tuple[Path, float]] = []
    chunk_length = 25.0
    temp_dir = Path(tempfile.mkdtemp(prefix="linknote-asr-", dir=str(audio_path.parent)))
    start = 0.0
    index = 0
    while start < duration:
        index += 1
        chunk_path = temp_dir / f"chunk_{index:04d}.wav"
        command = [
            ffmpeg_path,
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{start:.3f}",
            "-t",
            f"{chunk_length:.3f}",
            "-i",
            str(audio_path),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(chunk_path),
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0 or not chunk_path.exists():
            detail = completed.stderr.strip() or completed.stdout.strip() or "ffmpeg chunk split failed"
            raise RuntimeError(f"Audio chunk split failed: {detail}")
        chunks.append((chunk_path, start))
        start += chunk_length
    return chunks


def _probe_duration_seconds(ffmpeg_path: str, path: Path) -> float:
    ffprobe_path = _resolve_ffprobe_path(ffmpeg_path)
    command = [
        ffprobe_path,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "ffprobe failed"
        raise RuntimeError(f"Audio duration probe failed: {detail}")
    try:
        return float(completed.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"Audio duration probe returned invalid value: {completed.stdout!r}") from exc


def _resolve_ffprobe_path(ffmpeg_path: str) -> str:
    lower = ffmpeg_path.lower()
    if lower.endswith("ffmpeg.exe"):
        return ffmpeg_path[:-10] + "ffprobe.exe"
    if lower.endswith("ffmpeg"):
        return ffmpeg_path[:-6] + "ffprobe"
    return "ffprobe"


def _clean_sensevoice_text(raw_text: str, postprocess: Any) -> str:
    if not raw_text:
        return ""
    cleaned = re.sub(r"<\|[^>]+\|>", "", raw_text).strip()
    if not cleaned:
        return ""
    return postprocess(cleaned).strip()
