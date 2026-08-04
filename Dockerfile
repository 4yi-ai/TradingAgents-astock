FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build
COPY . .
RUN pip install --no-cache-dir .

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# CJK fonts so PDF export (fpdf2) can render Chinese reports inside the container
# (issue #48 — the slim image ships no CJK font, so _find_cjk_font() returns None).
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-wqy-microhei fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home appuser
USER appuser
WORKDIR /home/appuser/app

# Pre-create the data dir (owned by appuser) BEFORE the named volume mounts onto
# it. Docker copies an EMPTY named volume's ownership from the image directory it
# mounts over; if that directory doesn't exist in the image, Docker creates the
# mountpoint as root:root and the app — running as appuser — can't write its
# cache/logs/memory. That is the "[Errno 13] Permission denied:
# /home/appuser/.tradingagents/cache" reported in issue #46.
RUN mkdir -p /home/appuser/.tradingagents/cache \
             /home/appuser/.tradingagents/logs \
             /home/appuser/.tradingagents/memory

COPY --from=builder --chown=appuser:appuser /build .

# Default to the headless Streamlit web UI so the image is directly deployable
# on container platforms (health endpoint: /_stcore/health). The CLI is still
# available via `docker run --entrypoint tradingagents ...` or the compose
# `tradingagents` service, which sets that entrypoint explicitly.
# CORS/XSRF must BOTH be off (Streamlit force-re-enables CORS while XSRF is
# on): behind a reverse proxy that rewrites Host, Streamlit rejects the
# WebSocket handshake with "Rejecting WebSocket connection from disallowed
# origin" and the UI hangs on the skeleton. Safe here — the hosting platform
# authenticates every request before it reaches this container.
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_ENABLE_CORS=false \
    STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false

EXPOSE 8501

ENTRYPOINT ["tradingagents-web"]
