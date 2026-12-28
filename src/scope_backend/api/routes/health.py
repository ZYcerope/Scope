from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from scope_backend.compute import (
    BLOOD_KERNELS,
    blood_engine,
    blood_runtime_info,
    native_engine,
)
from scope_backend.infrastructure.database import get_db_session

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def liveness() -> dict[str, str]:
    runtime = blood_runtime_info()
    kernel_count = len(BLOOD_KERNELS) if runtime is None else runtime.kernel_count
    return {
        "status": "ok",
        "native_compute": native_engine(),
        "exposure_kernel": blood_engine(),
        "blood_kernels": str(kernel_count),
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
