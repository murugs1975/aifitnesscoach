"""
AI Prompts API Router
AI Fitness Coach Platform - Admin Service

Provides endpoints for managing AI prompt templates including
CRUD operations and version history retrieval.

List and history endpoints require admin authentication.
Create and update require super_admin.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.services.prompt_service import prompt_service
from src.utils.audit import log_audit_event
from src.utils.auth import TokenData, require_admin_role, require_super_admin_role

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/ai/prompts", tags=["AI Prompts"])


@router.get("")
async def list_prompts(
    category: Optional[str] = Query(None, description="Filter by prompt category"),
    prompt_status: Optional[str] = Query(None, alias="status", description="Filter by prompt status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: TokenData = Depends(require_admin_role),
):
    """
    List AI prompt templates.

    Supports optional category and status filters with pagination.
    Requires admin role.
    """
    result = await prompt_service.list_prompts(
        category=category,
        status=prompt_status,
        page=page,
        limit=limit,
    )
    return result


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_prompt(
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Create a new AI prompt template.

    Requires super_admin role. The prompt is created in 'draft' status
    at version 1 with an initial version history entry.
    """
    body = await request.json()
    prompt = await prompt_service.create_prompt(
        data=body,
        author_id=current_user.uid,
        author_email=current_user.email,
    )

    logger.info(f"Prompt created by {current_user.uid}: {prompt['id']}")
    await log_audit_event(current_user, "create", "prompt", prompt["id"], request, changes=body)
    return prompt


@router.put("/{prompt_id}")
async def update_prompt(
    prompt_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Update an existing AI prompt template.

    Requires super_admin role. The current version is archived before
    the update is applied and the version number is incremented.
    """
    body = await request.json()
    prompt = await prompt_service.update_prompt(
        prompt_id=prompt_id,
        data=body,
        author_id=current_user.uid,
        author_email=current_user.email,
    )

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Prompt '{prompt_id}' not found"}},
        )

    logger.info(f"Prompt updated by {current_user.uid}: {prompt_id}")
    await log_audit_event(current_user, "update", "prompt", prompt_id, request, changes=body)
    return prompt


@router.get("/{prompt_id}")
async def get_prompt(
    prompt_id: str,
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Get a single AI prompt template by ID.

    Requires admin role.
    """
    prompt = await prompt_service.get_prompt(prompt_id)
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Prompt '{prompt_id}' not found"}},
        )
    return prompt


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt(
    prompt_id: str,
    request: Request,
    current_user: TokenData = Depends(require_super_admin_role),
):
    """
    Delete an AI prompt template and all its version history.

    Requires super_admin role.
    """
    deleted = await prompt_service.delete_prompt(prompt_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Prompt '{prompt_id}' not found"}},
        )
    logger.info(f"Prompt deleted by {current_user.uid}: {prompt_id}")
    await log_audit_event(current_user, "delete", "prompt", prompt_id, request)


@router.get("/{prompt_id}/history")
async def get_prompt_history(
    prompt_id: str,
    current_user: TokenData = Depends(require_admin_role),
):
    """
    Get the version history for a prompt template.

    Returns all previous versions of the prompt sorted by version
    number descending. Requires admin role.
    """
    # Verify prompt exists
    prompt = await prompt_service.get_prompt(prompt_id)
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NOT_FOUND", "message": f"Prompt '{prompt_id}' not found"}},
        )

    history = await prompt_service.get_history(prompt_id)
    return {
        "prompt_id": prompt_id,
        "current_version": prompt.get("version", 1),
        "history": history,
    }
