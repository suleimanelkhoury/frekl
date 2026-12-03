# ── Backend Dockerfile ────────────────────────
FROM python:3.11-slim AS backend

# Prevent Python from writing .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# No system packages at all: every Python dependency installs from a
# prebuilt wheel (psycopg2-binary included), and the PDF export's
# LibreOffice install — half a gigabyte, plus ~245 MB per conversion —
# lives in the converter sidecar. Point PDF_CONVERTER_URL at it; without
# it, PDF export reports itself unavailable instead of dragging
# LibreOffice into this image. See converter/Dockerfile.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a non-root user (the app only needs to read its code and talk
# to the DB). Fixed UID 1000 so the dev compose bind mount of ./backend
# keeps working on typical Linux hosts (first user = uid 1000).
RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

# Expose the FastAPI port
EXPOSE 8642

# Run the API with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8642"]

# ── Test target ───────────────────────────────
# Same image plus the dev tools, built only where tests run (CI builds
# --target test to run the suite against the converter sidecar).
FROM backend AS test
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
USER appuser
