"""
Knowledge Base API Router
AI Fitness Coach Platform - Admin Service

Proxies knowledge base management requests to the Knowledge Service (port 8008).
Provides endpoints for listing, uploading, and deleting knowledge documents.

All endpoints require admin authentication.
Delete requires super_admin.
"""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status

from src.services.knowledge_proxy_service import knowledge_proxy_service
from src.utils.audit import log_audit_event
from src.utils.auth import TokenData, require_admin_role, require_super_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/knowledge", tags=["Knowledge Base"])


def _forward_headers(request: Request) -> dict:
    """Extract authorization header to forward to the upstream service."""
    headers = {}
    auth_header = request.headers.get("Authorization")
    if auth_header:
        headers["Authorization"] = auth_header
    request_id = request.headers.get("x-request-id")
    if request_id:
        headers["x-request-id"] = request_id
    return headers


async def _handle_proxy_error(e: Exception, service_name: str = "knowledge-service"):
    """Convert proxy errors into structured HTTP exceptions."""
    if isinstance(e, httpx.HTTPStatusError):
        try:
            detail = e.response.json()
        except Exception:
            detail = {"error": {"code": "UPSTREAM_ERROR", "message": e.response.text}}
        raise HTTPException(status_code=e.response.status_code, detail=detail)
    elif isinstance(e, httpx.ConnectError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": {
                    "code": "SERVICE_UNAVAILABLE",
                    "message": f"{service_name} is unavailable",
                }
            },
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": {
                    "code": "PROXY_ERROR",
                    "message": f"Error communicating with {service_name}",
                }
            },
        )


@router.get("/documents")
async def list_documents(
    request: Request,
    category: Optional[str] = Query(None),
    doc_status: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: TokenData = Depends(require_admin_role),
):
    """
    List knowledge base documents with optional filters.

    Proxies the request to the Knowledge Service. Requires admin role.
    """
    params = {"page": page, "page_size": limit}
    if category:
        params["category"] = category
    if doc_status:
        params["status"] = doc_status
    if search:
        params["search"] = search

    try:
        return await knowledge_proxy_service.list_documents(
            params=params, headers=_forward_headers(request)
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(..., description="Document file to upload"),
    title: str = Form(..., description="Document title"),
    category: str = Form(default="general", description="Document category"),
    tags: Optional[str] = Form(default=None, description="Comma-separated tags"),
    chunk_size: Optional[int] = Form(default=None, description="Chunk size in chars (100-2000)"),
    chunk_overlap: Optional[int] = Form(default=None, description="Chunk overlap in chars (0-200)"),
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Upload a new knowledge base document.

    Accepts multipart/form-data and forwards to the Knowledge Service.
    Requires admin role.
    """
    try:
        file_content = await file.read()
        result = await knowledge_proxy_service.upload_document_file(
            file_content=file_content,
            filename=file.filename or "document",
            content_type=file.content_type or "application/octet-stream",
            title=title,
            category=category,
            tags=tags,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            headers=_forward_headers(request),
        )
        doc_id = result.get("id", "unknown") if isinstance(result, dict) else "unknown"
        await log_audit_event(current_user, "upload", "document", doc_id, request, changes={"title": title, "category": category, "filename": file.filename})
        return result
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/documents/{doc_id}")
async def get_document(
    doc_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Get a single document by ID.

    Proxies the request to the Knowledge Service. Requires admin role.
    """
    try:
        return await knowledge_proxy_service.get_document(
            doc_id=doc_id, headers=_forward_headers(request)
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.get("/documents/{doc_id}/chunks")
async def get_document_chunks(
    doc_id: str,
    request: Request,
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Get vector chunks for a document.

    Proxies the request to the Knowledge Service. Requires admin role.
    """
    try:
        return await knowledge_proxy_service.get_document_chunks(
            doc_id=doc_id, headers=_forward_headers(request)
        )
    except Exception as e:
        await _handle_proxy_error(e)


@router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Delete a knowledge base document.

    Proxies the request to the Knowledge Service. Requires super_admin role.
    """
    try:
        result = await knowledge_proxy_service.delete_document(
            doc_id=doc_id, headers=_forward_headers(request)
        )
        await log_audit_event(current_user, "delete", "document", doc_id, request)
        return result
    except Exception as e:
        await _handle_proxy_error(e)
