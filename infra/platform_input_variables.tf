variable "gcp_project_identifier" {
  description = "Target Google Cloud project identifier for provisioning"
  type        = string
}

variable "primary_gcp_region" {
  description = "Primary deployment region for Cloud Run, Cloud SQL, and GCS"
  type        = string
  default     = "us-central1"
}

variable "resource_prefix" {
  description = "Naming prefix applied across all provisioned GCP resources"
  type        = string
  default     = "autointel"
}

variable "qdrant_cluster_url" {
  description = "Managed Qdrant Cloud HTTPS cluster endpoint"
  type        = string
}

variable "qdrant_vector_api_key" {
  description = "API authentication credential for Qdrant Cloud"
  type        = string
  sensitive   = true
}

variable "groq_inference_api_key" {
  description = "API key for Groq high-throughput LLM inference"
  type        = string
  sensitive   = true
}

variable "postgres_admin_password" {
  description = "Password for the Cloud SQL PostgreSQL service account"
  type        = string
  sensitive   = true
}

variable "logfire_telemetry_token" {
  description = "Pydantic Logfire ingestion token for OpenTelemetry spans"
  type        = string
  sensitive   = true
}

variable "langsmith_telemetry_api_key" {
  description = "LangSmith tracing authentication key"
  type        = string
  sensitive   = true
}

variable "langsmith_workspace_slug" {
  description = "LangSmith workspace identifier"
  type        = string
  default     = "gcp-autonomous-intelligence"
}

variable "document_ai_processor_id" {
  description = "Google Cloud Document AI OCR processor identifier"
  type        = string
}
