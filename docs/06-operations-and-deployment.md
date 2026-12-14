# Operations and Deployment

## Container Builds via Cloud Build

Build and push all three microservice images (`autointel-gateway`, `autointel-portal`, `autointel-ingest`) using `ci/gcp_container_build_pipeline.yaml`:

```bash
gcloud builds submit --config ci/gcp_container_build_pipeline.yaml .
```

Override `_REGION` or `_REPO_NAME` substitutions if deploying outside `us-central1`:

```bash
gcloud builds submit \
  --config ci/gcp_container_build_pipeline.yaml \
  --substitutions=_REGION=us-east1,_REPO_NAME=autointel-images \
  .
```

## Environment Variable Reference

| Variable | Purpose |
| :--- | :--- |
| `GCP_PROJECT_ID`, `GCP_REGION` | Target GCP project and Vertex AI / Cloud Run region |
| `DOCAI_REGION`, `DOCAI_PROCESSOR_ID` | Document AI processor coordinates (`us` or `eu`) |
| `GCS_LANDING_BUCKET`, `GCS_CURATED_BUCKET` | Raw landing bucket and processed JSON bucket |
| `QDRANT_ENDPOINT`, `QDRANT_API_KEY`, `QDRANT_INDEX_NAME` | Qdrant cluster URL, key, and collection name |
| `GROQ_API_KEY`, `GROQ_MODEL_ID` | Groq API credential and model slug |
| `PG_INSTANCE_CONNECTION`, `PG_USERNAME`, `PG_PASSWORD`, `PG_DATABASE` | Cloud SQL PostgreSQL credentials |
| `REDIS_ENDPOINT`, `REDIS_PORT` | Memorystore Redis host and port |
| `STANDALONE_MODE` | Set `true` locally to use RAM checkpoints and skip Redis/Cloud SQL |
| `GATEWAY_BASE_URL` | Base URL used by `portal/workspace_ui.py` |
| `LOGFIRE_WRITE_KEY`, `LANGSMITH_KEY`, `LANGSMITH_WORKSPACE` | Distributed tracing credentials |
