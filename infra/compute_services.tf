locals {
  registry_base = "${var.primary_gcp_region}-docker.pkg.dev/${var.gcp_project_identifier}/${google_artifact_registry_repository.container_registry.repository_id}"

  gateway_runtime_env = {
    GCP_PROJECT_ID         = var.gcp_project_identifier
    GCP_REGION             = var.primary_gcp_region
    GCS_LANDING_BUCKET     = google_storage_bucket.landing_corpus.name
    GCS_CURATED_BUCKET     = google_storage_bucket.curated_corpus.name
    GROQ_API_KEY           = var.groq_inference_api_key
    QDRANT_ENDPOINT        = var.qdrant_cluster_url
    QDRANT_API_KEY         = var.qdrant_vector_api_key
    PG_INSTANCE_CONNECTION = google_sql_database_instance.state_pg.connection_name
    PG_USERNAME            = google_sql_user.autointel_user.name
    PG_PASSWORD            = var.postgres_admin_password
    PG_DATABASE            = google_sql_database.autointel_db.name
    REDIS_ENDPOINT         = google_redis_instance.semantic_cache.host
    REDIS_PORT             = "6379"
    STANDALONE_MODE        = "false"
    LOGFIRE_WRITE_KEY      = var.logfire_telemetry_token
    LANGSMITH_ENABLED      = "true"
    LANGSMITH_KEY          = var.langsmith_telemetry_api_key
    LANGSMITH_WORKSPACE    = var.langsmith_workspace_slug
  }

  portal_runtime_env = {
    GATEWAY_BASE_URL  = google_cloud_run_v2_service.gateway_service.uri
    LOGFIRE_WRITE_KEY = var.logfire_telemetry_token
  }
}

resource "google_cloud_run_v2_service" "gateway_service" {
  name     = "${var.resource_prefix}-gateway"
  location = var.primary_gcp_region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    vpc_access {
      network_interfaces {
        network = google_compute_network.autointel_vpc.name
      }
      egress = "PRIVATE_RANGES_ONLY"
    }

    volumes {
      name = "cloudsql-socket"
      cloud_sql_instance {
        instances = [google_sql_database_instance.state_pg.connection_name]
      }
    }

    containers {
      image = "${local.registry_base}/autointel-gateway:latest"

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
        for_each = local.gateway_runtime_env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
}

resource "google_cloud_run_v2_service" "portal_service" {
  name     = "${var.resource_prefix}-portal"
  location = var.primary_gcp_region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    containers {
      image = "${local.registry_base}/autointel-portal:latest"

      ports {
        container_port = 8501
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "2Gi"
        }
      }

      dynamic "env" {
        for_each = local.portal_runtime_env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
}

resource "google_cloud_run_v2_service_iam_member" "gateway_public_access" {
  name     = google_cloud_run_v2_service.gateway_service.name
  location = google_cloud_run_v2_service.gateway_service.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service_iam_member" "portal_public_access" {
  name     = google_cloud_run_v2_service.portal_service.name
  location = google_cloud_run_v2_service.portal_service.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}
