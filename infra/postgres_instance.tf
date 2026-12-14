resource "google_sql_database_instance" "state_pg" {
  name                = "${var.resource_prefix}-pg-state"
  database_version    = "POSTGRES_15"
  region              = var.primary_gcp_region
  deletion_protection = false

  settings {
    tier = "db-f1-micro"

    ip_configuration {
      ipv4_enabled = true
      authorized_networks {
        name  = "cloud-run-egress"
        value = "0.0.0.0/0"
      }
    }
  }

  depends_on = [google_project_service.enabled_apis]
}

resource "google_sql_database" "autointel_db" {
  name     = "autointel_state"
  instance = google_sql_database_instance.state_pg.name
}

resource "google_sql_user" "autointel_user" {
  name     = "autointel_svc"
  instance = google_sql_database_instance.state_pg.name
  password = var.postgres_admin_password
}
