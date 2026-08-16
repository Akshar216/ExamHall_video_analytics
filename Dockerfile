# Multi-stage production-ready Dockerfile for Offline Exam Analytics Backend
FROM python:3.12-slim AS base

# Install OS dependencies including ffmpeg for offline video processing and libpq for postgres
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

# Install python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . /app/

# Create media and static directories
RUN mkdir -p /app/media /app/staticfiles /app/media/videos /app/media/evidence_clips /app/media/reports /app/media/datasets /app/media/thumbnails

# Expose port
EXPOSE 8000

# Default entrypoint starts gunicorn server
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "config.wsgi:application"]
