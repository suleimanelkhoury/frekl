"""Global exception handlers for consistent error responses.

Registered in app/main.py via `register_exception_handlers(app)`.
"""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger(__name__)


def get_language(request: Request) -> str:
    """Determine the response language from the Accept-Language header.

    Returns "de" for German, "en" for English (default). Public because
    other language-aware responses (the export endpoints pick the
    download's label language with the same rule) reuse it.
    """
    accept_lang = request.headers.get("Accept-Language", "").lower()
    if accept_lang.startswith("de"):
        return "de"
    return "en"


def _extract_message(detail: object, lang: str) -> str:
    """Extract a human-readable message from an HTTPException detail.

    Handles three cases:
    1. detail is a dict with "en"/"de" keys → pick the right language
    2. detail is a string → return as-is
    3. anything else → stringify
    """
    if isinstance(detail, dict):
        if lang == "de" and "de" in detail:
            return str(detail["de"])
        if "en" in detail:
            return str(detail["en"])
        # Fallback: return first string value
        for value in detail.values():
            if isinstance(value, str):
                return value
        return str(detail)
    return str(detail) if detail else ""


def _error_response(
    request: Request,
    status_code: int,
    message: str,
    detail: object | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a consistent JSON error response.

    ``detail`` is the exception's original detail (bilingual dict,
    string, or validation error list); ``headers`` are HTTP response
    headers such as ``WWW-Authenticate`` — they go on the HTTP
    response, never inside the JSON envelope.
    """
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content=jsonable_encoder(
            {
                "error": {
                    "status_code": status_code,
                    "message": message,
                    "detail": detail,
                    "path": str(request.url.path),
                    "method": request.method,
                }
            }
        ),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the FastAPI app."""

    # ── App exceptions (custom, with German/English messages) ──
    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        lang = get_language(request)
        message = exc.detail_de if lang == "de" else exc.detail_en
        logger.warning(
            "app_exception",
            status_code=exc.status_code,
            path=request.url.path,
            method=request.method,
            message_en=exc.detail_en,
            message_de=exc.detail_de,
        )
        return _error_response(
            request,
            exc.status_code,
            message,
            detail=exc.detail,
            headers=exc.headers,
        )

    # ── Generic HTTPException (404, 400, 401, 409, etc.) ──
    # Preserves the original detail, picking the right language if it's a
    # dict with en/de keys. Exception headers (e.g. WWW-Authenticate on
    # 401) are sent as HTTP response headers.
    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        lang = get_language(request)
        message = _extract_message(exc.detail, lang) or "Request failed."
        logger.info(
            "http_exception",
            status_code=exc.status_code,
            path=request.url.path,
            method=request.method,
            message=message,
        )
        return _error_response(
            request,
            exc.status_code,
            message,
            detail=exc.detail,
            headers=exc.headers,
        )

    # ── 422 — Pydantic validation errors ──────
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        lang = get_language(request)
        message = (
            "Validierungsfehler — bitte überprüfen Sie Ihre Eingaben."
            if lang == "de"
            else "Validation error — please check your input."
        )
        logger.info(
            "validation_error",
            path=request.url.path,
            method=request.method,
            errors=exc.errors(),
        )
        return _error_response(
            request,
            # HTTP_422_UNPROCESSABLE_ENTITY was renamed in starlette >= 0.46
            getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
            message,
            detail=exc.errors(),
        )

    # ── 500 — Internal server error ───────────
    # The database and unhandled-exception handlers share one shape:
    # bilingual generic message, log only the exception class (never the
    # message — it can carry SQL/bound parameters or user input), and a
    # uniform 500 response.
    def _internal_error(
        request: Request,
        exc: Exception,
        *,
        message_en: str,
        message_de: str,
        event: str,
    ) -> JSONResponse:
        lang = get_language(request)
        logger.error(
            event,
            path=request.url.path,
            method=request.method,
            # Only the exception class — str(exc) can contain SQL with
            # bound parameter values (user data), and exc_info would
            # include str(exc) as the traceback's final line.
            error_type=type(exc).__name__,
        )
        return _error_response(
            request,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            message_de if lang == "de" else message_en,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        return _internal_error(
            request,
            exc,
            message_en="A database error occurred.",
            message_de="Ein Datenbankfehler ist aufgetreten.",
            event="database_error",
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return _internal_error(
            request,
            exc,
            message_en="An unexpected error occurred.",
            message_de="Ein unerwarteter Fehler ist aufgetreten.",
            event="unhandled_exception",
        )
