output "gateway_endpoint" {
  description = "Public URL of the GCP Autonomous Intelligence API Gateway Cloud Run service"
  value       = google_cloud_run_v2_service.gateway_service.uri
}

output "portal_endpoint" {
  description = "Public URL of the GCP Autonomous Intelligence Operator Console Cloud Run service"
  value       = google_cloud_run_v2_service.portal_service.uri
}

output "postgres_public_ip" {
  description = "Public IPv4 address of the Cloud SQL PostgreSQL instance"
  value       = google_sql_database_instance.state_pg.public_ip_address
}

output "artifact_registry_repository" {
  description = "Provisioned Artifact Registry repository identifier"
  value       = google_artifact_registry_repository.container_registry.name
}
