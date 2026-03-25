from __future__ import annotations

import json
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
        AutoModel(
            model=model_ref,
            vad_model="fsmn-vad",
            vad_kwargs={"max_single_segment_time": 30000},
            device=settings.asr_device,
            hub="hf",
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

    model = AutoModel(
        model=model_ref,
        vad_model="fsmn-vad",
        vad_kwargs={"max_single_segment_time": 30000},
        device=settings.asr_device,
        hub="hf",
    )
    result = model.generate(
        input=str(audio_path),
        cache={},
        language=settings.asr_language or "auto",
        use_itn=True,
        batch_size_s=60,
        merge_vad=True,
        merge_length_s=15,
    )
    if not result:
        raise RuntimeError("SenseVoiceSmall returned an empty result.")

    first = result[0]
    raw_text = str(first.get("text", "")).strip()
    text = rich_transcription_postprocess(raw_text) if raw_text else ""
    if not text:
        text = "ASR completed but produced an empty transcript."

    raw_segments = first.get("sentence_info") or first.get("segments") or []
    normalized_segments = []
    for index, segment in enumerate(raw_segments):
        normalized_segments.append(
            {
                "id": index + 1,
                "start": round(float(segment.get("start", 0.0)), 3),
                "end": round(float(segment.get("end", 0.0)), 3),
                "text": str(
                    segment.get("text")
                    or segment.get("sentence")
                    or segment.get("raw_text")
                    or ""
                ).strip(),
            }
        )

    return {
        "text": text,
        "segments": normalized_segments,
        "language": first.get("lang") or settings.asr_language,
        "duration": first.get("time_stamp") or None,
    }
