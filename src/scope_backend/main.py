from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import JSONResponse

from scope_backend import __version__
from scope_backend.api.router import api_router
from scope_backend.config import get_settings
from scope_backend.core.observability import configure_logging, request_id_context
from scope_backend.core.rate_limit import RateLimitDecision, RateLimiter
from scope_backend.infrastructure.database import dispose_database_engines
from scope_backend.ml.yolo import clear_detector_cache

settings = get_settings()
configure_logging()
logger = logging.getLogger("scope.api")
rate_limiter = RateLimiter(
    limit=settings.rate_limit_requests,
    window_seconds=float(settings.rate_limit_window_seconds),
)
_DOCUMENTATION_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.inspection_slots = asyncio.Semaphore(settings.inspection_concurrency_limit)
    application.state.rate_limiter = rate_limiter
    logger.info(
        "application.started",
        extra={"method": "STARTUP", "path": settings.environment, "status_code": 200},
    )
    try:
        yield
    finally:
        clear_detector_cache()
        await dispose_database_engines()


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
        "Research-stage nail-image computer-vision backend. "
        "Disease diagnosis is not enabled."
    ),
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
app.include_router(api_router, prefix=settings.api_prefix)


def _apply_security_headers(response: Response, request: Request, request_id: str) -> None:
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Permissions-Policy"] = (
        "accelerometer=(), camera=(), geolocation=(), gyroscope=(), microphone=()"
    )
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.path not in _DOCUMENTATION_PATHS:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"


def _rate_limit_key(request: Request) -> str:
    if request.client is not None and request.client.host:
        return f"ip:{request.client.host}"
    return "ip:unknown"


def _rate_limited_response(decision: RateLimitDecision) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests."},
        headers={
            "Retry-After": str(decision.retry_after_seconds),
            "X-RateLimit-Limit": str(decision.limit),
            "X-RateLimit-Remaining": "0",
        },
    )


@app.middleware("http")
async def request_boundary(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = uuid4().hex
    request.state.request_id = request_id
    token = request_id_context.set(request_id)
    decision: RateLimitDecision | None = None
    try:
        skip_rate_limit = not settings.rate_limit_enabled or request.url.path == (
            f"{settings.api_prefix}/health/live"
        )
        if not skip_rate_limit:
            decision = await rate_limiter.check(_rate_limit_key(request))
        if decision is not None and not decision.allowed:
            response: Response = _rate_limited_response(decision)
        else:
            response = await call_next(request)

        if decision is not None and decision.allowed:
            response.headers["X-RateLimit-Limit"] = str(decision.limit)
            response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
        _apply_security_headers(response, request, request_id)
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
        "status": "research_backend",
    }
