"""
Pagination Utilities
AI Fitness Coach Platform - Admin Service

Provides generic pagination models and helper functions
for consistent paginated API responses.
"""

import math
from typing import Any, Dict, Generic, List, TypeVar

from pydantic import BaseModel, Field

from shared.contracts.models import CamelModel

T = TypeVar("T")


class PaginatedResponse(CamelModel, Generic[T]):
    """
    Generic paginated response model.

    Wraps a list of items with pagination metadata matching
    the platform's standard response format.
    """
    data: List[T] = Field(default_factory=list, description="Page of result items")
    total: int = Field(0, description="Total number of matching items")
    page: int = Field(1, description="Current page number (1-indexed)")
    limit: int = Field(20, description="Items per page")
    total_pages: int = Field(0, description="Total number of pages")


def build_paginated_response(
    data: list,
    total: int,
    page: int,
    limit: int,
) -> Dict[str, Any]:
    """
    Build a standard paginated response dictionary.

    This helper returns a plain dict (rather than a PaginatedResponse model)
    so it can be used directly as a JSON response from any route handler.

    Args:
        data: The list of items for the current page.
        total: Total number of matching items across all pages.
        page: Current page number (1-indexed).
        limit: Maximum items per page.

    Returns:
        Dictionary with data, total, page, limit, and totalPages fields.
    """
    total_pages = math.ceil(total / limit) if limit > 0 else 0
    return {
        "data": data,
        "total": total,
        "page": page,
        "limit": limit,
        "totalPages": total_pages,
    }
