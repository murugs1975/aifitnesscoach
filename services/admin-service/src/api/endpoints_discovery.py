"""
Service Discovery & Endpoints API Router
AI Fitness Coach Platform - Admin Service

Provides endpoints for listing platform services, discovering their
API endpoints via OpenAPI specs, and checking service health.

All endpoints require admin authentication.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status

from src.services.service_registry import (
    get_all_services,
    get_service,
    discover_endpoints,
    check_all_services_health,
)
from src.utils.auth import TokenData, require_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/system", tags=["Service Discovery"])


@router.get("/services")
async def list_services(
    current_user: TokenData = Depends(require_admin_role),
):
    """
    List all platform microservices with metadata.

    Returns static service definitions including name, port, health path,
    swagger URL, description, and which pages/screens use each service.
    """
    return {"services": get_all_services()}


@router.get("/services/health-check")
async def health_check_all(
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Check the health of all platform services in parallel.

    Pings each service's health endpoint and returns status, latency,
    and HTTP status code for each.
    """
    results = await check_all_services_health()
    return {"results": results}


@router.get("/services/{service_id}/endpoints")
async def get_service_endpoints(
    service_id: str,
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Discover API endpoints for a specific service by fetching its OpenAPI spec.

    Returns the full list of endpoints with method, path, and description.
    """
    service = get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Service '{service_id}' not found"}},
        )

    result = await discover_endpoints(service_id)
    return {
        "serviceId": service_id,
        "serviceName": service["name"],
        **result,
    }
