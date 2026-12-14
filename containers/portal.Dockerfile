# GCP Autonomous Intelligence - Operator Portal Container
FROM python:3.11-slim

WORKDIR /workspace

COPY requirements-prod.txt .
RUN pip install --no-cache-dir -r requirements-prod.txt

COPY portal ./portal

ENV PYTHONUNBUFFERED=1
ENV PORT=8501

EXPOSE 8501

CMD ["streamlit", "run", "portal/workspace_ui.py", "--server.port=8501", "--server.address=0.0.0.0"]
