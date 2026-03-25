from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.ai.prompts import SYSTEM_PROMPT, build_user_prompt
from app.models.settings import AppSettings


class LLMClientError(RuntimeError):
    pass


def _build_llm_request_url(settings: AppSettings) -> tuple[str, dict[str, str]]:
    base = settings.llm_api_base.rstrip("/")
    url = f"{base}/chat/completions"
    headers: dict[str, str] = {}
    if settings.llm_api_key.strip():
        headers["Authorization"] = f"Bearer {settings.llm_api_key.strip()}"
    return url, headers


async def generate_structured_note(
    settings: AppSettings,
    *,
    title: str,
    content_type: str,
    text: str,
) -> dict[str, Any]:
    provider = settings.llm_provider.strip().lower()
    if provider in {"", "demo-local", "local"}:
        raise LLMClientError("LLM provider is not configured for remote generation.")

    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(
                    title=title,
                    content_type=content_type,
                    text=text,
                    note_prompt_template=settings.note_prompt_template,
                ),
            },
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }

    url, headers = _build_llm_request_url(settings)

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()

    data = response.json()
    content = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )
    if not content:
        raise LLMClientError("LLM returned an empty response.")

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMClientError(f"LLM returned invalid JSON: {content[:300]}") from exc

    return parsed


async def test_llm_connection(settings: AppSettings) -> dict[str, str | bool]:
    provider = settings.llm_provider.strip().lower()
    if provider in {"", "demo-local", "local"}:
        return {
            "ok": False,
            "message": "当前 LLM provider 仍是本地演示模式，未配置远程模型服务。",
        }
    if not settings.llm_api_base.strip():
        return {"ok": False, "message": "缺少 LLM API Base。"}
    if not settings.llm_model.strip():
        return {"ok": False, "message": "缺少 LLM 模型名称。"}

    url, headers = _build_llm_request_url(settings)
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": "You are a connection test assistant."},
            {"role": "user", "content": "Reply with OK only."},
        ],
        "temperature": 0,
        "max_tokens": 16,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
        data = response.json()
        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not content:
            return {"ok": False, "message": "模型接口可连接，但返回内容为空。"}
        return {
            "ok": True,
            "message": f"模型测试成功，返回内容：{content[:120]}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "message": f"模型测试失败：{exc}",
        }
