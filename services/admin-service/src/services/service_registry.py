"""
Service Registry & Discovery
AI Fitness Coach Platform - Admin Service

Provides a registry of all platform microservices, endpoint discovery
via OpenAPI spec parsing, and health check functionality.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

SERVICES: List[Dict[str, Any]] = [
    {
        "id": "user-service",
        "name": "User Service",
        "port": 8001,
        "internal_host": "user-service",
        "health_path": "/health",
        "url_env_var": "USER_SERVICE_URL",
        "description": "User profiles, preferences, devices, admin user operations",
        "used_by_pages": ["Users", "User Detail", "Pending Registrations"],
        "used_by_mobile": ["Profile", "Edit Profile", "Goals & Preferences"],
    },
    {
        "id": "health-service",
        "name": "Health Service",
        "port": 8002,
        "internal_host": "health-service",
        "health_path": "/health/ping",
        "url_env_var": "HEALTH_SERVICE_URL",
        "description": "Health metrics, device ingestion, data sync, activity/sleep/vitals data",
        "used_by_pages": ["Dashboard"],
        "used_by_mobile": ["Home", "Progress"],
    },
    {
        "id": "coaching-service",
        "name": "Coaching Service",
        "port": 8003,
        "internal_host": "coaching-service",
        "health_path": "/health",
        "url_env_var": "COACHING_SERVICE_URL",
        "description": "Workout plans, nutrition, goals, progress tracking, AI coaching",
        "used_by_pages": ["Dashboard"],
        "used_by_mobile": ["Home", "Workouts", "Active Workout"],
    },
    {
        "id": "chat-service",
        "name": "Chat Service",
        "port": 8004,
        "internal_host": "chat-service",
        "health_path": "/health",
        "url_env_var": "CHAT_SERVICE_URL",
        "description": "Chat messaging with AI coach, conversation history, suggestions",
        "used_by_pages": [],
        "used_by_mobile": ["Coach", "Chat History"],
    },
    {
        "id": "voice-service",
        "name": "Voice Service",
        "port": 8005,
        "internal_host": "voice-service",
        "health_path": "/health",
        "url_env_var": "VOICE_SERVICE_URL",
        "description": "Speech-to-text transcription, text-to-speech synthesis, voice streaming",
        "used_by_pages": [],
        "used_by_mobile": ["Coach (voice input)"],
    },
    {
        "id": "ml-prediction-service",
        "name": "ML Prediction Service",
        "port": 8006,
        "internal_host": "ml-prediction-service",
        "health_path": "/health",
        "url_env_var": "ML_PREDICTION_SERVICE_URL",
        "description": "Fatigue prediction, injury risk, readiness score, recovery, anomaly detection",
        "used_by_pages": [],
        "used_by_mobile": [],
    },
    {
        "id": "admin-service",
        "name": "Admin Service",
        "port": 8007,
        "internal_host": "localhost",
        "health_path": "/admin/system/health",
        "url_env_var": "ADMIN_SERVICE_URL",
        "description": "System health, user/rules/knowledge management, AI prompts, analytics, audit logs",
        "used_by_pages": [
            "Dashboard", "Users", "Rules Engine", "Rule Builder",
            "AI Prompts", "Knowledge Base", "Analytics", "Audit Logs", "System Health",
        ],
        "used_by_mobile": [],
    },
    {
        "id": "knowledge-service",
        "name": "Knowledge Service",
        "port": 8008,
        "internal_host": "knowledge-service",
        "health_path": "/health",
        "url_env_var": "KNOWLEDGE_SERVICE_URL",
        "description": "Knowledge base documents, semantic search, RAG context, embeddings",
        "used_by_pages": ["Knowledge Base"],
        "used_by_mobile": [],
    },
    {
        "id": "rules-service",
        "name": "Rules Service",
        "port": 8009,
        "internal_host": "rules-service",
        "health_path": "/health",
        "url_env_var": "RULES_SERVICE_URL",
        "description": "Rules engine CRUD, evaluation, versioning, rollback",
        "used_by_pages": ["Rules Engine", "Rule Builder"],
        "used_by_mobile": [],
    },
]

# Map service IDs to their definitions for quick lookup
_SERVICE_MAP: Dict[str, Dict[str, Any]] = {s["id"]: s for s in SERVICES}

TIMEOUT = 5.0


def get_service(service_id: str) -> Optional[Dict[str, Any]]:
    """Get a service definition by ID."""
    return _SERVICE_MAP.get(service_id)


def get_all_services() -> List[Dict[str, Any]]:
    """Get all service definitions with metadata."""
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "port": s["port"],
            "healthPath": s["health_path"],
            "swaggerUrl": f"{_base_url(s)}/docs",
            "description": s["description"],
            "usedByPages": s["used_by_pages"],
            "usedByMobileApp": s["used_by_mobile"],
        }
        for s in SERVICES
    ]


def _base_url(service: Dict[str, Any]) -> str:
    """Get the base URL for a service.

    In production (Cloud Run), reads the URL from the corresponding
    environment variable (e.g. USER_SERVICE_URL).  Falls back to the
    Docker-compose internal hostname for local development.
    """
    env_var = service.get("url_env_var")
    if env_var:
        url = os.getenv(env_var)
        if url:
            return url.rstrip("/")
    host = service["internal_host"]
    port = service["port"]
    return f"http://{host}:{port}"


async def discover_endpoints(service_id: str) -> Dict[str, Any]:
    """
    Discover endpoints for a service by fetching its OpenAPI spec.

    Returns a dict with 'endpoints' list and 'total' count.
    """
    service = get_service(service_id)
    if not service:
        return {"endpoints": [], "total": 0, "error": f"Unknown service: {service_id}"}

    base = _base_url(service)
    url = f"{base}/openapi.json"

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get(url)
            response.raise_for_status()
            spec = response.json()
    except Exception as e:
        logger.warning(f"Failed to fetch OpenAPI spec for {service_id}: {e}")
        return {"endpoints": [], "total": 0, "error": str(e)}

    endpoints = []
    paths = spec.get("paths", {})
    for path, methods in paths.items():
        for method, details in methods.items():
            method_upper = method.upper()
            if method_upper not in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                continue
            summary = details.get("summary", "")
            description = details.get("description", "")
            # Prefer summary (shorter), fall back to first line of description
            desc = summary or (description.split("\n")[0] if description else "")
            endpoints.append({
                "method": method_upper,
                "path": path,
                "description": desc,
            })

    # Sort: GET first, then POST, PUT, DELETE; within same method, sort by path
    method_order = {"GET": 0, "POST": 1, "PUT": 2, "PATCH": 3, "DELETE": 4}
    endpoints.sort(key=lambda e: (method_order.get(e["method"], 9), e["path"]))

    return {
        "endpoints": endpoints,
        "total": len(endpoints),
    }


async def check_service_health(service_id: str) -> Dict[str, Any]:
    """
    Check the health of a single service by pinging its health endpoint.

    Returns a dict with status, latencyMs, and optional httpStatus.
    """
    service = get_service(service_id)
    if not service:
        return {"status": "unknown", "latencyMs": 0, "error": f"Unknown service: {service_id}"}

    base = _base_url(service)
    url = f"{base}{service['health_path']}"

    start = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get(url)
            latency_ms = round((time.monotonic() - start) * 1000)
            return {
                "status": "healthy" if response.is_success else "unhealthy",
                "httpStatus": response.status_code,
                "latencyMs": latency_ms,
            }
    except Exception:
        latency_ms = round((time.monotonic() - start) * 1000)
        return {
            "status": "unreachable",
            "latencyMs": latency_ms,
        }


async def check_all_services_health() -> Dict[str, Dict[str, Any]]:
    """
    Check health of all registered services in parallel.

    Returns a dict mapping service_id to health check result.
    """
    tasks = {s["id"]: check_service_health(s["id"]) for s in SERVICES}
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)

    health = {}
    for service_id, result in zip(tasks.keys(), results):
        if isinstance(result, Exception):
            health[service_id] = {"status": "unreachable", "latencyMs": 0, "error": str(result)}
        else:
            health[service_id] = result

    return health
