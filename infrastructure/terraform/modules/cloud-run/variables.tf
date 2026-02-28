# Cloud Run Module Variables

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
}

variable "service_name" {
  description = "Cloud Run service name"
  type        = string
}

variable "image" {
  description = "Container image URL (only used for initial deploy; CI/CD manages afterwards)"
  type        = string
}

variable "service_account" {
  description = "Service account email"
  type        = string
}

variable "min_instances" {
  description = "Minimum number of instances"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum number of instances"
  type        = number
  default     = 3
}

variable "memory" {
  description = "Memory allocation"
  type        = string
  default     = "256Mi"
}

variable "cpu" {
  description = "CPU allocation"
  type        = string
  default     = "1"
}

variable "timeout" {
  description = "Request timeout in seconds"
  type        = number
  default     = 60
}

variable "concurrency" {
  description = "Max concurrent requests per instance"
  type        = number
  default     = 80
}

variable "container_port" {
  description = "Container port"
  type        = number
  default     = 8080
}

variable "health_check_path" {
  description = "Health check endpoint path"
  type        = string
  default     = "/health"
}

variable "env_vars" {
  description = "Environment variables"
  type        = map(string)
  default     = {}
}

variable "secret_env_vars" {
  description = "Secret environment variables"
  type = map(object({
    secret  = string
    version = string
  }))
  default = {}
}

variable "allow_unauthenticated" {
  description = "Allow unauthenticated access"
  type        = bool
  default     = true
}

variable "cloud_sql_instance" {
  description = "Cloud SQL instance connection name (PROJECT:REGION:INSTANCE). Empty string disables."
  type        = string
  default     = ""
}

variable "startup_probe_failure_threshold" {
  description = "Number of consecutive failures before the startup probe marks the container as failed"
  type        = number
  default     = 3
}

variable "startup_probe_period_seconds" {
  description = "How often (in seconds) to perform the startup probe"
  type        = number
  default     = 10
}
