"""App factory: routers under /api/v1, CORS, request ids and the error envelope (Tech Spec §4.3)."""

import logging
import uuid
from contextlib import asynccontextmanager
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app import dev
from app.core import chain as chainlib
from app.core.config import get_settings
from app.modules import analytics, assistant, auth, caregivers, chain, consents, doctors, documents, extraction, institutions, instructions, issuer, ocr, phone_auth


def _error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse({"error": {"code": code, "message": message, "request_id": rid}}, status_code=status, headers={"X-Request-ID": rid})


async def start_chain() -> None:
    """Check the chain once at startup. A wrong chain or a missing contract stops the API; an
    unreachable RPC doesn't, because the same checks run again before anything is sent."""
    chain = chainlib.get_chain()
    if chain is None:
        return
    try:
        if chain.network in chainlib.LOCAL_NETWORKS:
            await dev.restore_local_chain(chain)
        else:
            await run_in_threadpool(chain.ensure_checked)
    except chainlib.ChainConfigError:
        raise
    except Exception as e:
        # The error's text can hold the RPC URL, and with it an API key: log only its type.
        logging.getLogger(__name__).warning("chain not ready at startup (%s)", type(e).__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_chain()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    dev.check_settings(settings)
    app = FastAPI(title="MediChain API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code = HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_")
        return _error(request, exc.status_code, code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Field names only: submitted values may contain PHI and must not be echoed or logged.
        fields = ", ".join(".".join(str(p) for p in e["loc"][1:]) or "body" for e in exc.errors())
        return _error(request, 422, "validation_error", f"Invalid fields: {fields}")

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(phone_auth.router, prefix="/api/v1")
    app.include_router(caregivers.router, prefix="/api/v1")
    app.include_router(doctors.router, prefix="/api/v1")
    app.include_router(institutions.router, prefix="/api/v1")
    app.include_router(issuer.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(consents.router, prefix="/api/v1")
    app.include_router(chain.router, prefix="/api/v1")
    app.include_router(extraction.router, prefix="/api/v1")
    app.include_router(ocr.router, prefix="/api/v1")
    app.include_router(analytics.router, prefix="/api/v1")
    app.include_router(assistant.router, prefix="/api/v1")
    app.include_router(instructions.router, prefix="/api/v1")
    if settings.dev_login:
        app.include_router(dev.router, prefix="/api/v1")

    @app.get("/health", tags=["ops"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
