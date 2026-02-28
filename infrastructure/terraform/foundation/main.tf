# =============================================================================
# Layer 1 — Foundation
# =============================================================================
# Provisions shared GCP infrastructure that changes rarely:
#   APIs, service accounts, IAM, Artifact Registry, Cloud SQL (PostgreSQL),
#   Cloud Storage, Pub/Sub topics, BigQuery dataset, Firebase Hosting sites.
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
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

# ─── APIs ────────────────────────────────────────────────────
resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "cloudfunctions.googleapis.com",
    "sqladmin.googleapis.com",
    "storage.googleapis.com",
    "secretmanager.googleapis.com",
    "pubsub.googleapis.com",
    "speech.googleapis.com",
    "texttospeech.googleapis.com",
    "aiplatform.googleapis.com",
    "bigquery.googleapis.com",
    "cloudscheduler.googleapis.com",
    "firebase.googleapis.com",
    "identitytoolkit.googleapis.com",
    "cloudbuild.googleapis.com",
    "artifactregistry.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "cloudtrace.googleapis.com",
    "firebasehosting.googleapis.com",
  ])

  project            = var.project_id
  service            = each.key
  disable_on_destroy = false
}

# ─── Service Accounts ────────────────────────────────────────
resource "google_service_account" "cloud_run_services" {
  account_id   = "cloud-run-services"
  display_name = "Cloud Run Services"
  project      = var.project_id
}

resource "google_service_account" "cloud_functions" {
  account_id   = "cloud-functions"
  display_name = "Cloud Functions"
  project      = var.project_id
}

resource "google_service_account" "cicd_deployer" {
  account_id   = "cicd-deployer"
  display_name = "CI/CD Deployer"
  project      = var.project_id
}

# ─── IAM — Cloud Run SA ─────────────────────────────────────
resource "google_project_iam_member" "cloud_run_roles" {
  for_each = toset([
    "roles/cloudsql.client",
    "roles/storage.objectViewer",
    "roles/storage.objectCreator",
    "roles/pubsub.publisher",
    "roles/secretmanager.secretAccessor",
    "roles/aiplatform.user",
    "roles/logging.logWriter",
    "roles/cloudtrace.agent",
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.cloud_run_services.email}"
}

# ─── IAM — Cloud Functions SA ────────────────────────────────
resource "google_project_iam_member" "cloud_functions_roles" {
  for_each = toset([
    "roles/cloudsql.client",
    "roles/storage.objectAdmin",
    "roles/pubsub.subscriber",
    "roles/bigquery.dataEditor",
    "roles/secretmanager.secretAccessor",
    "roles/logging.logWriter",
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.cloud_functions.email}"
}

# ─── IAM — CI/CD Deployer SA ──────────────────────────────────
resource "google_project_iam_member" "cicd_deployer_roles" {
  for_each = toset([
    "roles/run.admin",
    "roles/cloudfunctions.admin",
    "roles/storage.admin",
    "roles/artifactregistry.writer",
    "roles/iam.serviceAccountUser",
    "roles/firebase.admin",
    "roles/secretmanager.secretAccessor",
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.cicd_deployer.email}"
}

# ─── Artifact Registry ───────────────────────────────────────
resource "google_artifact_registry_repository" "services" {
  location      = var.region
  repository_id = "services"
  description   = "Container images for AI Fitness Coach services"
  format        = "DOCKER"

  depends_on = [google_project_service.apis["artifactregistry.googleapis.com"]]
}

# ─── Cloud SQL — PostgreSQL ──────────────────────────────────
resource "google_sql_database_instance" "postgres" {
  name             = "${var.project_id}-postgres"
  database_version = "POSTGRES_16"
  region           = var.region
  project          = var.project_id

  settings {
    tier              = var.db_tier
    availability_type = "ZONAL"
    disk_size         = 10
    disk_type         = "PD_SSD"
    disk_autoresize   = true

    database_flags {
      name  = "max_connections"
      value = "100"
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      start_time                     = "03:00"
    }

    ip_configuration {
      ipv4_enabled = true
    }

    insights_config {
      query_insights_enabled = true
    }
  }

  deletion_protection = true

  depends_on = [google_project_service.apis["sqladmin.googleapis.com"]]
}

resource "google_sql_database" "fitness_coach" {
  name     = "fitness_coach"
  instance = google_sql_database_instance.postgres.name
  project  = var.project_id
}

resource "google_sql_user" "service_user" {
  name     = "fitness_coach_user"
  instance = google_sql_database_instance.postgres.name
  password = var.db_password
  project  = var.project_id
}

# Store DB password in Secret Manager
resource "google_secret_manager_secret" "db_password" {
  secret_id = "database-password"
  project   = var.project_id

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = var.db_password
}

# Gemini API key for coaching-service LLM integration
resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "gemini-api-key"
  project   = var.project_id

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret_version" "gemini_api_key" {
  secret      = google_secret_manager_secret.gemini_api_key.id
  secret_data = var.gemini_api_key
}

# Encryption key for admin-service platform settings
resource "google_secret_manager_secret" "settings_encryption_key" {
  secret_id = "settings-encryption-key"
  project   = var.project_id

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret_version" "settings_encryption_key" {
  secret      = google_secret_manager_secret.settings_encryption_key.id
  secret_data = var.settings_encryption_key
}

# Shared token for service-to-service authentication
resource "google_secret_manager_secret" "internal_service_token" {
  secret_id = "internal-service-token"
  project   = var.project_id

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret_version" "internal_service_token" {
  secret      = google_secret_manager_secret.internal_service_token.id
  secret_data = var.internal_service_token
}

# ─── Cloud Storage — knowledge-base + health-data-imports + voice-audio ──
module "storage" {
  source = "../modules/storage"

  project_id = var.project_id
  region     = var.region

  buckets = {
    knowledge_base = {
      name          = "${var.project_id}-knowledge-base"
      storage_class = "STANDARD"
      lifecycle_age = 0
    }
    health_data_imports = {
      name          = "${var.project_id}-health-data-imports"
      storage_class = "STANDARD"
      lifecycle_age = 90
    }
    voice_audio = {
      name          = "${var.project_id}-voice-audio"
      storage_class = "STANDARD"
      lifecycle_age = 7
    }
  }

  depends_on = [google_project_service.apis["storage.googleapis.com"]]
}

# ─── Pub/Sub — 5 topics (verified from code) ────────────────
module "pubsub" {
  source = "../modules/pubsub"

  project_id = var.project_id

  topics = {
    notifications = {
      name = "notifications"
    }
    analytics_events = {
      name = "analytics-events"
    }
    coaching_events = {
      name = "coaching-events"
    }
    knowledge_events = {
      name = "knowledge-events"
    }
    admin_events = {
      name = "admin-events"
    }
  }

  depends_on = [google_project_service.apis["pubsub.googleapis.com"]]
}

# ─── BigQuery — fitness_analytics dataset ────────────────────
resource "google_bigquery_dataset" "analytics" {
  dataset_id  = "fitness_analytics"
  description = "Analytics data warehouse for AI Fitness Coach"
  location    = "US"
  project     = var.project_id

  depends_on = [google_project_service.apis["bigquery.googleapis.com"]]
}

# ─── Firebase — Project Link + Hosting ─────────────────────────
resource "google_firebase_project" "default" {
  provider = google-beta
  project  = var.project_id

  depends_on = [google_project_service.apis["firebase.googleapis.com"]]
}

resource "google_firebase_hosting_site" "ai_fitness_coach" {
  provider = google-beta
  project  = var.project_id
  site_id  = "${var.project_id}-ai-fitness-coach"

  depends_on = [google_firebase_project.default]
}
