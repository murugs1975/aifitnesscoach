"""Pagination utilities for User Service."""

import math
from typing import Generic, TypeVar, List

from pydantic import BaseModel
from shared.contracts.models import CamelModel

T = TypeVar("T")


class PaginatedResponse(CamelModel, Generic[T]):
    """Generic paginated response model."""
    data: List[T]
    total: int
    page: int
    limit: int
    total_pages: int

    @classmethod
    def create(cls, data: List[T], total: int, page: int, limit: int) -> "PaginatedResponse[T]":
        """Factory method to create a paginated response with computed total_pages."""
        total_pages = math.ceil(total / limit) if limit > 0 else 0
        return cls(
            data=data,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
        )
