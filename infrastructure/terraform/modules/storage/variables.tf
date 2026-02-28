# Storage Module Variables

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
}

variable "buckets" {
  description = "Map of bucket configurations"
  type = map(object({
    name          = string
    storage_class = string
    lifecycle_age = number
    versioning    = optional(bool, false)
    cors = optional(object({
      origin          = list(string)
      method          = list(string)
      response_header = optional(list(string), ["*"])
      max_age_seconds = optional(number, 3600)
    }))
  }))
}
