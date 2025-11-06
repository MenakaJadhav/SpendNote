# Production container for Django + FastAPI (ASGI)
# Uses Gunicorn with UvicornWorker

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps (optional, keep minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir uvicorn[standard] gunicorn

COPY . .

# Collect static (safe even if no static files)
RUN python manage.py collectstatic --noinput || true

EXPOSE 8000

# Set production env defaults (override at runtime)
ENV DJANGO_SECRET_KEY="change-me" \
    DEBUG=0 \
    ALLOWED_HOSTS="*"

# Use Gunicorn with Uvicorn workers to serve the ASGI app
CMD ["gunicorn", "config.asgi:application", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
