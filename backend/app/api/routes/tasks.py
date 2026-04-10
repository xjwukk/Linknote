import asyncio

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.core.intake.zsxq_curl import ZsxqCurlParseError
from app.core.pipeline.task_runner import (
    get_task,
    run_task,
    run_uploaded_video_task,
    run_zsxq_curl_task,
)
from app.core.storage.task_store import delete_task, list_tasks
from app.schemas.task import (
    BatchDeleteTasksRequest,
    CreateTaskRequest,
    CreateZsxqCurlTaskRequest,
)


router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("")
async def create_task(request: CreateTaskRequest) -> dict[str, str]:
    try:
        task = await run_task(str(request.url))
        if task.status == "failed":
            raise HTTPException(
                status_code=400,
                detail=task.error_message or "Task creation failed",
            )
        return {"task_id": task.task_id, "status": task.status}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/upload")
async def upload_video_task(video: UploadFile = File(...)) -> dict[str, str]:
    if not video.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    task = await run_uploaded_video_task(video)
    return {"task_id": task.task_id, "status": task.status}


def _run_zsxq_curl_task_sync(curl: str, task_id: str) -> None:
    import asyncio
    asyncio.run(run_zsxq_curl_task(curl, existing_task_id=task_id))


@router.post("/zsxq-curl")
async def create_zsxq_curl_task(
    request: CreateZsxqCurlTaskRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    try:
        task = await run_zsxq_curl_task(request.curl, defer_processing=True)
        background_tasks.add_task(
            _run_zsxq_curl_task_sync,
            request.curl,
            task.task_id,
        )
        return {"task_id": task.task_id, "status": task.status}
    except ZsxqCurlParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("")
async def get_tasks() -> dict[str, list[dict]]:
    items = [
        {
            "task_id": task.task_id,
            "title": task.title,
            "platform": task.platform,
            "content_type": task.content_type,
            "status": task.status,
            "created_at": task.created_at,
        }
        for task in list_tasks()
    ]
    return {"items": items}


@router.get("/{task_id}")
async def get_task_detail(task_id: str):
    try:
        task = get_task(task_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    return task.model_dump()


@router.post("/batch-delete")
async def batch_remove_tasks(
    request: BatchDeleteTasksRequest,
) -> dict[str, list[str] | int]:
    deleted: list[str] = []
    missing: list[str] = []

    for task_id in request.task_ids:
        try:
            delete_task(task_id)
            deleted.append(task_id)
        except FileNotFoundError:
            missing.append(task_id)

    return {
        "deleted_count": len(deleted),
        "deleted": deleted,
        "missing": missing,
    }


@router.delete("/{task_id}")
async def remove_task(task_id: str) -> dict[str, str]:
    try:
        delete_task(task_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    return {"task_id": task_id, "status": "deleted"}
