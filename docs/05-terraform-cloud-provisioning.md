# Terraform Cloud Provisioning

All Google Cloud infrastructure is defined declaratively under `infra/`.

## Module Breakdown

| File | Provisioned Resources |
| :--- | :--- |
| `versions.tf` | Terraform >= 1.6 and `hashicorp/google ~> 5.30` provider configuration |
| `platform_input_variables.tf` | Project ID, region, resource prefix, API keys, and Document AI processor ID |
| `network_and_cache.tf` | API enablement, VPC (`autointel-vpc`), Memorystore Redis instance, Artifact Registry repo |
| `storage_and_iam.tf` | Landing/curated GCS buckets, ingestion service account, Pub/Sub & Eventarc IAM bindings |
| `postgres_instance.tf` | Cloud SQL PostgreSQL 15 instance, `autointel_state` database, `autointel_svc` user |
| `compute_services.tf` | Cloud Run v2 services for `autointel-gateway` (VPC + Cloud SQL mounted) and `autointel-portal` |
| `event_ingestion.tf` | Internal Cloud Run v2 `autointel-ingest-worker` and GCS `object.v1.finalized` Eventarc trigger |
| `outputs.tf` | Public URLs for Gateway and Portal, Cloud SQL IP, and Artifact Registry repository name |

## Provisioning Workflow

```bash
cd infra
terraform init
terraform plan -var-file="prod.tfvars"
terraform apply -var-file="prod.tfvars"
```
