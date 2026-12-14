# Terraform runtime constraints and Google Cloud provider configuration
# for the GCP Autonomous Cognitive Knowledge Intelligence platform.

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.30"
    }
  }
}

provider "google" {
  project = var.gcp_project_identifier
  region  = var.primary_gcp_region

  default_labels = {
    managed-by = "terraform"
    platform   = "gcp-autonomous-intelligence"
  }
}
