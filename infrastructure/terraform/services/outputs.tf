# Service URLs — used by deploy scripts and for reference

output "user_service_url" {
  value = module.user_service.service_url
}

output "health_service_url" {
  value = module.health_service.service_url
}

output "coaching_service_url" {
  value = module.coaching_service.service_url
}

output "chat_service_url" {
  value = module.chat_service.service_url
}

output "voice_service_url" {
  value = module.voice_service.service_url
}

output "ml_prediction_service_url" {
  value = module.ml_prediction_service.service_url
}

output "admin_service_url" {
  value = module.admin_service.service_url
}

output "knowledge_service_url" {
  value = module.knowledge_service.service_url
}

output "rules_service_url" {
  value = module.rules_service.service_url
}

output "api_gateway_url" {
  value = module.api_gateway.service_url
}
