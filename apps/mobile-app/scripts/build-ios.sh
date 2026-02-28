#!/bin/bash

# AI Fitness Coach - iOS Build Script
# This script builds the iOS app for different environments
# Note: This script must be run on macOS with Xcode installed

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
ENVIRONMENT="production"
BUILD_TYPE="ipa"
VERSION_NAME=""
VERSION_CODE=""
EXPORT_OPTIONS=""

# Function to display usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -e, --environment    Environment (development, staging, production). Default: production"
    echo "  -t, --type           Build type (ipa, app). Default: ipa"
    echo "  -v, --version        Version name (e.g., 1.0.0)"
    echo "  -c, --code           Version code (e.g., 1)"
    echo "  -x, --export         Export options plist path (for ipa builds)"
    echo "  -h, --help           Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 -e production -t ipa"
    echo "  $0 --environment staging --type app --version 1.2.0 --code 15"
}

# Check if running on macOS
if [[ "$(uname)" != "Darwin" ]]; then
    echo -e "${RED}Error: iOS builds can only be performed on macOS${NC}"
    exit 1
fi

# Check if Xcode is installed
if ! command -v xcodebuild &> /dev/null; then
    echo -e "${RED}Error: Xcode is not installed${NC}"
    exit 1
fi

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
        -x|--export)
            EXPORT_OPTIONS="$2"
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
if [[ ! "$BUILD_TYPE" =~ ^(ipa|app)$ ]]; then
    echo -e "${RED}Invalid build type: $BUILD_TYPE${NC}"
    echo "Must be one of: ipa, app"
    exit 1
fi

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}AI Fitness Coach - iOS Build${NC}"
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

echo -e "${GREEN}Step 4: Installing CocoaPods dependencies...${NC}"
cd ios
pod install --repo-update
cd ..

echo -e "${GREEN}Step 5: Running tests...${NC}"
flutter test || {
    echo -e "${RED}Tests failed! Aborting build.${NC}"
    exit 1
}

echo -e "${GREEN}Step 6: Building iOS $BUILD_TYPE...${NC}"

# Build command construction
if [ "$BUILD_TYPE" = "ipa" ]; then
    BUILD_CMD="flutter build ipa --release"
else
    BUILD_CMD="flutter build ios --release"
fi

BUILD_CMD="$BUILD_CMD --flavor $ENVIRONMENT"
BUILD_CMD="$BUILD_CMD --dart-define=ENVIRONMENT=$ENVIRONMENT"

if [ -n "$VERSION_NAME" ]; then
    BUILD_CMD="$BUILD_CMD --build-name=$VERSION_NAME"
fi

if [ -n "$VERSION_CODE" ]; then
    BUILD_CMD="$BUILD_CMD --build-number=$VERSION_CODE"
fi

if [ -n "$EXPORT_OPTIONS" ] && [ "$BUILD_TYPE" = "ipa" ]; then
    BUILD_CMD="$BUILD_CMD --export-options-plist=$EXPORT_OPTIONS"
fi

echo "Running: $BUILD_CMD"
eval $BUILD_CMD

# Output location
if [ "$BUILD_TYPE" = "ipa" ]; then
    OUTPUT_PATH="build/ios/ipa/ai_fitness_coach.ipa"
else
    OUTPUT_PATH="build/ios/iphoneos/Runner.app"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Build Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Output: ${YELLOW}$OUTPUT_PATH${NC}"
echo ""

# File/directory size
if [ -e "$OUTPUT_PATH" ]; then
    SIZE=$(du -sh "$OUTPUT_PATH" | cut -f1)
    echo -e "Size: ${YELLOW}$SIZE${NC}"
fi

echo ""
echo -e "${GREEN}Done!${NC}"
echo ""

# Additional instructions for App Store submission
if [ "$BUILD_TYPE" = "ipa" ]; then
    echo -e "${YELLOW}To submit to App Store:${NC}"
    echo "1. Open Xcode"
    echo "2. Go to Window > Organizer"
    echo "3. Select the archive and click 'Distribute App'"
    echo ""
    echo "Or use Transporter app to upload the IPA directly."
fi
