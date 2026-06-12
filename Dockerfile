# Juspaid RAG Bot — production image (Telegram, WhatsApp, ingestion, scheduler)
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/app/.playwright

# FFmpeg (voice) + Chromium/Playwright system libraries (crawl4ai website scraping)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    ca-certificates \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2 \
    fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Install Python dependencies first (better layer caching)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code
COPY main.py whatsapp_main.py ingest.py scheduler.py ./
COPY src ./src

RUN uv sync --frozen --no-dev \
    && uv run playwright install chromium

RUN mkdir -p data docs conversations temp_audio data/scraped_websites logs

EXPOSE 5000

# Override in docker-compose: main.py | whatsapp_main.py | scheduler.py
CMD ["uv", "run", "main.py"]
