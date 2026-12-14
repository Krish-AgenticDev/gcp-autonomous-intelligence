"""Centralized platform configuration loaded from environment variables."""

from dataclasses import dataclass
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()


def _read_env(*keys: str, default: str = "") -> str:
    """Return the first non-empty environment variable value from the candidate keys."""
    for key in keys:
        value = os.getenv(key)
        if value is not None and value != "":
            return value
    return default


@dataclass(frozen=True)
class PlatformConfig:
    """Immutable configuration snapshot for all GCP Autonomous Intelligence services."""

    # Google Cloud Platform
    gcp_project_id: str
    gcp_region: str
    docai_region: str
    docai_processor_id: str
    landing_bucket: str
    curated_bucket: str

    # Vector Index (Qdrant)
    qdrant_endpoint: str
    qdrant_api_key: str
    qdrant_index_name: str

    # Inference (Groq)
    groq_api_key: str
    groq_model_id: str

    # Relational State (Cloud SQL) & Semantic Cache (Redis)
    pg_username: str
    pg_password: str
    pg_database: str
    pg_instance_connection: str
    redis_endpoint: str
    redis_port: int

    # Execution Mode
    standalone_mode: bool

    # Observability
    logfire_write_key: str
    langsmith_enabled: str
    langsmith_api_key: str
    langsmith_workspace: str
    langsmith_endpoint: str


@lru_cache(maxsize=1)
def get_platform_config() -> PlatformConfig:
    """Construct and cache the active PlatformConfig instance."""
    standalone_flag = _read_env("STANDALONE_MODE", "LOCAL_MODE", default="false").lower() == "true"

    config = PlatformConfig(
        gcp_project_id=_read_env("GCP_PROJECT_ID", "PROJECT_ID", default="gcp-autointel-prod"),
        gcp_region=_read_env("GCP_REGION", "LOCATION", default="us-central1"),
        docai_region=_read_env("DOCAI_REGION", "GCP_DOC_AI_LOCATION", default="us"),
        docai_processor_id=_read_env("DOCAI_PROCESSOR_ID", "GCP_DOC_AI_PROCESSOR_ID", default=""),
        landing_bucket=_read_env("GCS_LANDING_BUCKET", "GCP_RAW_BUCKET", default="autointel-landing-corpus"),
        curated_bucket=_read_env("GCS_CURATED_BUCKET", "GCP_PROCESSED_BUCKET", default="autointel-curated-corpus"),
        qdrant_endpoint=_read_env("QDRANT_ENDPOINT", "QDRANT_CLUSTER_ENDPOINT", default=""),
        qdrant_api_key=_read_env("QDRANT_API_KEY", default=""),
        qdrant_index_name=_read_env("QDRANT_INDEX_NAME", default="autointel_knowledge_index"),
        groq_api_key=_read_env("GROQ_API_KEY", default=""),
        groq_model_id=_read_env("GROQ_MODEL_ID", default="llama-3.3-70b-versatile"),
        pg_username=_read_env("PG_USERNAME", "DB_USER", default="autointel_svc"),
        pg_password=_read_env("PG_PASSWORD", "DB_PASS", default=""),
        pg_database=_read_env("PG_DATABASE", "DB_NAME", default="autointel_state"),
        pg_instance_connection=_read_env("PG_INSTANCE_CONNECTION", "DB_CONNECTION_NAME", default=""),
        redis_endpoint=_read_env("REDIS_ENDPOINT", "REDIS_HOST", default=""),
        redis_port=int(_read_env("REDIS_PORT", default="6379")),
        standalone_mode=standalone_flag,
        logfire_write_key=_read_env("LOGFIRE_WRITE_KEY", "LOGFIRE_TOKEN", default=""),
        langsmith_enabled=_read_env("LANGSMITH_ENABLED", "LANGSMITH_TRACING", default="true"),
        langsmith_api_key=_read_env("LANGSMITH_KEY", "LANGSMITH_API_KEY", default=""),
        langsmith_workspace=_read_env("LANGSMITH_WORKSPACE", "LANGSMITH_PROJECT", default="gcp-autonomous-intelligence"),
        langsmith_endpoint=_read_env("LANGSMITH_URL", "LANGSMITH_ENDPOINT", default="https://api.smith.langchain.com"),
    )

    # Propagate LangSmith instrumentation variables for LangChain/LangGraph SDKs
    os.environ["LANGCHAIN_TRACING_V2"] = config.langsmith_enabled
    os.environ["LANGCHAIN_API_KEY"] = config.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = config.langsmith_workspace
    os.environ["LANGCHAIN_ENDPOINT"] = config.langsmith_endpoint

    return config
