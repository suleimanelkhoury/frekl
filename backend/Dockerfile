# ── Backend Dockerfile ────────────────────────
FROM python:3.11-slim AS backend

# Prevent Python from writing .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies: LibreOffice (headless Calc) converts the Excel
# export into PDF exports, and Carlito (metric-compatible with Calibri,
# the workbook default font) lets LibreOffice compute column widths
# exactly like Excel does.
#
# No compiler here on purpose: every Python dependency installs from a
# prebuilt wheel (psycopg2-binary included), and the toolchain would cost
# ~200 MB. The -nogui metapackage skips the GTK/windowing stack; the
# fallback covers Debian releases that only ship the plain metapackage.
# dpkg then drops docs/manpages/locales from every package unpacked after
# this line, and the Calc-unused data dirs (clip-art gallery, document
# templates, wizards, XSLT filters) go with it — program/, share/config,
# share/filter and share/registry must stay, the PDF export needs those.
RUN printf 'path-exclude=/usr/share/doc/*\npath-exclude=/usr/share/man/*\npath-exclude=/usr/share/info/*\npath-exclude=/usr/share/gtk-doc/*\npath-exclude=/usr/share/locale/*\npath-exclude=/usr/share/lintian/*\n' \
        > /etc/dpkg/dpkg.cfg.d/size-excludes \
    && apt-get update \
    && (apt-get install -y --no-install-recommends libreoffice-calc-nogui \
        || apt-get install -y --no-install-recommends libreoffice-calc) \
    && apt-get install -y --no-install-recommends fonts-crosextra-carlito \
    && rm -rf /var/lib/apt/lists/* \
               /usr/share/doc /usr/share/man /usr/share/info \
               /usr/lib/libreoffice/help \
               /usr/lib/libreoffice/share/gallery \
               /usr/lib/libreoffice/share/template \
               /usr/lib/libreoffice/share/wizards \
               /usr/lib/libreoffice/share/xslt \
               /usr/lib/libreoffice/share/wordbook \
               /usr/lib/libreoffice/share/autocorr \
               /usr/lib/libreoffice/share/autotext \
               /usr/lib/libreoffice/share/tipoftheday

# Install Python dependencies first (better layer caching). Runtime only —
# the test tools live in requirements-dev.txt / the test target below.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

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

# ── Test target ───────────────────────────────
# Same image plus the dev tools, built only where tests run (CI builds
# --target test to exercise the PDF export against this LibreOffice).
FROM backend AS test
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
USER appuser
