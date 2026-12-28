from fastapi import APIRouter

from scope_backend.api.routes.capabilities import router as capabilities_router
from scope_backend.api.routes.health import router as health_router
from scope_backend.api.routes.observations import router as observations_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(capabilities_router)
api_router.include_router(observations_router)
