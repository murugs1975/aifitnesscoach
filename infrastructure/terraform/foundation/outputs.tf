# ─────────────────────────────────────────────────────────────
# Foundation outputs — consumed by Layer 2 (services/) via
# data.terraform_remote_state.foundation
# ─────────────────────────────────────────────────────────────

output "project_id" {
  value = var.project_id
}

output "region" {
  value = var.region
}

output "cloud_run_service_account_email" {
  value = google_service_account.cloud_run_services.email
}

output "cloud_functions_service_account_email" {
  value = google_service_account.cloud_functions.email
}

output "cicd_deployer_service_account_email" {
  value = google_service_account.cicd_deployer.email
}

output "artifact_registry_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/services"
}

output "knowledge_base_bucket" {
  value = module.storage.bucket_names["knowledge_base"]
}

output "health_data_imports_bucket" {
  value = module.storage.bucket_names["health_data_imports"]
}

output "voice_audio_bucket" {
  value = module.storage.bucket_names["voice_audio"]
}

output "pubsub_topic_names" {
  value = module.pubsub.topic_names
}

output "database_connection_name" {
  value = google_sql_database_instance.postgres.connection_name
}

output "database_name" {
  value = google_sql_database.fitness_coach.name
}

output "database_user" {
  value = google_sql_user.service_user.name
}

output "database_password_secret" {
  value = google_secret_manager_secret.db_password.secret_id
}

output "ai_fitness_coach_url" {
  value = "https://${var.project_id}-ai-fitness-coach.web.app"
}

output "gemini_api_key_secret" {
  value = google_secret_manager_secret.gemini_api_key.secret_id
}

output "settings_encryption_key_secret" {
  value = google_secret_manager_secret.settings_encryption_key.secret_id
}

output "internal_service_token_secret" {
  value = google_secret_manager_secret.internal_service_token.secret_id
}
