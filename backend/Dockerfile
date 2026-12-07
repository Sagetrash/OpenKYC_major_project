# syntax=docker/dockerfile:1
# OpenKYC backend image. Works locally and on Hugging Face Spaces (Docker SDK).
FROM python:3.13-slim

# System libs: libgl1 + libglib2.0-0 for opencv-python, libsndfile1 for soundfile.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Hugging Face Spaces runs the container as uid 1000.
RUN useradd -m -u 1000 user && mkdir -p /home/user/app && chown user:user /home/user/app
USER user

ENV HOME=/home/user \
    PATH=/home/user/app/.venv/bin:$PATH \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /home/user/app

# Dependencies first (cached unless pyproject.toml / uv.lock change).
COPY --chown=user:user pyproject.toml uv.lock .python-version* ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code, then install the project itself.
COPY --chown=user:user src ./src
RUN uv sync --frozen --no-dev

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','7860'), timeout=4)" || exit 1

CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
