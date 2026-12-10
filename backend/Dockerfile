# ARIAL API image. Build context: repository root.
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_SYSTEM_CERTS=1 \
    PIP_CERT=/etc/ssl/certs/ca-certificates.crt \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

# Optional extra CA certificates for TLS-inspecting networks (see docker/certs/README.md),
# then the system libraries WeasyPrint needs to render PDFs. Packages come over HTTPS.
COPY docker/certs/ /usr/local/share/ca-certificates/extra/
RUN update-ca-certificates \
 && sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
 && apt-get update \
 && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir uv==0.11.32

WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --frozen --no-dev
COPY seed/ /app/seed/
COPY tools/ /app/tools/

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin arial \
 && mkdir -p /data/documents \
 && chown -R arial /app /data/documents
USER 10001

ENV PATH=/app/backend/.venv/bin:$PATH \
    ARIAL_SEED_DIR=/app/seed
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2)"
ENTRYPOINT ["/app/backend/docker-entrypoint.sh"]
