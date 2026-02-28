"""
AI Prompt Template Service
AI Fitness Coach Platform - Admin Service

Provides CRUD operations for AI prompt templates stored in PostgreSQL.
Each prompt template is stored in the 'ai_prompts' table, with
version history tracked in the 'ai_prompt_versions' table.
"""

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.prompt import AIPrompt, AIPromptVersion

logger = logging.getLogger(__name__)


class PromptService:
    """Service for managing AI prompt templates in PostgreSQL."""

    async def list_prompts(
        self,
        category: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Dict[str, Any]:
        """
        List prompt templates with optional category and status filters.

        Args:
            category: Filter by prompt category.
            status: Filter by prompt status (draft, active, inactive).
            page: Page number (1-indexed).
            limit: Items per page.

        Returns:
            Dictionary with data list and pagination metadata.
        """
        async with async_session() as session:
            query = select(AIPrompt)

            if category:
                query = query.where(AIPrompt.category == category)
            if status:
                query = query.where(AIPrompt.status == status)

            # Count total
            count_query = select(func.count()).select_from(query.subquery())
            total = (await session.execute(count_query)).scalar() or 0

            # Paginate
            total_pages = math.ceil(total / limit) if limit > 0 else 0
            offset = (page - 1) * limit
            query = query.order_by(AIPrompt.updated_at.desc()).offset(offset).limit(limit)

            result = await session.execute(query)
            prompts = result.scalars().all()

            return {
                "data": [self._prompt_to_dict(p) for p in prompts],
                "total": total,
                "page": page,
                "limit": limit,
                "totalPages": total_pages,
            }

    async def get_prompt(self, prompt_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a single prompt template by ID.

        Args:
            prompt_id: The prompt template ID.

        Returns:
            Prompt dictionary or None if not found.
        """
        async with async_session() as session:
            result = await session.execute(
                select(AIPrompt).where(AIPrompt.id == prompt_id)
            )
            prompt = result.scalar_one_or_none()
            if not prompt:
                return None
            return self._prompt_to_dict(prompt)

    async def create_prompt(
        self,
        data: Dict[str, Any],
        author_id: str,
        author_email: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new prompt template.

        The prompt is created with status 'draft' and version 1.
        An initial version entry is also stored.

        Args:
            data: Prompt data including name, content, category, etc.
            author_id: User ID of the creator.
            author_email: Email of the creator.

        Returns:
            The created prompt dictionary.
        """
        prompt_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        async with async_session() as session:
            prompt = AIPrompt(
                id=prompt_id,
                name=data.get("name", "Untitled Prompt"),
                description=data.get("description", ""),
                content=data.get("content", ""),
                category=data.get("category", "general"),
                status=data.get("status", "draft"),
                variables=data.get("variables", []),
                tags=data.get("tags", []),
                version=1,
                created_by=author_id,
                created_by_email=author_email,
                updated_by=author_id,
                created_at=now,
                updated_at=now,
            )
            session.add(prompt)

            # Store initial version entry
            version_entry = AIPromptVersion(
                id=str(uuid.uuid4()),
                prompt_id=prompt_id,
                version=1,
                content=prompt.content,
                variables=prompt.variables,
                change_notes="Initial version",
                updated_by=author_id,
                updated_at=now,
            )
            session.add(version_entry)

            await session.commit()

            logger.info(f"Created prompt template {prompt_id}: {prompt.name}")
            return self._prompt_to_dict(prompt)

    async def update_prompt(
        self,
        prompt_id: str,
        data: Dict[str, Any],
        author_id: str,
        author_email: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Update an existing prompt template with version tracking.

        A new version entry is created before the main record is updated.
        The version number is incremented.

        Args:
            prompt_id: The prompt template ID.
            data: Fields to update.
            author_id: User ID of the editor.
            author_email: Email of the editor.

        Returns:
            The updated prompt dictionary, or None if not found.
        """
        async with async_session() as session:
            result = await session.execute(
                select(AIPrompt).where(AIPrompt.id == prompt_id)
            )
            prompt = result.scalar_one_or_none()

            if not prompt:
                return None

            now = datetime.now(timezone.utc)
            new_version = prompt.version + 1

            # Archive the current state as a version entry
            version_entry = AIPromptVersion(
                id=str(uuid.uuid4()),
                prompt_id=prompt_id,
                version=prompt.version,
                content=prompt.content or "",
                variables=prompt.variables or [],
                change_notes=data.get("change_notes", ""),
                updated_by=prompt.updated_by,
                updated_at=prompt.updated_at,
            )
            session.add(version_entry)

            # Apply updates
            for field in ("name", "description", "content", "category", "status", "variables", "tags"):
                if field in data and data[field] is not None:
                    setattr(prompt, field, data[field])

            prompt.version = new_version
            prompt.updated_by = author_id
            prompt.updated_at = now

            await session.commit()

            logger.info(f"Updated prompt template {prompt_id} to version {new_version}")
            return self._prompt_to_dict(prompt)

    async def delete_prompt(self, prompt_id: str) -> bool:
        """
        Delete a prompt template and all its version history.

        Args:
            prompt_id: The prompt template ID.

        Returns:
            True if deleted, False if not found.
        """
        async with async_session() as session:
            result = await session.execute(
                select(AIPrompt).where(AIPrompt.id == prompt_id)
            )
            prompt = result.scalar_one_or_none()

            if not prompt:
                return False

            await session.delete(prompt)
            await session.commit()

            logger.info(f"Deleted prompt template {prompt_id}: {prompt.name}")
            return True

    async def get_history(self, prompt_id: str) -> List[Dict[str, Any]]:
        """
        Get the version history for a prompt template.

        Args:
            prompt_id: The prompt template ID.

        Returns:
            List of version entry dictionaries, sorted by version descending.
        """
        async with async_session() as session:
            result = await session.execute(
                select(AIPromptVersion)
                .where(AIPromptVersion.prompt_id == prompt_id)
                .order_by(AIPromptVersion.version.desc())
            )
            versions = result.scalars().all()
            return [
                {
                    "version": v.version,
                    "content": v.content,
                    "variables": v.variables,
                    "updated_at": v.updated_at.isoformat() if v.updated_at else None,
                    "updated_by": v.updated_by,
                    "change_notes": v.change_notes,
                }
                for v in versions
            ]

    @staticmethod
    def _prompt_to_dict(prompt: AIPrompt) -> Dict[str, Any]:
        """Convert an AIPrompt ORM instance to a dictionary."""
        return {
            "id": prompt.id,
            "name": prompt.name,
            "description": prompt.description,
            "content": prompt.content,
            "category": prompt.category,
            "status": prompt.status,
            "variables": prompt.variables or [],
            "tags": prompt.tags or [],
            "version": prompt.version,
            "created_at": prompt.created_at.isoformat() if prompt.created_at else None,
            "updated_at": prompt.updated_at.isoformat() if prompt.updated_at else None,
            "created_by": prompt.created_by,
            "created_by_email": prompt.created_by_email,
            "updated_by": prompt.updated_by,
        }


# Global singleton
prompt_service = PromptService()
