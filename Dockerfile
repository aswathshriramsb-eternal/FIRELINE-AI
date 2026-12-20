# FIRELINE AI Simulation & Predictive AI Backend (FastAPI + Geospatial + Models 01-12)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8005

WORKDIR /app

# System libraries needed for rasterio/GDAL, pyproj, shapely, scipy
RUN apt-get update && apt-get install -y --no-install-recommends \
    libexpat1 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY data ./data
COPY outputs ./outputs
# Optional: include prebuilt SPA static assets for single-origin deploy if present
COPY frontend/dist ./frontend/dist

EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://127.0.0.1:${PORT}/api/health || exit 1

CMD ["sh", "-c", "uvicorn backend.api.main:app --host 0.0.0.0 --port ${PORT:-8005} --proxy-headers --forwarded-allow-ips='*'"]
