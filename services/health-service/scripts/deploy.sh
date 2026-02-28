#!/bin/bash
# Health Data Service - Deploy Script

set -e

# Configuration
SERVICE_NAME="health-service"
IMAGE_NAME="ai-fitness-coach/${SERVICE_NAME}"
VERSION="${VERSION:-latest}"
ENVIRONMENT="${ENVIRONMENT:-staging}"
REGISTRY="${REGISTRY:-gcr.io/ai-fitness-coach}"
NAMESPACE="${NAMESPACE:-ai-fitness-coach}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deploying ${SERVICE_NAME} to ${ENVIRONMENT}${NC}"
echo -e "${GREEN}========================================${NC}"

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(staging|production)$ ]]; then
    echo -e "${RED}Error: ENVIRONMENT must be 'staging' or 'production'${NC}"
    exit 1
fi

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Full image name
FULL_IMAGE_NAME="${REGISTRY}/${IMAGE_NAME}:${VERSION}"

# Step 1: Verify image exists
echo -e "\n${YELLOW}Step 1: Verifying image exists...${NC}"
if ! docker manifest inspect "${FULL_IMAGE_NAME}" > /dev/null 2>&1; then
    echo -e "${RED}Error: Image ${FULL_IMAGE_NAME} not found in registry${NC}"
    echo -e "${YELLOW}Run './scripts/build.sh && docker push ${FULL_IMAGE_NAME}' first${NC}"
    exit 1
fi
echo -e "${GREEN}Image verified: ${FULL_IMAGE_NAME}${NC}"

# Step 2: Run pre-deployment checks
echo -e "\n${YELLOW}Step 2: Running pre-deployment checks...${NC}"

# Check Kubernetes connection
if ! kubectl cluster-info > /dev/null 2>&1; then
    echo -e "${RED}Error: Cannot connect to Kubernetes cluster${NC}"
    exit 1
fi
echo -e "${GREEN}Kubernetes connection OK${NC}"

# Check namespace exists
if ! kubectl get namespace "${NAMESPACE}" > /dev/null 2>&1; then
    echo -e "${YELLOW}Creating namespace ${NAMESPACE}...${NC}"
    kubectl create namespace "${NAMESPACE}"
fi

# Step 3: Apply Kubernetes configuration
echo -e "\n${YELLOW}Step 3: Applying Kubernetes configuration...${NC}"

# Create/update ConfigMap
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: ${SERVICE_NAME}-config
  namespace: ${NAMESPACE}
data:
  ENVIRONMENT: "${ENVIRONMENT}"
  PORT: "8002"
  LOG_LEVEL: "INFO"
  SYNC_INTERVAL_MINUTES: "15"
EOF

# Create/update Deployment
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${SERVICE_NAME}
  namespace: ${NAMESPACE}
  labels:
    app: ${SERVICE_NAME}
    version: ${VERSION}
spec:
  replicas: $([ "$ENVIRONMENT" == "production" ] && echo "3" || echo "1")
  selector:
    matchLabels:
      app: ${SERVICE_NAME}
  template:
    metadata:
      labels:
        app: ${SERVICE_NAME}
        version: ${VERSION}
    spec:
      containers:
      - name: ${SERVICE_NAME}
        image: ${FULL_IMAGE_NAME}
        ports:
        - containerPort: 8002
        envFrom:
        - configMapRef:
            name: ${SERVICE_NAME}-config
        - secretRef:
            name: ${SERVICE_NAME}-secrets
            optional: true
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health/ping
            port: 8002
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health/ping
            port: 8002
          initialDelaySeconds: 5
          periodSeconds: 10
      imagePullSecrets:
      - name: gcr-json-key
EOF

# Create/update Service
kubectl apply -f - <<EOF
apiVersion: v1
kind: Service
metadata:
  name: ${SERVICE_NAME}
  namespace: ${NAMESPACE}
spec:
  selector:
    app: ${SERVICE_NAME}
  ports:
  - port: 8002
    targetPort: 8002
  type: ClusterIP
EOF

# Step 4: Wait for deployment
echo -e "\n${YELLOW}Step 4: Waiting for deployment to complete...${NC}"
kubectl rollout status deployment/${SERVICE_NAME} -n ${NAMESPACE} --timeout=300s

# Step 5: Verify deployment
echo -e "\n${YELLOW}Step 5: Verifying deployment...${NC}"

# Get pod status
PODS=$(kubectl get pods -n ${NAMESPACE} -l app=${SERVICE_NAME} -o jsonpath='{.items[*].metadata.name}')
for POD in $PODS; do
    STATUS=$(kubectl get pod $POD -n ${NAMESPACE} -o jsonpath='{.status.phase}')
    if [ "$STATUS" != "Running" ]; then
        echo -e "${RED}Error: Pod $POD is not running (status: $STATUS)${NC}"
        kubectl logs $POD -n ${NAMESPACE} --tail=50
        exit 1
    fi
done
echo -e "${GREEN}All pods are running${NC}"

# Run health check
echo -e "\n${YELLOW}Running health check...${NC}"
POD_NAME=$(kubectl get pods -n ${NAMESPACE} -l app=${SERVICE_NAME} -o jsonpath='{.items[0].metadata.name}')
HEALTH_RESPONSE=$(kubectl exec -n ${NAMESPACE} $POD_NAME -- curl -s http://localhost:8002/health/ping 2>/dev/null || echo "failed")

if [[ "$HEALTH_RESPONSE" == *"ok"* ]]; then
    echo -e "${GREEN}Health check passed!${NC}"
else
    echo -e "${RED}Health check failed: $HEALTH_RESPONSE${NC}"
    exit 1
fi

# Summary
echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}Deployment completed successfully!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Service: ${SERVICE_NAME}"
echo -e "Environment: ${ENVIRONMENT}"
echo -e "Version: ${VERSION}"
echo -e "Namespace: ${NAMESPACE}"
echo -e "\nPods:"
kubectl get pods -n ${NAMESPACE} -l app=${SERVICE_NAME} -o wide

echo -e "\nTo check logs:"
echo -e "  kubectl logs -f deployment/${SERVICE_NAME} -n ${NAMESPACE}"

echo -e "\nTo port-forward for local testing:"
echo -e "  kubectl port-forward svc/${SERVICE_NAME} 8002:8002 -n ${NAMESPACE}"
