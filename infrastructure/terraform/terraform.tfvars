###############################################################################
# AI Fitness Coach — Terraform Variables
###############################################################################

# ── GCP Project ──────────────────────────────────────────────────────────────
project_id = "ai-fitness-coach-prod"
region     = "us-central1"

# ── Monitoring (optional) ────────────────────────────────────────────────────
alert_email = ""

# ── Cloud SQL ────────────────────────────────────────────────────────────────
db_tier     = "db-f1-micro"
db_password = "6527b14bf54ba82e16339db3cc50ebc4"

# ── Secrets (stored in Secret Manager, injected into Cloud Run) ──────────────

# Gemini API key — placeholder, update when ready
gemini_api_key = "PLACEHOLDER-update-before-deploying-coaching-service"

# Encryption key for admin-service platform settings at rest
settings_encryption_key = "0wnWfHocOh7KNvxj7L36H/apdGODL+VeQdjLjs8nZwc="

# Shared token for service-to-service authentication
internal_service_token = "a9e748544712245fd742a920b08a8e8db2135319a9eccfbc44b7b332388cf300"
