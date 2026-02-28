# Storage Module

resource "google_storage_bucket" "buckets" {
  for_each = var.buckets

  name          = each.value.name
  project       = var.project_id
  location      = var.region
  storage_class = each.value.storage_class

  uniform_bucket_level_access = true

  versioning {
    enabled = lookup(each.value, "versioning", false)
  }

  dynamic "lifecycle_rule" {
    for_each = each.value.lifecycle_age > 0 ? [1] : []
    content {
      condition {
        age = each.value.lifecycle_age
      }
      action {
        type = "Delete"
      }
    }
  }

  dynamic "cors" {
    for_each = lookup(each.value, "cors", null) != null ? [each.value.cors] : []
    content {
      origin          = cors.value.origin
      method          = cors.value.method
      response_header = lookup(cors.value, "response_header", ["*"])
      max_age_seconds = lookup(cors.value, "max_age_seconds", 3600)
    }
  }
}
