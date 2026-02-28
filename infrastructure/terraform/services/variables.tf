variable "project_id" {
  description = "GCP Project ID (must match foundation)"
  type        = string
}

variable "region" {
  description = "GCP region (must match foundation)"
  type        = string
  default     = "us-central1"
}

variable "image_tag" {
  description = "Docker image tag for initial Cloud Run deployment. After first deploy, CI/CD manages images via gcloud (Terraform ignores image changes)."
  type        = string
  default     = "latest"
}
