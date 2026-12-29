
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements-runtime.txt .

RUN pip install --no-cache-dir -r requirements-runtime.txt

RUN groupadd --gid 10001 appgroup \
    && useradd --no-log-init --uid 10001 --gid 10001 appuser

COPY pipeline.py .
COPY data/ ./data/

RUN mkdir -p /app/output \
    && chown appuser:appgroup /app/output

USER appuser

CMD ["python", "pipeline.py"]
