"""
Rules Evaluation API Router
AI Fitness Coach Platform - Rules Service

Provides the internal evaluation endpoint used by coaching-service
to evaluate rules against user context. No admin auth required
(protected by Cloud Run IAM / internal network).
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import get_session
from src.models.rules import RulesEvaluationContext, RulesEvaluationResponse
from src.services.rules_service import rules_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rules", tags=["Rules Evaluation"])


@router.post(
    "/evaluate",
    response_model=RulesEvaluationResponse,
    status_code=status.HTTP_200_OK,
)
async def evaluate_rules(
    context: RulesEvaluationContext,
    session: AsyncSession = Depends(get_session),
):
    """
    Evaluate all active rules against a given context.

    This is an internal service-to-service endpoint used by the
    coaching-service. No admin auth required - protected by
    Cloud Run IAM / internal network.

    Args:
        context: Evaluation context with user profile, health data,
                 workout data, nutrition data, and request context.

    Returns:
        RulesEvaluationResponse with evaluation results and actions to apply.
    """
    try:
        result = await rules_service.evaluate_rules(context, session)
        return result
    except Exception as e:
        logger.error(f"Error evaluating rules: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "EVALUATION_ERROR", "message": "Failed to evaluate rules"}},
        )
