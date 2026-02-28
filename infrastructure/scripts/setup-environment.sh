#!/bin/bash
# =============================================================================
# AI Fitness Coach - Environment Setup Script
# =============================================================================
# Comprehensive setup script for new environments. Runs database seeding,
# inserts rules and AI prompt templates, and optionally downloads RAG
# knowledge base documents.
#
# Designed to be idempotent — safe to run multiple times.
#
# Usage:
#   ./setup-environment.sh                      # Full setup (local dev)
#   ./setup-environment.sh --skip-rag           # Skip PDF download/ingestion
#   ./setup-environment.sh --skip-api           # Skip API-based insertion
#   ./setup-environment.sh --skip-sql           # Skip SQL seeding
#   ./setup-environment.sh --production --token=<JWT>  # Production mode
#   ./setup-environment.sh --db-url <url>       # Override database URL
#
# Prerequisites:
#   - PostgreSQL running and accessible
#   - Python 3.11+ with requests package installed
#   - For API insertion: services must be running
#   - For RAG: knowledge-service must be running
# =============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory (resolve symlinks)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DOCKER_DIR="$PROJECT_ROOT/infrastructure/docker"
SEED_KNOWLEDGE_DIR="$PROJECT_ROOT/infrastructure/seed-knowledge"

# Defaults
DB_URL="${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/fitness_coach}"
SKIP_SQL=false
SKIP_API=false
SKIP_RAG=false
PRODUCTION=false
TOKEN=""

# ─── Argument Parsing ────────────────────────────────────────

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-sql)
            SKIP_SQL=true
            shift
            ;;
        --skip-api)
            SKIP_API=true
            shift
            ;;
        --skip-rag)
            SKIP_RAG=true
            shift
            ;;
        --production)
            PRODUCTION=true
            shift
            ;;
        --token=*)
            TOKEN="${1#*=}"
            shift
            ;;
        --token)
            TOKEN="$2"
            shift 2
            ;;
        --db-url=*)
            DB_URL="${1#*=}"
            shift
            ;;
        --db-url)
            DB_URL="$2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --skip-sql          Skip SQL-based seeding"
            echo "  --skip-api          Skip API-based insertion (rules/prompts via services)"
            echo "  --skip-rag          Skip RAG PDF download and ingestion"
            echo "  --production        Use production mode (requires --token)"
            echo "  --token=<JWT>       Admin JWT token for production API calls"
            echo "  --db-url=<URL>      Override database URL"
            echo "  -h, --help          Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# ─── Helper Functions ────────────────────────────────────────

log_step() {
    echo -e "\n${BLUE}━━━ $1 ━━━${NC}"
}

log_ok() {
    echo -e "${GREEN}✓ $1${NC}"
}

log_warn() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

log_err() {
    echo -e "${RED}✗ $1${NC}"
}

check_command() {
    if command -v "$1" &> /dev/null; then
        log_ok "$1 found"
        return 0
    else
        log_warn "$1 not found"
        return 1
    fi
}

# ─── Pre-flight Checks ──────────────────────────────────────

echo -e "${BLUE}"
echo "============================================================"
echo "  AI Fitness Coach - Environment Setup"
echo "============================================================"
echo -e "${NC}"
echo "Project root: $PROJECT_ROOT"
echo "Database URL: ${DB_URL//:*@/:***@}"  # Mask password
echo "Mode: $([ "$PRODUCTION" = true ] && echo "PRODUCTION" || echo "LOCAL DEV")"
echo ""

log_step "Pre-flight Checks"

PYTHON_CMD=""
if check_command python3; then
    PYTHON_CMD="python3"
elif check_command python; then
    PYTHON_CMD="python"
else
    log_err "Python 3 is required but not found"
    exit 1
fi

PSQL_AVAILABLE=false
if check_command psql; then
    PSQL_AVAILABLE=true
fi

# Validate production mode
if [ "$PRODUCTION" = true ] && [ -z "$TOKEN" ]; then
    log_err "Production mode requires --token=<JWT>"
    exit 1
fi

# ─── Step 1: SQL-Based Seeding ───────────────────────────────

if [ "$SKIP_SQL" = false ]; then
    log_step "Step 1: SQL-Based Seeding"

    if [ "$PSQL_AVAILABLE" = true ]; then
        # Parse DB URL for psql
        # Extract components from postgresql://user:pass@host:port/dbname
        DB_CONN="$DB_URL"
        # Replace asyncpg driver if present
        DB_CONN="${DB_CONN/postgresql+asyncpg/postgresql}"

        # Seed base data
        if [ -f "$DOCKER_DIR/seed-data.sql" ]; then
            echo "Applying seed-data.sql..."
            if psql "$DB_CONN" -f "$DOCKER_DIR/seed-data.sql" > /dev/null 2>&1; then
                log_ok "Base seed data applied"
            else
                log_warn "Base seed data may have partially applied (conflicts are OK)"
            fi
        else
            log_warn "seed-data.sql not found at $DOCKER_DIR"
        fi

        # Seed extended rules and prompts
        if [ -f "$DOCKER_DIR/seed-rules-prompts-extended.sql" ]; then
            echo "Applying seed-rules-prompts-extended.sql..."
            if psql "$DB_CONN" -f "$DOCKER_DIR/seed-rules-prompts-extended.sql" > /dev/null 2>&1; then
                log_ok "Extended rules and prompts applied"
            else
                log_warn "Extended seed data may have partially applied (conflicts are OK)"
            fi
        else
            log_warn "seed-rules-prompts-extended.sql not found at $DOCKER_DIR"
        fi

        # Verify counts
        echo ""
        echo "Verifying seeded data..."
        RULES_COUNT=$(psql "$DB_CONN" -t -A -c "SELECT count(*) FROM rules;" 2>/dev/null || echo "?")
        PROMPTS_COUNT=$(psql "$DB_CONN" -t -A -c "SELECT count(*) FROM ai_prompts;" 2>/dev/null || echo "?")
        echo "  Rules in database:   $RULES_COUNT"
        echo "  Prompts in database: $PROMPTS_COUNT"
    else
        log_warn "psql not available — skipping SQL seeding"
        log_warn "SQL files can be applied manually or via docker-compose"
    fi
else
    log_step "Step 1: SQL-Based Seeding (SKIPPED)"
fi

# ─── Step 2: API-Based Insertion ─────────────────────────────

if [ "$SKIP_API" = false ]; then
    log_step "Step 2: API-Based Rule and Prompt Insertion"

    # Check if services are reachable
    RULES_URL="${RULES_SERVICE_URL:-http://localhost:8009}"
    ADMIN_URL="${ADMIN_SERVICE_URL:-http://localhost:8007}"

    RULES_HEALTHY=false
    ADMIN_HEALTHY=false

    echo "Checking service health..."
    if curl -sf "$RULES_URL/health" > /dev/null 2>&1; then
        log_ok "Rules Service reachable at $RULES_URL"
        RULES_HEALTHY=true
    else
        log_warn "Rules Service not reachable at $RULES_URL"
    fi

    if curl -sf "$ADMIN_URL/admin/system/health" > /dev/null 2>&1; then
        log_ok "Admin Service reachable at $ADMIN_URL"
        ADMIN_HEALTHY=true
    else
        log_warn "Admin Service not reachable at $ADMIN_URL"
    fi

    if [ "$RULES_HEALTHY" = true ] || [ "$ADMIN_HEALTHY" = true ]; then
        # Run existing insert_rules.py
        if [ -f "$SEED_KNOWLEDGE_DIR/insert_rules.py" ]; then
            echo ""
            echo "Running insert_rules.py (existing rules)..."
            if [ "$PRODUCTION" = true ]; then
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/insert_rules.py" --production --token="$TOKEN" 2>&1 || log_warn "insert_rules.py had errors"
            else
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/insert_rules.py" 2>&1 || log_warn "insert_rules.py had errors"
            fi
        fi

        # Run extended data insertion
        if [ -f "$SEED_KNOWLEDGE_DIR/insert_extended_data.py" ]; then
            echo ""
            echo "Running insert_extended_data.py (extended rules + prompts)..."
            if [ "$PRODUCTION" = true ]; then
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/insert_extended_data.py" --production --token="$TOKEN" 2>&1 || log_warn "insert_extended_data.py had errors"
            else
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/insert_extended_data.py" 2>&1 || log_warn "insert_extended_data.py had errors"
            fi
        fi
    else
        log_warn "No services reachable — skipping API-based insertion"
        log_warn "Start services first, then re-run without --skip-api"
    fi
else
    log_step "Step 2: API-Based Insertion (SKIPPED)"
fi

# ─── Step 3: RAG Document Ingestion ─────────────────────────

if [ "$SKIP_RAG" = false ]; then
    log_step "Step 3: RAG Document Download and Ingestion"

    KNOWLEDGE_URL="${KNOWLEDGE_SERVICE_URL:-http://localhost:8008}"
    KNOWLEDGE_HEALTHY=false

    echo "Checking Knowledge Service health..."
    if curl -sf "$KNOWLEDGE_URL/health" > /dev/null 2>&1; then
        log_ok "Knowledge Service reachable at $KNOWLEDGE_URL"
        KNOWLEDGE_HEALTHY=true
    else
        log_warn "Knowledge Service not reachable at $KNOWLEDGE_URL"
    fi

    if [ -f "$SEED_KNOWLEDGE_DIR/download_and_ingest_pdfs.py" ]; then
        if [ "$KNOWLEDGE_HEALTHY" = true ]; then
            echo "Downloading and ingesting RAG PDFs..."
            if [ "$PRODUCTION" = true ]; then
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/download_and_ingest_pdfs.py" --production --token="$TOKEN" 2>&1 || log_warn "PDF ingestion had errors"
            else
                $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/download_and_ingest_pdfs.py" 2>&1 || log_warn "PDF ingestion had errors"
            fi
        else
            echo "Knowledge Service not available. Downloading PDFs only..."
            $PYTHON_CMD "$SEED_KNOWLEDGE_DIR/download_and_ingest_pdfs.py" --download-only --output-dir="$PROJECT_ROOT/data/rag-pdfs" 2>&1 || log_warn "PDF download had errors"
            log_warn "PDFs downloaded to $PROJECT_ROOT/data/rag-pdfs"
            log_warn "Re-run with Knowledge Service running to ingest them"
        fi
    else
        log_warn "download_and_ingest_pdfs.py not found"
    fi
else
    log_step "Step 3: RAG Document Ingestion (SKIPPED)"
fi

# ─── Summary ─────────────────────────────────────────────────

echo ""
echo -e "${BLUE}"
echo "============================================================"
echo "  Setup Complete"
echo "============================================================"
echo -e "${NC}"

if [ "$PSQL_AVAILABLE" = true ] && [ "$SKIP_SQL" = false ]; then
    DB_CONN="${DB_URL/postgresql+asyncpg/postgresql}"
    RULES_COUNT=$(psql "$DB_CONN" -t -A -c "SELECT count(*) FROM rules;" 2>/dev/null || echo "?")
    PROMPTS_COUNT=$(psql "$DB_CONN" -t -A -c "SELECT count(*) FROM ai_prompts;" 2>/dev/null || echo "?")
    DOCS_COUNT=$(psql "$DB_CONN" -t -A -c "SELECT count(*) FROM knowledge_documents;" 2>/dev/null || echo "?")

    echo "Database counts:"
    echo "  Rules:              $RULES_COUNT"
    echo "  AI Prompts:         $PROMPTS_COUNT"
    echo "  Knowledge Docs:     $DOCS_COUNT"
fi

echo ""
echo "Steps completed:"
[ "$SKIP_SQL" = false ] && echo "  [✓] SQL seeding" || echo "  [–] SQL seeding (skipped)"
[ "$SKIP_API" = false ] && echo "  [✓] API insertion" || echo "  [–] API insertion (skipped)"
[ "$SKIP_RAG" = false ] && echo "  [✓] RAG ingestion" || echo "  [–] RAG ingestion (skipped)"
echo ""
echo "Done!"
