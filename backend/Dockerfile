# ── Backend Dockerfile ────────────────────────
FROM python:3.11-slim AS backend

# Prevent Python from writing .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies required by psycopg2 — plus LibreOffice
# (headless Calc) to convert the Excel export into PDF exports, and
# Carlito (metric-compatible with Calibri, the workbook default font)
# so LibreOffice computes column widths exactly like Excel does.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc libpq-dev libreoffice-calc fonts-crosextra-carlito \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Install the app's UI font system-wide so LibreOffice renders PDF
# exports with IBM Plex Sans (the Excel file only references the font
# by name — without these TTFs the PDF would fall back to another font).
COPY app/services/assets/fonts/ /usr/local/share/fonts/ibm-plex/
RUN fc-cache -f

# Run as a non-root user (the app only needs to read its code and talk
# to the DB). Fixed UID 1000 so the dev compose bind mount of ./backend
# keeps working on typical Linux hosts (first user = uid 1000).
RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

# Expose the FastAPI port
EXPOSE 8000

# Run the API with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
