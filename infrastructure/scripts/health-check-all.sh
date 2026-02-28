#!/bin/bash
# =============================================================================
# Health Check - All AI Fitness Coach Services
# =============================================================================
# Checks the health of all 8 Cloud Run services and reports pass/fail status.
#
# Usage:
#   ./health-check-all.sh staging
#   ./health-check-all.sh production
#   GCP_PROJECT_ID=my-project ./health-check-all.sh staging
# =============================================================================

# Do NOT use set -e here; we want to check all services even if one fails
# and return a proper exit code at the end.

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

ENVIRONMENT="${1:-staging}"
HEALTH_TIMEOUT="${HEALTH_CHECK_TIMEOUT:-10}"

# Determine project ID (support direct env var, or per-environment defaults)
case "$ENVIRONMENT" in
    staging)
        PROJECT_ID="${GCP_PROJECT_ID:-${GCP_PROJECT_ID_STAGING:-ai-fitness-coach-staging}}"
        ;;
    production)
        PROJECT_ID="${GCP_PROJECT_ID:-${GCP_PROJECT_ID_PRODUCTION:-ai-fitness-coach-prod}}"
        ;;
    *)
        echo -e "${RED}Usage: $0 [staging|production]${NC}"
        echo "  Set GCP_PROJECT_ID env var to override the default project."
        exit 1
        ;;
esac

REGION="${GCP_REGION:-us-central1}"

echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  Health Check - ${ENVIRONMENT}${NC}"
echo -e "${GREEN}============================================${NC}"
echo -e "${BLUE}Project:${NC}  ${PROJECT_ID}"
echo -e "${BLUE}Region:${NC}   ${REGION}"
echo -e "${BLUE}Timeout:${NC}  ${HEALTH_TIMEOUT}s per service"
echo ""

# Pre-flight: check gcloud
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}[ERROR] gcloud CLI is not installed${NC}"
    exit 1
fi

# Pre-flight: check curl
if ! command -v curl &> /dev/null; then
    echo -e "${RED}[ERROR] curl is not installed${NC}"
    exit 1
fi

# All 8 services in the platform
SERVICES=(
    "user-service"
    "health-service"
    "ml-prediction-service"
    "knowledge-service"
    "coaching-service"
    "chat-service"
    "voice-service"
    "admin-service"
)

TOTAL=${#SERVICES[@]}
HEALTHY_COUNT=0
UNHEALTHY_COUNT=0
NOT_DEPLOYED_COUNT=0
ALL_HEALTHY=true

# Print table header
printf "  ${BLUE}%-25s %-10s %-8s %-45s${NC}\n" "SERVICE" "STATUS" "HTTP" "URL"
printf "  %-25s %-10s %-8s %-45s\n" "-------------------------" "----------" "--------" "---------------------------------------------"

for service in "${SERVICES[@]}"; do
    # Get service URL from Cloud Run
    URL=$(gcloud run services describe "$service" \
        --region="$REGION" \
        --project="$PROJECT_ID" \
        --format='value(status.url)' 2>/dev/null || echo "")

    if [ -z "$URL" ]; then
        printf "  ${RED}%-25s %-10s %-8s %-45s${NC}\n" "$service" "MISSING" "---" "NOT DEPLOYED"
        ALL_HEALTHY=false
        NOT_DEPLOYED_COUNT=$((NOT_DEPLOYED_COUNT + 1))
        continue
    fi

    # Check health endpoint with timeout
    HTTP_CODE=$(curl -s -o /tmp/health_response_$$ -w "%{http_code}" \
        "${URL}/health" \
        --max-time "$HEALTH_TIMEOUT" \
        --connect-timeout 5 \
        2>/dev/null || echo "000")

    if [ "$HTTP_CODE" == "200" ]; then
        # Try to parse the health response for status details
        HEALTH_STATUS="healthy"
        if command -v jq &> /dev/null && [ -f /tmp/health_response_$$ ]; then
            PARSED=$(jq -r '.status // "healthy"' /tmp/health_response_$$ 2>/dev/null || echo "healthy")
            HEALTH_STATUS="$PARSED"
        fi
        printf "  ${GREEN}%-25s %-10s %-8s %-45s${NC}\n" "$service" "$HEALTH_STATUS" "$HTTP_CODE" "$URL"
        HEALTHY_COUNT=$((HEALTHY_COUNT + 1))
    elif [ "$HTTP_CODE" == "000" ]; then
        printf "  ${RED}%-25s %-10s %-8s %-45s${NC}\n" "$service" "TIMEOUT" "$HTTP_CODE" "$URL"
        ALL_HEALTHY=false
        UNHEALTHY_COUNT=$((UNHEALTHY_COUNT + 1))
    else
        printf "  ${RED}%-25s %-10s %-8s %-45s${NC}\n" "$service" "UNHEALTHY" "$HTTP_CODE" "$URL"
        ALL_HEALTHY=false
        UNHEALTHY_COUNT=$((UNHEALTHY_COUNT + 1))
    fi

    # Clean up temp file
    rm -f /tmp/health_response_$$
done

# Summary
echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "  ${GREEN}Healthy:${NC}       ${HEALTHY_COUNT}/${TOTAL}"
if [ "$UNHEALTHY_COUNT" -gt 0 ]; then
    echo -e "  ${RED}Unhealthy:${NC}     ${UNHEALTHY_COUNT}/${TOTAL}"
fi
if [ "$NOT_DEPLOYED_COUNT" -gt 0 ]; then
    echo -e "  ${YELLOW}Not Deployed:${NC}  ${NOT_DEPLOYED_COUNT}/${TOTAL}"
fi
echo -e "${GREEN}============================================${NC}"

if [ "$ALL_HEALTHY" = true ]; then
    echo -e "\n  ${GREEN}All ${TOTAL} services are healthy!${NC}\n"
    exit 0
else
    echo -e "\n  ${RED}${UNHEALTHY_COUNT} unhealthy, ${NOT_DEPLOYED_COUNT} not deployed out of ${TOTAL} services.${NC}\n"
    exit 1
fi
