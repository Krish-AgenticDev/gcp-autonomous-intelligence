locals {
  ingest_worker_env = {
    GCP_PROJECT_ID         = var.gcp_project_identifier
    GCP_REGION             = var.primary_gcp_region
    GCS_LANDING_BUCKET     = google_storage_bucket.landing_corpus.name
    GCS_CURATED_BUCKET     = google_storage_bucket.curated_corpus.name
    QDRANT_ENDPOINT        = var.qdrant_cluster_url
    QDRANT_API_KEY         = var.qdrant_vector_api_key
    PG_INSTANCE_CONNECTION = google_sql_database_instance.state_pg.connection_name
    DOCAI_PROCESSOR_ID     = var.document_ai_processor_id
    DOCAI_REGION           = "us"
    LOGFIRE_WRITE_KEY      = var.logfire_telemetry_token
    LANGSMITH_ENABLED      = "true"
    LANGSMITH_KEY          = var.langsmith_telemetry_api_key
    LANGSMITH_WORKSPACE    = var.langsmith_workspace_slug
  }
}

resource "google_cloud_run_v2_service" "ingest_worker_service" {
  name     = "${var.resource_prefix}-ingest-worker"
  location = var.primary_gcp_region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"

  template {
    service_account = google_service_account.ingest_identity.email

    volumes {
      name = "cloudsql-socket"
      cloud_sql_instance {
        instances = [google_sql_database_instance.state_pg.connection_name]
      }
    }

    containers {
      image = "${local.registry_base}/autointel-ingest:latest"

      volume_mounts {
        name       = "cloudsql-socket"
        mount_path = "/cloudsql"
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "2Gi"
        }
      }

      dynamic "env" {
        for_each = local.ingest_worker_env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
}

resource "google_eventarc_trigger" "landing_bucket_trigger" {
  name     = "${var.resource_prefix}-landing-trigger"
  location = var.primary_gcp_region

  matching_criteria {
    attribute = "type"
    value     = "google.cloud.storage.object.v1.finalized"
  }

  matching_criteria {
    attribute = "bucket"
    value     = google_storage_bucket.landing_corpus.name
  }

  destination {
    cloud_run_service {
      service = google_cloud_run_v2_service.ingest_worker_service.name
      region  = var.primary_gcp_region
    }
  }

  service_account = google_service_account.ingest_identity.email

  depends_on = [
    google_project_iam_member.ingest_permissions,
    google_project_iam_member.gcs_pubsub_publisher,
    google_project_iam_member.eventarc_agent,
  ]
}
