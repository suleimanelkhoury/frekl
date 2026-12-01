"""frekl. PDF converter — a tiny HTTP front end for headless LibreOffice.

The PDF export mirrors the Excel export, so it is produced by letting
LibreOffice convert the very same styled workbook. LibreOffice is roughly
500 MB of packages, which would make the API image twice its size and put
a 245 MB-per-conversion spike next to every request handler — so it lives
here instead. The API builds the workbook (:mod:`app.services.excel_export`)
and POSTs its bytes to ``POST /convert``; this service returns the PDF.

Two things make it safe to expose to the API:

- It takes workbook bytes and returns PDF bytes and nothing else — no
  database, no credentials, no file paths from the caller.
- ``MAX_CONCURRENT_CONVERSIONS`` caps how many soffice processes may run at
  once; when all slots are taken the answer is 503 + ``Retry-After``, which
  the API turns into "please try again". Memory stays bounded at roughly
  ``MAX_CONCURRENT_CONVERSIONS * 245 MB``.

Run it unprivileged and internal-only: the compose files publish no port.
"""

import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

import structlog
from fastapi import Body, FastAPI, Request, Response
from fastapi.responses import JSONResponse

# ── Configuration (env) ───────────────────────
# LibreOffice's first run creates a user profile; conversions normally
# finish in 1–3 s, but cold starts on slow disks can take longer.
CONVERSION_TIMEOUT_S = int(os.environ.get("CONVERSION_TIMEOUT_S", "120"))
# Each conversion peaks at ~245 MB, so this is the memory knob.
MAX_CONCURRENT_CONVERSIONS = int(os.environ.get("MAX_CONCURRENT_CONVERSIONS", "2"))
# A budget workbook is a few dozen KB; anything larger is not our own
# export, so refuse to hand it to LibreOffice at all.
MAX_INPUT_BYTES = int(os.environ.get("MAX_INPUT_BYTES", str(10 * 1024 * 1024)))

# ── Logging ───────────────────────────────────
# Mirrors app/core/logging.py so both containers emit the same JSON in
# production (kept local: this image ships neither the app nor its deps).
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer()
        if os.environ.get("DEBUG", "").lower() in ("1", "true")
        else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger("pdf_converter")


class ConversionError(Exception):
    """LibreOffice could not produce a PDF from the given workbook."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ConversionSlots:
    """Counting semaphore with a readable level, so /healthz can report it.

    ``threading.Semaphore`` alone cannot say how many slots are free without
    poking at its private counter.
    """

    def __init__(self, total: int) -> None:
        self.total = total
        self._free = total
        self._lock = threading.Lock()

    def try_acquire(self) -> bool:
        with self._lock:
            if self._free == 0:
                return False
            self._free -= 1
            return True

    def release(self) -> None:
        with self._lock:
            self._free += 1

    @property
    def free(self) -> int:
        with self._lock:
            return self._free


# A full set means "busy", not "broken".
_slots = ConversionSlots(MAX_CONCURRENT_CONVERSIONS)

app = FastAPI(
    title="frekl PDF converter",
    # Internal service: no need to advertise a schema (or let anyone browse one).
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


def soffice_to_pdf(workbook: bytes, *, timeout_s: int = CONVERSION_TIMEOUT_S) -> bytes:
    """Convert workbook bytes to PDF with headless Calc.

    Raises:
        ConversionError: soffice missing, conversion failure, or timeout.
    """
    soffice = shutil.which("soffice")
    if soffice is None:
        raise ConversionError("soffice_not_installed")

    with tempfile.TemporaryDirectory(prefix="frekl-pdf-") as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "budget.xlsx"
        source.write_bytes(workbook)

        # One profile per conversion: parallel requests must not fight
        # over LibreOffice's single-instance profile lock.
        profile = tmp_path / "lo-profile"
        command = [
            soffice,
            "--headless",
            "--norestore",
            "--nologo",
            f"-env:UserInstallation=file://{profile}",
            "--convert-to",
            "pdf:calc_pdf_Export",
            "--outdir",
            str(tmp_path),
            str(source),
        ]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ConversionError("timeout") from exc

        pdf = tmp_path / "budget.pdf"
        if result.returncode != 0 or not pdf.is_file():
            raise ConversionError("conversion_failed")
        return pdf.read_bytes()


def _error(status_code: int, message: str, request: Request) -> JSONResponse:
    """Error envelope shaped like the API's, for easier log correlation."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "status_code": status_code,
                "message": message,
                "path": request.url.path,
                "method": request.method,
            }
        },
    )


@app.middleware("http")
async def reject_oversized_body(request: Request, call_next):
    """Turn away absurd uploads before they are buffered into memory.

    Checked from the header so a 2 GB POST never reaches the handler;
    chunked uploads without Content-Length are caught again in ``convert``.
    """
    content_length = request.headers.get("content-length", "")
    if content_length.isdigit() and int(content_length) > MAX_INPUT_BYTES:
        return _error(413, "Request body too large.", request)
    return await call_next(request)


@app.get("/healthz")
def healthz() -> dict[str, object]:
    """Liveness/readiness: is soffice there, and how busy are we?"""
    return {
        "status": "ok",
        "soffice": shutil.which("soffice") is not None,
        "free_conversion_slots": _slots.free,
        "max_concurrent_conversions": MAX_CONCURRENT_CONVERSIONS,
    }


@app.post("/convert")
def convert(request: Request, workbook: bytes = Body(...)) -> Response:
    """Convert an uploaded .xlsx workbook to PDF.

    Takes the raw workbook bytes, answers with ``application/pdf``. The
    workbook itself is never logged — only its size and the outcome. An
    empty body never reaches here: FastAPI rejects it as a missing
    required field (422).
    """
    if len(workbook) > MAX_INPUT_BYTES:
        return _error(413, "Request body too large.", request)

    if not _slots.try_acquire():
        logger.info(
            "pdf_conversion_rejected", reason="busy", workbook_bytes=len(workbook)
        )
        return JSONResponse(
            status_code=503,
            headers={"Retry-After": "2"},
            content={
                "error": {
                    "status_code": 503,
                    "message": "All conversion slots are busy. Try again shortly.",
                }
            },
        )

    try:
        try:
            pdf = soffice_to_pdf(workbook)
        except ConversionError as exc:
            logger.error("pdf_conversion_failed", reason=exc.reason)
            return _error(500, "Conversion failed.", request)
    finally:
        _slots.release()

    logger.info("pdf_converted", workbook_bytes=len(workbook), pdf_bytes=len(pdf))
    return Response(content=pdf, media_type="application/pdf")
