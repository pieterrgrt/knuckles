# Knuckles: één image. Node alleen in de bouwfase; draait als Python/uvicorn (±60 MB RAM in rust).
# Audio-analyse (essentia) draait per nummer in een kortlevend subproces (piek ±200 MB).
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    KN_DATA_DIR=/data KN_CONTENT_DIR=/app/content KN_STATIC_DIR=/app/frontend/build
WORKDIR /app
COPY backend/requirements.txt backend/requirements-analyse.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt -r backend/requirements-analyse.txt
COPY backend/ backend/
COPY content/ content/
COPY --from=web /web/build frontend/build
RUN useradd --uid 1000 --create-home kn && mkdir -p /data && chown kn /data
USER kn
WORKDIR /app/backend
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips=*"]
