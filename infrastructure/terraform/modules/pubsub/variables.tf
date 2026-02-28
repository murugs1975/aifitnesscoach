# Pub/Sub Module Variables

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "topics" {
  description = "Map of topic configurations"
  type = map(object({
    name               = string
    retention_duration = optional(string, "604800s")
    subscriptions = optional(map(object({
      name          = string
      ack_deadline  = optional(number, 10)
      push_endpoint = optional(string)
    })), {})
  }))
}
