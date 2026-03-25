from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from app.core.renderer.export_builder import build_export_payload
from app.core.storage.task_store import load_task
from app.utils.paths import OUTPUT_ROOT


router = APIRouter(prefix="/api/tasks", tags=["files"])


@router.get("/{task_id}/files/{filename}")
async def download_task_file(task_id: str, filename: str):
    try:
        task = load_task(task_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc

    candidates = [
        OUTPUT_ROOT / task_id / "raw" / filename,
        OUTPUT_ROOT / task_id / "extracted" / filename,
        OUTPUT_ROOT / task_id / "ai" / filename,
        OUTPUT_ROOT / task_id / "rendered" / filename,
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return FileResponse(path)
    raise HTTPException(status_code=404, detail="File not found")


@router.get("/{task_id}/export")
async def export_task_file(
    task_id: str,
    kind: str = Query(..., pattern="^(note|original|transcript)$"),
    format: str = Query(..., pattern="^(md|txt|docx)$"),
):
    try:
        task = load_task(task_id)
        content, filename, media_type = build_export_payload(task, kind, format)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Export source not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=content, media_type=media_type, headers=headers)
