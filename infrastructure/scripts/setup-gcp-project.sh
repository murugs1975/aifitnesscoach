#!/bin/bash
# GCP Project Setup Script
# This script sets up a new GCP project for AI Fitness Coach

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Track what was created for summary
CREATED_ITEMS=()

log_success() {
    echo -e "${GREEN}[OK]${NC} $1"
    CREATED_ITEMS+=("$1")
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}AI Fitness Coach - GCP Project Setup${NC}"
echo -e "${GREEN}========================================${NC}"

# -------------------------------------------------------
# Pre-flight checks
# -------------------------------------------------------

# Check that gcloud is installed
echo -e "\n${BLUE}Running pre-flight checks...${NC}"
if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI is not installed. Install it from https://cloud.google.com/sdk/docs/install"
    exit 1
fi
log_success "gcloud CLI is installed"

# Check that gcloud is authenticated
ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null || true)
if [ -z "$ACTIVE_ACCOUNT" ]; then
    log_error "gcloud is not authenticated. Run 'gcloud auth login' first."
    exit 1
fi
log_success "gcloud authenticated as ${ACTIVE_ACCOUNT}"

# Check that required tools are available
for tool in gsutil bq jq curl; do
    if command -v $tool &> /dev/null; then
        log_success "$tool is available"
    else
        log_warn "$tool is not installed (some steps may be skipped)"
    fi
done

# Check if required environment variables are set
if [ -z "$GCP_PROJECT_ID" ]; then
    log_error "GCP_PROJECT_ID environment variable is not set"
    echo "Usage: GCP_PROJECT_ID=your-project-id ./setup-gcp-project.sh"
    exit 1
fi

PROJECT_ID=$GCP_PROJECT_ID
REGION=${GCP_REGION:-us-central1}

echo ""
log_info "Project ID: ${PROJECT_ID}"
log_info "Region: ${REGION}"

# Set the project
echo -e "\n${GREEN}Setting active project...${NC}"
if ! gcloud config set project "$PROJECT_ID" 2>/dev/null; then
    log_error "Failed to set project. Make sure project '${PROJECT_ID}' exists."
    exit 1
fi
log_success "Active project set to ${PROJECT_ID}"

# -------------------------------------------------------
# Check that billing is enabled
# -------------------------------------------------------
echo -e "\n${GREEN}Checking billing status...${NC}"
BILLING_ENABLED=$(gcloud billing projects describe "$PROJECT_ID" --format="value(billingEnabled)" 2>/dev/null || echo "false")
if [ "$BILLING_ENABLED" != "True" ] && [ "$BILLING_ENABLED" != "true" ]; then
    log_error "Billing is not enabled for project '${PROJECT_ID}'."
    echo "  Enable billing at: https://console.cloud.google.com/billing/linkedaccount?project=${PROJECT_ID}"
    echo "  Or run: gcloud billing projects link ${PROJECT_ID} --billing-account=YOUR_BILLING_ACCOUNT_ID"
    exit 1
fi
log_success "Billing is enabled for project ${PROJECT_ID}"

# -------------------------------------------------------
# Enable required APIs
# -------------------------------------------------------
echo -e "\n${GREEN}Enabling required APIs...${NC}"
APIS=(
    "run.googleapis.com"
    "cloudfunctions.googleapis.com"
    "firestore.googleapis.com"
    "storage.googleapis.com"
    "secretmanager.googleapis.com"
    "pubsub.googleapis.com"
    "speech.googleapis.com"
    "texttospeech.googleapis.com"
    "aiplatform.googleapis.com"
    "bigquery.googleapis.com"
    "cloudscheduler.googleapis.com"
    "firebase.googleapis.com"
    "identitytoolkit.googleapis.com"
    "cloudbuild.googleapis.com"
    "artifactregistry.googleapis.com"
    "logging.googleapis.com"
    "monitoring.googleapis.com"
    "cloudtrace.googleapis.com"
)

for api in "${APIS[@]}"; do
    echo "  Enabling $api..."
    if gcloud services enable "$api" --project="$PROJECT_ID" 2>/dev/null; then
        log_success "Enabled $api"
    else
        log_warn "Failed to enable $api (may require billing or permissions)"
    fi
done

# -------------------------------------------------------
# Create Artifact Registry repository
# -------------------------------------------------------
echo -e "\n${GREEN}Creating Artifact Registry repository...${NC}"
if gcloud artifacts repositories describe services \
    --location="$REGION" \
    --project="$PROJECT_ID" &>/dev/null; then
    log_info "Artifact Registry repository 'services' already exists"
else
    if gcloud artifacts repositories create services \
        --repository-format=docker \
        --location="$REGION" \
        --description="AI Fitness Coach services" \
        --project="$PROJECT_ID" 2>/dev/null; then
        log_success "Created Artifact Registry repository 'services' in ${REGION}"
    else
        log_warn "Failed to create Artifact Registry repository (may already exist)"
    fi
fi

# -------------------------------------------------------
# Create Terraform state bucket
# -------------------------------------------------------
echo -e "\n${GREEN}Creating Terraform state bucket...${NC}"
TF_STATE_BUCKET="${PROJECT_ID}-terraform-state"
if gsutil ls -b "gs://${TF_STATE_BUCKET}" &>/dev/null; then
    log_info "Terraform state bucket '${TF_STATE_BUCKET}' already exists"
else
    if gsutil mb -p "$PROJECT_ID" -l "$REGION" -b on "gs://${TF_STATE_BUCKET}" 2>/dev/null; then
        # Enable versioning for state safety
        gsutil versioning set on "gs://${TF_STATE_BUCKET}" 2>/dev/null || true
        log_success "Created Terraform state bucket 'gs://${TF_STATE_BUCKET}' with versioning"
    else
        log_warn "Failed to create Terraform state bucket (may already exist)"
    fi
fi

# -------------------------------------------------------
# Create Firestore database
# -------------------------------------------------------
echo -e "\n${GREEN}Initializing Firestore...${NC}"
if gcloud firestore databases describe --project="$PROJECT_ID" &>/dev/null; then
    log_info "Firestore database already exists"
else
    if gcloud firestore databases create --location="$REGION" --project="$PROJECT_ID" 2>/dev/null; then
        log_success "Created Firestore database in ${REGION}"
    else
        log_warn "Failed to create Firestore database (may already be initialized)"
    fi
fi

# -------------------------------------------------------
# Create service accounts
# -------------------------------------------------------
echo -e "\n${GREEN}Creating service accounts...${NC}"

create_service_account() {
    local name=$1
    local display_name=$2
    if gcloud iam service-accounts describe "${name}@${PROJECT_ID}.iam.gserviceaccount.com" \
        --project="$PROJECT_ID" &>/dev/null; then
        log_info "Service account '${name}' already exists"
    else
        if gcloud iam service-accounts create "$name" \
            --display-name="$display_name" \
            --project="$PROJECT_ID" 2>/dev/null; then
            log_success "Created service account '${name}'"
        else
            log_warn "Failed to create service account '${name}' (may already exist)"
        fi
    fi
}

create_service_account "cloud-run-services" "Cloud Run Services"
create_service_account "cloud-functions" "Cloud Functions"
create_service_account "cicd-deployer" "CI/CD Deployer"
create_service_account "firebase-admin" "Firebase Admin"

# -------------------------------------------------------
# Grant IAM roles
# -------------------------------------------------------
echo -e "\n${GREEN}Granting IAM roles...${NC}"

grant_roles() {
    local sa=$1
    shift
    local roles=("$@")
    for role in "${roles[@]}"; do
        echo "  Granting $role to $sa..."
        if gcloud projects add-iam-policy-binding "$PROJECT_ID" \
            --member="serviceAccount:${sa}@${PROJECT_ID}.iam.gserviceaccount.com" \
            --role="$role" \
            --quiet 2>/dev/null; then
            log_success "Granted $role to $sa"
        else
            log_warn "Failed to grant $role to $sa"
        fi
    done
}

# Cloud Run services roles
grant_roles "cloud-run-services" \
    "roles/datastore.user" \
    "roles/storage.objectViewer" \
    "roles/storage.objectCreator" \
    "roles/pubsub.publisher" \
    "roles/secretmanager.secretAccessor" \
    "roles/aiplatform.user" \
    "roles/logging.logWriter" \
    "roles/cloudtrace.agent"

# Cloud Functions roles
grant_roles "cloud-functions" \
    "roles/datastore.user" \
    "roles/storage.objectAdmin" \
    "roles/pubsub.subscriber" \
    "roles/bigquery.dataEditor" \
    "roles/secretmanager.secretAccessor" \
    "roles/logging.logWriter"

# CI/CD deployer roles
grant_roles "cicd-deployer" \
    "roles/run.admin" \
    "roles/cloudfunctions.admin" \
    "roles/storage.admin" \
    "roles/artifactregistry.writer" \
    "roles/iam.serviceAccountUser" \
    "roles/firebase.admin" \
    "roles/secretmanager.secretAccessor"

# -------------------------------------------------------
# Create Pub/Sub topics
# -------------------------------------------------------
echo -e "\n${GREEN}Creating Pub/Sub topics...${NC}"
for topic in "notifications" "analytics-events" "health-sync-events"; do
    if gcloud pubsub topics describe "$topic" --project="$PROJECT_ID" &>/dev/null; then
        log_info "Pub/Sub topic '${topic}' already exists"
    else
        if gcloud pubsub topics create "$topic" --project="$PROJECT_ID" 2>/dev/null; then
            log_success "Created Pub/Sub topic '${topic}'"
        else
            log_warn "Failed to create Pub/Sub topic '${topic}'"
        fi
    fi
done

# -------------------------------------------------------
# Create Cloud Storage buckets
# -------------------------------------------------------
echo -e "\n${GREEN}Creating Cloud Storage buckets...${NC}"
for bucket in "media" "exports" "knowledge-base"; do
    BUCKET_NAME="${PROJECT_ID}-${bucket}"
    if gsutil ls -b "gs://${BUCKET_NAME}" &>/dev/null; then
        log_info "Bucket '${BUCKET_NAME}' already exists"
    else
        if gsutil mb -p "$PROJECT_ID" -l "$REGION" "gs://${BUCKET_NAME}" 2>/dev/null; then
            log_success "Created bucket 'gs://${BUCKET_NAME}'"
        else
            log_warn "Failed to create bucket '${BUCKET_NAME}'"
        fi
    fi
done

# -------------------------------------------------------
# Create BigQuery dataset
# -------------------------------------------------------
echo -e "\n${GREEN}Creating BigQuery dataset...${NC}"
if bq show --dataset "${PROJECT_ID}:analytics" &>/dev/null; then
    log_info "BigQuery dataset 'analytics' already exists"
else
    if bq mk --dataset --location=US "${PROJECT_ID}:analytics" 2>/dev/null; then
        log_success "Created BigQuery dataset 'analytics'"
    else
        log_warn "Failed to create BigQuery dataset 'analytics'"
    fi
fi

# -------------------------------------------------------
# Summary
# -------------------------------------------------------
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  GCP Project Setup Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${BLUE}Project:${NC}  ${PROJECT_ID}"
echo -e "${BLUE}Region:${NC}   ${REGION}"
echo -e "${BLUE}Account:${NC}  ${ACTIVE_ACCOUNT}"
echo ""
echo -e "${GREEN}Resources created/verified:${NC}"
echo -e "  APIs enabled:                ${#APIS[@]} services"
echo -e "  Artifact Registry:           ${REGION}-docker.pkg.dev/${PROJECT_ID}/services"
echo -e "  Terraform state bucket:      gs://${PROJECT_ID}-terraform-state"
echo -e "  Firestore database:          ${REGION}"
echo -e "  Service accounts:            cloud-run-services, cloud-functions, cicd-deployer, firebase-admin"
echo -e "  Pub/Sub topics:              notifications, analytics-events, health-sync-events"
echo -e "  Storage buckets:             ${PROJECT_ID}-media, ${PROJECT_ID}-exports, ${PROJECT_ID}-knowledge-base"
echo -e "  BigQuery dataset:            analytics"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "  1. Initialize Firebase:       firebase init"
echo "  2. Create secrets:            gcloud secrets create <name> --data-file=<file>"
echo "  3. Configure OAuth:           Set up Fitbit/Google Fit credentials"
echo "  4. Run Terraform:             cd infrastructure/terraform && terraform init && terraform apply"
echo "  5. Deploy services:           ./infrastructure/scripts/deploy-all.sh staging"
echo ""
