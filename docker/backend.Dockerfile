# API image. Build context is the repository root:
#   docker build -f docker/backend.Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# backend/app/brand.py reads /srv/brand/brand.json (two levels above app/).
COPY brand brand
COPY backend backend

RUN useradd --system --uid 10001 app
USER app
WORKDIR /srv/backend
EXPOSE 18110
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "18110"]
