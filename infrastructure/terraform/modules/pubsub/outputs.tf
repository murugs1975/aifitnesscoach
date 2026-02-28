# Pub/Sub Module Outputs

output "topic_names" {
  description = "Map of topic names"
  value       = { for k, v in google_pubsub_topic.topics : k => v.name }
}

output "topic_ids" {
  description = "Map of topic IDs"
  value       = { for k, v in google_pubsub_topic.topics : k => v.id }
}
