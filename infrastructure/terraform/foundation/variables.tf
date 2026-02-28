variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP region for all resources"
  type        = string
  default     = "us-central1"
}

variable "alert_email" {
  description = "Email for monitoring alerts (optional)"
  type        = string
  default     = ""
}

variable "db_tier" {
  description = "Cloud SQL machine tier"
  type        = string
  default     = "db-f1-micro"
}

variable "db_password" {
  description = "Password for the Cloud SQL service user"
  type        = string
  sensitive   = true
}

variable "gemini_api_key" {
  description = "Gemini API key for the coaching-service LLM integration"
  type        = string
  sensitive   = true
}

variable "settings_encryption_key" {
  description = "Base64-encoded encryption key for admin-service platform settings (generate with: openssl rand -base64 32)"
  type        = string
  sensitive   = true
}

variable "internal_service_token" {
  description = "Shared token for service-to-service authentication (generate with: openssl rand -hex 32)"
  type        = string
  sensitive   = true
}
