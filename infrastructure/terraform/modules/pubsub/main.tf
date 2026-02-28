# Pub/Sub Module

resource "google_pubsub_topic" "topics" {
  for_each = var.topics

  name    = each.value.name
  project = var.project_id

  message_retention_duration = lookup(each.value, "retention_duration", "604800s") # 7 days default
}

resource "google_pubsub_subscription" "subscriptions" {
  for_each = { for t in flatten([
    for topic_key, topic in var.topics : [
      for sub_key, sub in lookup(topic, "subscriptions", {}) : {
        key       = "${topic_key}-${sub_key}"
        topic     = topic.name
        sub_name  = sub.name
        ack_deadline = lookup(sub, "ack_deadline", 10)
        push_endpoint = lookup(sub, "push_endpoint", null)
      }
    ]
  ]) : t.key => t }

  name    = each.value.sub_name
  topic   = google_pubsub_topic.topics[split("-", each.key)[0]].id
  project = var.project_id

  ack_deadline_seconds = each.value.ack_deadline

  dynamic "push_config" {
    for_each = each.value.push_endpoint != null ? [1] : []
    content {
      push_endpoint = each.value.push_endpoint
    }
  }
}
