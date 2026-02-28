#!/bin/bash

# AI Fitness Coach - Android Build Script
# This script builds the Android app for different environments

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
ENVIRONMENT="production"
BUILD_TYPE="apk"
VERSION_NAME=""
VERSION_CODE=""

# Function to display usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -e, --environment    Environment (development, staging, production). Default: production"
    echo "  -t, --type           Build type (apk, appbundle). Default: apk"
    echo "  -v, --version        Version name (e.g., 1.0.0)"
    echo "  -c, --code           Version code (e.g., 1)"
    echo "  -h, --help           Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 -e production -t appbundle"
    echo "  $0 --environment staging --type apk --version 1.2.0 --code 15"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -t|--type)
            BUILD_TYPE="$2"
            shift 2
            ;;
        -v|--version)
            VERSION_NAME="$2"
            shift 2
            ;;
        -c|--code)
            VERSION_CODE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            usage
            exit 1
            ;;
    esac
done

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(development|staging|production)$ ]]; then
    echo -e "${RED}Invalid environment: $ENVIRONMENT${NC}"
    echo "Must be one of: development, staging, production"
    exit 1
fi

# Validate build type
if [[ ! "$BUILD_TYPE" =~ ^(apk|appbundle)$ ]]; then
    echo -e "${RED}Invalid build type: $BUILD_TYPE${NC}"
    echo "Must be one of: apk, appbundle"
    exit 1
fi

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}AI Fitness Coach - Android Build${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Environment: ${YELLOW}$ENVIRONMENT${NC}"
echo -e "Build Type:  ${YELLOW}$BUILD_TYPE${NC}"
echo ""

# Navigate to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

echo -e "${GREEN}Step 1: Cleaning previous builds...${NC}"
flutter clean

echo -e "${GREEN}Step 2: Getting dependencies...${NC}"
flutter pub get

echo -e "${GREEN}Step 3: Running code generation...${NC}"
flutter pub run build_runner build --delete-conflicting-outputs

echo -e "${GREEN}Step 4: Running tests...${NC}"
flutter test || {
    echo -e "${RED}Tests failed! Aborting build.${NC}"
    exit 1
}

echo -e "${GREEN}Step 5: Building Android $BUILD_TYPE...${NC}"

# Build command construction
BUILD_CMD="flutter build $BUILD_TYPE --release"
BUILD_CMD="$BUILD_CMD --flavor $ENVIRONMENT"
BUILD_CMD="$BUILD_CMD --dart-define=ENVIRONMENT=$ENVIRONMENT"

if [ -n "$VERSION_NAME" ]; then
    BUILD_CMD="$BUILD_CMD --build-name=$VERSION_NAME"
fi

if [ -n "$VERSION_CODE" ]; then
    BUILD_CMD="$BUILD_CMD --build-number=$VERSION_CODE"
fi

echo "Running: $BUILD_CMD"
eval $BUILD_CMD

# Output location
if [ "$BUILD_TYPE" = "apk" ]; then
    OUTPUT_PATH="build/app/outputs/flutter-apk/app-$ENVIRONMENT-release.apk"
else
    OUTPUT_PATH="build/app/outputs/bundle/${ENVIRONMENT}Release/app-$ENVIRONMENT-release.aab"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Build Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Output: ${YELLOW}$OUTPUT_PATH${NC}"
echo ""

# File size
if [ -f "$OUTPUT_PATH" ]; then
    SIZE=$(du -h "$OUTPUT_PATH" | cut -f1)
    echo -e "Size: ${YELLOW}$SIZE${NC}"
fi

echo ""
echo -e "${GREEN}Done!${NC}"
