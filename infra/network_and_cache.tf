locals {
  gcp_service_apis = toset([
    "run.googleapis.com",
    "sqladmin.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "aiplatform.googleapis.com",
    "discoveryengine.googleapis.com",
    "pubsub.googleapis.com",
    "eventarc.googleapis.com",
    "redis.googleapis.com",
    "vpcaccess.googleapis.com",
    "compute.googleapis.com",
    "documentai.googleapis.com",
  ])
}

resource "google_project_service" "enabled_apis" {
  for_each           = local.gcp_service_apis
  service            = each.key
  disable_on_destroy = false
}

data "google_project" "current" {
  project_id = var.gcp_project_identifier
}

resource "google_compute_network" "autointel_vpc" {
  name                    = "${var.resource_prefix}-vpc"
  auto_create_subnetworks = true
  depends_on              = [google_project_service.enabled_apis]
}

resource "google_redis_instance" "semantic_cache" {
  name               = "${var.resource_prefix}-semantic-cache"
  tier               = "BASIC"
  memory_size_gb     = 1
  location_id        = "${var.primary_gcp_region}-a"
  authorized_network = google_compute_network.autointel_vpc.id
  redis_version      = "REDIS_6_X"
  display_name       = "Autonomous Intelligence Semantic Cache"
  depends_on         = [google_project_service.enabled_apis]
}

resource "google_artifact_registry_repository" "container_registry" {
  location      = var.primary_gcp_region
  repository_id = "${var.resource_prefix}-images"
  description   = "Container image registry for GCP Autonomous Intelligence"
  format        = "DOCKER"
  depends_on    = [google_project_service.enabled_apis]
}
