"""
Conversation Service - PostgreSQL CRUD operations for chat conversations.

Manages conversation lifecycle: creation, message storage, retrieval,
and soft-deletion of chat sessions using SQLAlchemy async with PostgreSQL.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Tuple

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.chat import ChatSession, ChatMessage
from shared.libraries.db.models.coaching import CoachingRecommendation

logger = logging.getLogger(__name__)


class ConversationService:
    """Service for managing conversations and messages in PostgreSQL."""

    async def create_conversation(
        self, session: AsyncSession, user_id: str, title: str = None
    ) -> dict:
        """Create a new conversation in PostgreSQL.

        Args:
            session: SQLAlchemy async database session.
            user_id: The user's unique identifier.
            title: Optional conversation title (defaults to None).

        Returns:
            dict with the conversation data including the generated ID.
        """
        conv_id = f"conv_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        chat_session = ChatSession(
            id=conv_id,
            user_id=user_id,
            title=title,
            message_count=0,
            status="active",
            created_at=now,
            updated_at=now,
        )
        session.add(chat_session)
        await session.flush()

        return {
            "id": conv_id,
            "user_id": user_id,
            "title": title,
            "message_count": 0,
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }

    async def add_message(
        self,
        session: AsyncSession,
        conversation_id: str,
        role: str,
        content: str,
        content_type: str = "text",
        metadata: dict = None,
    ) -> dict:
        """Add a message to a conversation.

        Args:
            session: SQLAlchemy async database session.
            conversation_id: The conversation to add the message to.
            role: Message role ('user', 'assistant', or 'system').
            content: The message text content.
            content_type: Type of content ('text', 'voice', 'image').
            metadata: Optional metadata dict (model info, tokens, etc.).

        Returns:
            dict with the message data including the generated ID.
        """
        msg_id = f"msg_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        message = ChatMessage(
            id=msg_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            content_type=content_type,
            metadata_=metadata or {},
            created_at=now,
        )
        session.add(message)

        # Update conversation metadata: increment message_count atomically
        preview = content[:100] if content else None
        stmt = (
            update(ChatSession)
            .where(ChatSession.id == conversation_id)
            .values(
                message_count=ChatSession.message_count + 1,
                updated_at=now,
                last_message_preview=preview,
            )
        )
        await session.execute(stmt)
        await session.flush()

        return {
            "id": msg_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "content_type": content_type,
            "metadata": metadata or {},
            "created_at": now,
        }

    async def get_conversations(
        self, session: AsyncSession, user_id: str, limit: int = 20, offset: int = 0
    ) -> Tuple[list, int]:
        """Get user's conversations with pagination.

        Args:
            session: SQLAlchemy async database session.
            user_id: The user's unique identifier.
            limit: Maximum number of conversations to return.
            offset: Number of conversations to skip.

        Returns:
            Tuple of (conversations list, total count).
        """
        # Get total count of active conversations for this user
        count_stmt = (
            select(func.count())
            .select_from(ChatSession)
            .where(ChatSession.user_id == user_id, ChatSession.status == "active")
        )
        total_result = await session.execute(count_stmt)
        total = total_result.scalar() or 0

        # Get paginated conversations ordered by most recently updated
        query = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id, ChatSession.status == "active")
            .order_by(ChatSession.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await session.execute(query)
        rows = result.scalars().all()

        conversations = []
        for row in rows:
            conversations.append(
                {
                    "id": row.id,
                    "user_id": row.user_id,
                    "title": row.title,
                    "message_count": row.message_count,
                    "last_message_preview": row.last_message_preview,
                    "status": row.status,
                    "created_at": row.created_at,
                    "updated_at": row.updated_at,
                }
            )

        return conversations, total

    async def get_conversation_messages(
        self, session: AsyncSession, conversation_id: str, limit: int = 50
    ) -> list:
        """Get messages for a conversation.

        Args:
            session: SQLAlchemy async database session.
            conversation_id: The conversation to retrieve messages from.
            limit: Maximum number of messages to return.

        Returns:
            List of message dicts ordered by creation time.
        """
        query = (
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at)
            .limit(limit)
        )
        result = await session.execute(query)
        rows = result.scalars().all()

        messages = []
        for row in rows:
            messages.append(
                {
                    "id": row.id,
                    "conversation_id": row.conversation_id,
                    "role": row.role,
                    "content": row.content,
                    "content_type": row.content_type,
                    "metadata": row.metadata_,
                    "created_at": row.created_at,
                }
            )

        return messages

    async def delete_conversations(
        self,
        session: AsyncSession,
        user_id: str,
        conversation_id: str = None,
        before_date: datetime = None,
    ) -> int:
        """Soft-delete conversations by setting status to 'deleted'.

        Args:
            session: SQLAlchemy async database session.
            user_id: The user's unique identifier.
            conversation_id: Optional specific conversation to delete.
            before_date: Optional date filter -- delete conversations before this date.

        Returns:
            Number of conversations deleted.
        """
        if conversation_id:
            stmt = (
                update(ChatSession)
                .where(
                    ChatSession.id == conversation_id,
                    ChatSession.user_id == user_id,
                )
                .values(status="deleted")
            )
            result = await session.execute(stmt)
            await session.flush()
            return result.rowcount
        else:
            stmt = (
                update(ChatSession)
                .where(
                    ChatSession.user_id == user_id,
                    ChatSession.status == "active",
                )
                .values(status="deleted")
            )
            if before_date:
                stmt = stmt.where(ChatSession.created_at < before_date)
            result = await session.execute(stmt)
            await session.flush()
            return result.rowcount

    async def store_recommendations(
        self,
        session: AsyncSession,
        user_id: str,
        conversation_id: str,
        message_id: str,
        recommendations: list[dict],
    ) -> list[dict]:
        """Store recommendations extracted from an AI coaching response.

        Args:
            session: SQLAlchemy async database session.
            user_id: The user's unique identifier.
            conversation_id: The conversation ID.
            message_id: The assistant message ID that generated these.
            recommendations: List of recommendation dicts with type, title, description, details.

        Returns:
            List of stored recommendation dicts including generated IDs.
        """
        stored = []
        now = datetime.now(timezone.utc)

        for rec in recommendations:
            rec_id = f"rec_{uuid.uuid4().hex[:12]}"
            obj = CoachingRecommendation(
                id=rec_id,
                user_id=user_id,
                conversation_id=conversation_id,
                message_id=message_id,
                type=rec.get("type", "workout"),
                title=rec.get("title", "Recommendation"),
                description=rec.get("description"),
                details=rec.get("details", {}),
                status="suggested",
                created_at=now,
            )
            session.add(obj)
            stored.append({
                "id": rec_id,
                "conversation_id": conversation_id,
                "message_id": message_id,
                "type": obj.type,
                "title": obj.title,
                "description": obj.description,
                "details": obj.details,
                "status": "suggested",
                "status_updated_at": None,
                "created_at": now,
            })

        await session.flush()
        return stored

    async def get_recommendations(
        self,
        session: AsyncSession,
        user_id: str,
        conversation_id: str = None,
        status: str = None,
    ) -> list[dict]:
        """Get recommendations for a user, optionally filtered.

        Args:
            session: SQLAlchemy async database session.
            user_id: The user's unique identifier.
            conversation_id: Optional filter by conversation.
            status: Optional filter by status.

        Returns:
            List of recommendation dicts.
        """
        stmt = (
            select(CoachingRecommendation)
            .where(CoachingRecommendation.user_id == user_id)
            .order_by(CoachingRecommendation.created_at.desc())
        )
        if conversation_id:
            stmt = stmt.where(CoachingRecommendation.conversation_id == conversation_id)
        if status:
            stmt = stmt.where(CoachingRecommendation.status == status)

        result = await session.execute(stmt)
        rows = result.scalars().all()

        return [
            {
                "id": r.id,
                "conversation_id": r.conversation_id,
                "message_id": r.message_id,
                "type": r.type,
                "title": r.title,
                "description": r.description,
                "details": r.details,
                "status": r.status,
                "status_updated_at": r.status_updated_at,
                "created_at": r.created_at,
            }
            for r in rows
        ]

    async def update_recommendation_status(
        self,
        session: AsyncSession,
        recommendation_id: str,
        user_id: str,
        new_status: str,
    ) -> dict | None:
        """Update the status of a recommendation.

        Args:
            session: SQLAlchemy async database session.
            recommendation_id: The recommendation to update.
            user_id: The user's unique identifier (for authorization).
            new_status: The new status value.

        Returns:
            Updated recommendation dict, or None if not found.
        """
        now = datetime.now(timezone.utc)
        stmt = (
            update(CoachingRecommendation)
            .where(
                CoachingRecommendation.id == recommendation_id,
                CoachingRecommendation.user_id == user_id,
            )
            .values(status=new_status, status_updated_at=now)
            .returning(CoachingRecommendation)
        )
        result = await session.execute(stmt)
        row = result.scalars().first()
        await session.flush()

        if not row:
            return None

        return {
            "id": row.id,
            "conversation_id": row.conversation_id,
            "message_id": row.message_id,
            "type": row.type,
            "title": row.title,
            "description": row.description,
            "details": row.details,
            "status": row.status,
            "status_updated_at": row.status_updated_at,
            "created_at": row.created_at,
        }


# Module-level singleton instance
conversation_service = ConversationService()
