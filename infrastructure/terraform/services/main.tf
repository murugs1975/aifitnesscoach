# =============================================================================
# Layer 2 — Services
# =============================================================================
# Deploys all 10 Cloud Run services (9 backend + API gateway) with PostgreSQL
# connectivity via Cloud SQL.
# Reads shared infrastructure details from Layer 1 (foundation) via remote state.
#
# Image management is decoupled: Terraform sets the initial image, then
# lifecycle { ignore_changes } lets CI/CD update images via gcloud run deploy
# without causing Terraform drift.
#
# Usage:
#   terraform init -backend-config="bucket=<PROJECT_ID>-terraform-state"
#   terraform plan  -var-file="../terraform.tfvars"
#   terraform apply -var-file="../terraform.tfvars"
# =============================================================================

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ─── Read Foundation outputs ─────────────────────────────────
data "terraform_remote_state" "foundation" {
  backend = "gcs"
  config = {
    bucket = "${var.project_id}-terraform-state"
    prefix = "terraform/foundation"
  }
}

locals {
  fdn                = data.terraform_remote_state.foundation.outputs
  service_account    = local.fdn.cloud_run_service_account_email
  registry           = local.fdn.artifact_registry_url
  db_connection_name = local.fdn.database_connection_name
  db_name            = local.fdn.database_name
  db_user            = local.fdn.database_user
  db_password_secret = local.fdn.database_password_secret

  # New secret references from foundation
  gemini_api_key_secret          = local.fdn.gemini_api_key_secret
  settings_encryption_key_secret = local.fdn.settings_encryption_key_secret
  internal_service_token_secret  = local.fdn.internal_service_token_secret

  # Cloud SQL unix socket DATABASE_URL for all services
  database_url = "postgresql+asyncpg://${local.db_user}@/${local.db_name}?host=/cloudsql/${local.db_connection_name}"

  # Cloud Storage buckets
  voice_audio_bucket = local.fdn.voice_audio_bucket

  # CORS origins: web app URL
  cors_origins = "https://${var.project_id}.web.app"
}

# =============================================================================
# Phase 1 — No inter-service dependencies
# =============================================================================

# ─── user-service ────────────────────────────────────────────
module "user_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "user-service"
  image              = "${local.registry}/user-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 3
  memory        = "256Mi"
  cpu           = "1"
  timeout       = 60
  concurrency   = 80

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    ENVIRONMENT         = "production"
    CORS_ORIGINS        = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
  }
}

# ─── health-service ──────────────────────────────────────────
module "health_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "health-service"
  image              = "${local.registry}/health-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name
  health_check_path  = "/health/ping"

  min_instances = 1
  max_instances = 3
  memory        = "512Mi"
  cpu           = "1"
  timeout       = 120
  concurrency   = 50

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    ENVIRONMENT         = "production"
    CORS_ORIGINS        = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
  }
}

# ─── ml-prediction-service ───────────────────────────────────
module "ml_prediction_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "ml-prediction-service"
  image              = "${local.registry}/ml-prediction-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 2
  memory        = "4Gi"
  cpu           = "2"
  timeout       = 300
  concurrency   = 20

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    MODEL_PATH          = "/app/models"
    ML_INFERENCE_MODE   = "hybrid"
    ML_ARTIFACT_PATH    = "/app/models/ai_coach_mvp_models.joblib"
    ENVIRONMENT         = "production"
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
  }
}

# ─── knowledge-service ───────────────────────────────────────
module "knowledge_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "knowledge-service"
  image              = "${local.registry}/knowledge-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 3
  memory        = "1Gi"
  cpu           = "2"
  timeout       = 180
  concurrency   = 30

  # Vertex AI model loading can take >35s on cold start
  startup_probe_failure_threshold = 10
  startup_probe_period_seconds    = 15

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    GCS_BUCKET          = local.fdn.knowledge_base_bucket
    VERTEX_AI_LOCATION  = var.region
    PUBSUB_TOPIC        = "knowledge-events"
    EMBEDDING_PROVIDER  = "vertex"
    ENVIRONMENT         = "production"
    CORS_ORIGINS        = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
  }
}

# ─── rules-service ──────────────────────────────────────────
module "rules_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "rules-service"
  image              = "${local.registry}/rules-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 3
  memory        = "256Mi"
  cpu           = "1"
  timeout       = 60
  concurrency   = 80

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    ENVIRONMENT         = "production"
    CORS_ORIGINS        = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
    INTERNAL_SERVICE_TOKEN = {
      secret  = local.internal_service_token_secret
      version = "latest"
    }
  }
}

# =============================================================================
# Phase 2 — Depends on Phase 1 service URLs
# =============================================================================

# ─── coaching-service (AI Orchestrator) ──────────────────────
module "coaching_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "coaching-service"
  image              = "${local.registry}/coaching-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 5
  memory        = "1Gi"
  cpu           = "2"
  timeout       = 300
  concurrency   = 40

  env_vars = {
    GCP_PROJECT_ID            = var.project_id
    FIREBASE_PROJECT_ID       = var.project_id
    DATABASE_URL              = local.database_url
    ML_PREDICTION_SERVICE_URL = module.ml_prediction_service.service_url
    KNOWLEDGE_SERVICE_URL     = module.knowledge_service.service_url
    RULES_SERVICE_URL         = module.rules_service.service_url
    ADMIN_SERVICE_URL         = module.admin_service.service_url
    LLM_PROVIDER              = "gemini"
    GEMINI_MODEL              = "gemini-1.5-flash"
    ENVIRONMENT               = "production"
    CORS_ORIGINS              = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
    GEMINI_API_KEY = {
      secret  = local.gemini_api_key_secret
      version = "latest"
    }
    INTERNAL_SERVICE_TOKEN = {
      secret  = local.internal_service_token_secret
      version = "latest"
    }
  }
}

# ─── admin-service ───────────────────────────────────────────
module "admin_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "admin-service"
  image              = "${local.registry}/admin-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name
  health_check_path  = "/admin/system/health"

  min_instances = 1
  max_instances = 2
  memory        = "512Mi"
  cpu           = "1"
  timeout       = 60
  concurrency   = 80

  env_vars = {
    GCP_PROJECT_ID            = var.project_id
    FIREBASE_PROJECT_ID       = var.project_id
    DATABASE_URL              = local.database_url
    KNOWLEDGE_SERVICE_URL     = module.knowledge_service.service_url
    USER_SERVICE_URL          = module.user_service.service_url
    RULES_SERVICE_URL         = module.rules_service.service_url
    HEALTH_SERVICE_URL        = module.health_service.service_url
    COACHING_SERVICE_URL      = module.coaching_service.service_url
    CHAT_SERVICE_URL          = module.chat_service.service_url
    VOICE_SERVICE_URL         = module.voice_service.service_url
    ML_PREDICTION_SERVICE_URL = module.ml_prediction_service.service_url
    ADMIN_SERVICE_URL         = "https://admin-service-yjrdr7yzwa-uc.a.run.app"
    ENVIRONMENT               = "production"
    CORS_ORIGINS              = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
    SETTINGS_ENCRYPTION_KEY = {
      secret  = local.settings_encryption_key_secret
      version = "latest"
    }
    INTERNAL_SERVICE_TOKEN = {
      secret  = local.internal_service_token_secret
      version = "latest"
    }
  }
}

# =============================================================================
# Phase 3 — Depends on Phase 2
# =============================================================================

# ─── chat-service ────────────────────────────────────────────
module "chat_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "chat-service"
  image              = "${local.registry}/chat-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 3
  memory        = "512Mi"
  cpu           = "1"
  timeout       = 300
  concurrency   = 20

  env_vars = {
    GCP_PROJECT_ID       = var.project_id
    FIREBASE_PROJECT_ID  = var.project_id
    DATABASE_URL         = local.database_url
    COACHING_SERVICE_URL = module.coaching_service.service_url
    ENVIRONMENT          = "production"
    CORS_ORIGINS         = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
    INTERNAL_SERVICE_TOKEN = {
      secret  = local.internal_service_token_secret
      version = "latest"
    }
  }
}

# =============================================================================
# Phase 4 — Depends on Phase 3
# =============================================================================

# ─── voice-service ───────────────────────────────────────────
module "voice_service" {
  source = "../modules/cloud-run"

  project_id         = var.project_id
  region             = var.region
  service_name       = "voice-service"
  image              = "${local.registry}/voice-service:${var.image_tag}"
  service_account    = local.service_account
  cloud_sql_instance = local.db_connection_name

  min_instances = 1
  max_instances = 2
  memory        = "512Mi"
  cpu           = "1"
  timeout       = 60
  concurrency   = 30

  env_vars = {
    GCP_PROJECT_ID      = var.project_id
    FIREBASE_PROJECT_ID = var.project_id
    DATABASE_URL        = local.database_url
    CHAT_SERVICE_URL    = module.chat_service.service_url
    ADMIN_SERVICE_URL   = module.admin_service.service_url
    GCS_BUCKET          = local.voice_audio_bucket
    ENVIRONMENT         = "production"
    CORS_ORIGINS        = local.cors_origins
  }

  secret_env_vars = {
    DATABASE_PASSWORD = {
      secret  = local.db_password_secret
      version = "latest"
    }
    INTERNAL_SERVICE_TOKEN = {
      secret  = local.internal_service_token_secret
      version = "latest"
    }
  }
}

# =============================================================================
# Phase 5 — API Gateway (depends on all services)
# =============================================================================

# ─── api-gateway (nginx reverse proxy) ───────────────────────
module "api_gateway" {
  source = "../modules/cloud-run"

  project_id      = var.project_id
  region          = var.region
  service_name    = "api-gateway"
  image           = "${local.registry}/api-gateway:${var.image_tag}"
  service_account = local.service_account

  min_instances = 1
  max_instances = 5
  memory        = "128Mi"
  cpu           = "1"
  timeout       = 300
  concurrency   = 200

  env_vars = {
    USER_SERVICE_URL          = module.user_service.service_url
    HEALTH_SERVICE_URL        = module.health_service.service_url
    COACHING_SERVICE_URL      = module.coaching_service.service_url
    CHAT_SERVICE_URL          = module.chat_service.service_url
    VOICE_SERVICE_URL         = module.voice_service.service_url
    ML_PREDICTION_SERVICE_URL = module.ml_prediction_service.service_url
    ADMIN_SERVICE_URL         = module.admin_service.service_url
    KNOWLEDGE_SERVICE_URL     = module.knowledge_service.service_url
    RULES_SERVICE_URL         = module.rules_service.service_url
    CORS_ORIGINS              = local.cors_origins
  }
}
