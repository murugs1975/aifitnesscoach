#!/bin/bash
# Deploy ai-fitness-coach to Firebase Hosting
set -e

echo "Building ai-fitness-coach..."
npm ci
npm run build

echo "Deploying to Firebase Hosting..."
firebase deploy --only hosting:ai-fitness-coach

echo "ai-fitness-coach deployed!"
