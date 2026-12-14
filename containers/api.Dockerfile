# GCP Autonomous Intelligence - API Gateway Container
FROM python:3.11-slim

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libmagic-dev && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

COPY requirements-prod.txt .
RUN pip install --no-cache-dir -r requirements-prod.txt

COPY pyproject.toml .
COPY src ./src

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace/src
ENV PORT=8080

EXPOSE 8080

CMD ["python", "-m", "uvicorn", "autointel.api.server:gateway_app", "--host", "0.0.0.0", "--port", "8080"]
