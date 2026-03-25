from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.models.downloader import delete_model, download_model, list_model_states


router = APIRouter(prefix="/api/models", tags=["models"])


class ModelActionRequest(BaseModel):
    model_key: str


@router.get("")
async def get_models() -> dict[str, list[dict[str, str]]]:
    return {"items": list_model_states()}


@router.post("/download")
async def trigger_model_download(request: ModelActionRequest) -> dict[str, str]:
    try:
        return download_model(request.model_key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Model not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/delete")
async def remove_model(request: ModelActionRequest) -> dict[str, str]:
    try:
        return delete_model(request.model_key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Model not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
