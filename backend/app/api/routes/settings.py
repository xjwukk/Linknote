from fastapi import APIRouter

from app.core.ai.llm_client import test_llm_connection
from app.core.extractors.asr_transcriber import test_asr_configuration
from app.core.storage.task_store import load_settings, save_settings
from app.models.settings import AppSettings


router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
async def get_settings() -> AppSettings:
    return load_settings()


@router.post("")
async def update_settings(settings: AppSettings) -> AppSettings:
    return save_settings(settings)


@router.post("/test-note-llm")
async def verify_note_llm_settings(settings: AppSettings) -> dict[str, str | bool]:
    return await test_llm_connection(settings)


@router.post("/test-asr")
async def verify_asr_settings(settings: AppSettings) -> dict[str, str | bool]:
    return test_asr_configuration(settings)
