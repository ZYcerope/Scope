from fastapi import FastAPI

from nailscope import __version__
from nailscope.api.router import api_router
from nailscope.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="Research-stage nail image observation API. Disease diagnosis is not enabled.",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)

app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "service": "nailscope-api",
        "version": __version__,
        "status": "research_foundation",
    }
