import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response

from scope_backend import __version__
from scope_backend.api.router import api_router
from scope_backend.config import get_settings
from scope_backend.core.observability import configure_logging, request_id_context
from scope_backend.infrastructure.database import dispose_database_engines

settings = get_settings()
configure_logging()
logger = logging.getLogger("scope.api")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await dispose_database_engines()


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="Research-stage nail-image observation API. Disease diagnosis is not enabled.",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    lifespan=lifespan,
)

app.include_router(api_router, prefix=settings.api_prefix)


@app.middleware("http")
async def request_boundary(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = uuid4().hex
    request.state.request_id = request_id
    token = request_id_context.set(request_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        if request.url.path not in {"/docs", "/redoc", "/openapi.json"}:
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'"
            )
        logger.info(
            "request.completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
            },
        )
        return response
    except Exception:
        logger.exception(
            "request.failed",
            extra={"method": request.method, "path": request.url.path},
        )
        raise
    finally:
        request_id_context.reset(token)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "service": "scope-api",
        "version": __version__,
        "status": "research_foundation",
    }
