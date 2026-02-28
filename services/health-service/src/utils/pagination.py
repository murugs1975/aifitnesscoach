"""Pagination utilities for the Health Service."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper.

    Attributes:
        items: List of items in the current page.
        total: Total number of items across all pages.
        limit: Maximum number of items per page.
        offset: Number of items skipped from the beginning.
        has_more: Whether there are more items beyond this page.
    """

    items: list[T]
    total: int
    limit: int
    offset: int
    has_more: bool

    @classmethod
    def create(
        cls, items: list[T], total: int, limit: int, offset: int
    ) -> "PaginatedResponse[T]":
        """Create a paginated response from items and pagination metadata.

        Args:
            items: The items for the current page.
            total: Total count of all matching items.
            limit: Page size.
            offset: Current offset.

        Returns:
            PaginatedResponse with computed has_more flag.
        """
        return cls(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + limit) < total,
        )
