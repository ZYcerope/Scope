from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from scope_backend.api.routes.capabilities import _detection_status
from scope_backend.compute import native_engine
from scope_backend.config import Settings, get_settings
from scope_backend.infrastructure.database import get_db_session

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def liveness(
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str]:
    detection = _detection_status(settings)
    return {
        "status": "ok",
        "native_compute": native_engine(),
        "detection_engine": "yolo26",
        "detection_model": detection.model,
        "detection_status": detection.state,
    }


@router.get("/ready")
async def readiness(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database is not ready.") from exc
    return {"status": "ready"}
