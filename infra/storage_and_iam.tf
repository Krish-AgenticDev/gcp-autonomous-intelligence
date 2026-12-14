resource "google_storage_bucket" "landing_corpus" {
  name                        = "${var.gcp_project_identifier}-${var.resource_prefix}-landing"
  location                    = var.primary_gcp_region
  uniform_bucket_level_access = true
  force_destroy               = true
}

resource "google_storage_bucket" "curated_corpus" {
  name                        = "${var.gcp_project_identifier}-${var.resource_prefix}-curated"
  location                    = var.primary_gcp_region
  uniform_bucket_level_access = true
  force_destroy               = true
}

resource "google_service_account" "ingest_identity" {
  account_id   = "${var.resource_prefix}-ingest-sa"
  display_name = "Autonomous Intelligence Ingestion Worker Service Account"
}

resource "google_project_iam_member" "ingest_permissions" {
  for_each = toset([
    "roles/storage.objectAdmin",
    "roles/logging.logWriter",
    "roles/aiplatform.user",
    "roles/eventarc.eventReceiver",
    "roles/run.invoker",
    "roles/documentai.apiUser",
  ])
  project = var.gcp_project_identifier
  role    = each.key
  member  = "serviceAccount:${google_service_account.ingest_identity.email}"
}

data "google_storage_project_service_account" "gcs_agent" {
  project = var.gcp_project_identifier
}

resource "google_project_iam_member" "gcs_pubsub_publisher" {
  project = var.gcp_project_identifier
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${data.google_storage_project_service_account.gcs_agent.email_address}"
}

resource "google_project_iam_member" "eventarc_agent" {
  project = var.gcp_project_identifier
  role    = "roles/eventarc.serviceAgent"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-eventarc.iam.gserviceaccount.com"
}
