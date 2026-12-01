# ── PDF converter Dockerfile ────────────────────
# Build context is the repository root (it needs the app's UI fonts from
# backend/app/services/assets/fonts/), so:
#   docker build -f converter/Dockerfile .
#
# This image carries the LibreOffice install the API image no longer has.
# Splitting them keeps the API image small and fast to deploy, keeps the
# ~245 MB per-conversion memory spike in one place where it can be capped
# (MAX_CONCURRENT_CONVERSIONS), and lets the converter scale separately.
FROM python:3.11-slim AS converter

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Headless Calc converts the workbook; Carlito is metric-compatible with
# Calibri (the workbook default font), so LibreOffice computes column
# widths exactly like Excel does. The -nogui metapackage skips the
# GTK/windowing stack; the fallback covers Debian releases that only ship
# the plain metapackage. Docs/manpages and the Calc-unused data dirs are
# dropped — program/, share/config, share/filter and share/registry stay,
# the PDF export needs those.
#
# The .deb downloads live in a BuildKit cache mount, NOT the layer: when
# this step's cache is invalidated (base image update, instruction
# change), the ~330 MB of LibreOffice packages come back from the local
# cache instead of the network. Requires BuildKit (buildx) — the default
# on docker compose build since the buildx plugin is installed.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    printf 'path-exclude=/usr/share/doc/*\npath-exclude=/usr/share/man/*\npath-exclude=/usr/share/info/*\npath-exclude=/usr/share/gtk-doc/*\npath-exclude=/usr/share/locale/*\npath-exclude=/usr/share/lintian/*\n' \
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

# The Excel file references the UI font by name only — without these TTFs
# installed system-wide, LibreOffice would fall back to another font and
# the PDF would not match the Excel export.
COPY backend/app/services/assets/fonts/ /usr/local/share/fonts/ibm-plex/
RUN fc-cache -f

# Install Python dependencies first (better layer caching)
COPY converter/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY converter/ .

# Run as a non-root user; LibreOffice writes its per-conversion user
# profile into the request's temp dir, so only /app and /tmp are touched.
RUN useradd --create-home --uid 1000 converter \
    && chown -R converter:converter /app
USER converter

# Expose the converter port (internal network only — never published)
EXPOSE 8100

# Single worker: conversions are capped by MAX_CONCURRENT_CONVERSIONS, and
# one process keeps that cap exact.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100"]
