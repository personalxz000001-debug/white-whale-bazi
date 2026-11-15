FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir . && \
    groupadd --system appuser && \
    useradd --system --gid appuser --no-create-home appuser

USER appuser

ENTRYPOINT ["python", "-m", "white_whale_bazi.mcp_server"]
