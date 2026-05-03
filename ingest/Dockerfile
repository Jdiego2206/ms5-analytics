FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml .
RUN uv pip install --system --no-cache httpx boto3 python-dotenv

COPY ingest_ms1.py ingest_ms2.py ingest_ms3.py ./

CMD ["sh", "-c", "python ${INGEST_SCRIPT}"]