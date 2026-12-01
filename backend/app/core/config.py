"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings — values come from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )

    # ── App ────────────────────────────────────
    APP_NAME: str = "frekl API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api"

    # ── Database ───────────────────────────────
    # Default to SQLite for local dev; override with PostgreSQL URL in prod.
    DATABASE_URL: str = "sqlite:///./budget.db"

    # ── Auth / JWT ─────────────────────────────
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    # 8 hours — with the jti blocklist (server-side revocation) a stolen
    # token is at most useful for one workday. Previously 24 hours.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8

    # ── CORS ───────────────────────────────────
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Rate limiting (app/core/rate_limit.py) ─
    # Fixed-window limits per client IP, applied to the auth endpoints.
    # With RATE_LIMIT_REDIS_URL set, counters are global across workers.
    # Otherwise they are per uvicorn worker (prod runs 4 workers).
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_LOGIN_MAX: int = 5
    RATE_LIMIT_REGISTER_MAX: int = 3
    # change-password / change-email verify the current password (bcrypt)
    # and are the only places a holder of a stolen token can test
    # password guesses — so they get their own (generous) cap as well.
    RATE_LIMIT_CHANGE_PASSWORD_MAX: int = 10
    # Optional Redis backend for cross-worker limits, e.g.
    # redis://redis:6379/0. Empty = in-memory per-worker state.
    # Redis errors fail open (requests allowed), so auth stays available
    # during a Redis outage.
    RATE_LIMIT_REDIS_URL: str = ""

    # ── PDF export (app/services/pdf_export.py) ─
    # Rendering the PDF means running LibreOffice on the budget's Excel
    # workbook. In production that happens in the converter sidecar
    # (converter/), so this image carries no LibreOffice install — set this
    # to its address, e.g. http://converter:8100/convert.
    # Empty = convert locally with a soffice on PATH (dev machines and
    # single-container setups).
    PDF_CONVERTER_URL: str = ""
    # Covers the queueing wait plus the conversion itself; must stay above
    # the converter's own CONVERSION_TIMEOUT_S (120 s), so the API is the
    # one that reports "took too long" instead of hanging on the socket.
    PDF_CONVERTER_TIMEOUT_SECONDS: int = 150

    # ── Upload limits (Excel import) ───────────
    # Guards against memory exhaustion / DoS via oversized or
    # decompression-bomb .xlsx files.
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB compressed .xlsx
    # Decompressed zip content — an .xlsx is a zip archive, and a small
    # file can expand enormously (zip bomb).
    MAX_UNCOMPRESSED_BYTES: int = 50 * 1024 * 1024  # 50 MB
    MAX_ZIP_ENTRIES: int = 200  # a valid .xlsx has well under 50 entries
    MAX_EXCEL_ROWS: int = 10_000
    MAX_EXCEL_COLUMNS: int = 100


# The well-known dev default — must never be used in production.
INSECURE_DEFAULT_SECRET_KEY = "change-me-in-production"

# Minimum entropy requirement for the signing key (HS256).
MIN_SECRET_KEY_LENGTH = 32


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()


def validate_security_settings() -> None:
    """Fail fast if security-critical settings are still at their defaults.

    Called on application startup. Skipped when DEBUG is enabled so local
    development and the test suite keep working with the default key.

    Raises:
        RuntimeError: If SECRET_KEY is the known default or too short.
            Without a strong secret, JWTs can be forged by anyone who knows
            the default, i.e. full account takeover.
    """
    if settings.DEBUG:
        return

    if settings.SECRET_KEY == INSECURE_DEFAULT_SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is still set to the default value. Anyone can forge "
            "authentication tokens with it. Generate a strong key with:\n"
            '  python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )
    if len(settings.SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
        raise RuntimeError(
            f"SECRET_KEY is too short (minimum {MIN_SECRET_KEY_LENGTH} "
            "characters). Generate a strong key with:\n"
            '  python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )

    if "*" in settings.BACKEND_CORS_ORIGINS:
        # With allow_credentials=True, starlette echoes back any request
        # origin when "*" is configured — letting any website make
        # credentialed requests to the API.
        raise RuntimeError(
            'BACKEND_CORS_ORIGINS must not contain "*". List the exact '
            'frontend origins instead, e.g. ["https://budget.example.com"].'
        )
