"""User service for PostgreSQL CRUD operations via SQLAlchemy async."""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update, delete, func, asc, desc
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.user import User, UserDevice, UserPreference
from shared.libraries.db.connection import async_session

from src.models.user import (
    UserProfile,
    CreateUserRequest,
    UpdateUserRequest,
    AdminUpdateUserRequest,
)
from src.models.admin import BulkActionResult

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Allowed sort columns (whitelist to prevent SQL injection via sort_by param)
# ---------------------------------------------------------------------------
_SORT_COLUMNS = {
    "created_at": User.created_at,
    "updated_at": User.updated_at,
    "display_name": User.display_name,
    "email": User.email,
    "last_active_at": User.last_active_at,
}


class UserService:
    """Service layer for user profile management backed by PostgreSQL."""

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_user_profile(row: User) -> UserProfile:
        """Convert a SQLAlchemy User row to a Pydantic UserProfile."""
        return UserProfile(
            id=row.id,
            email=row.email,
            display_name=row.display_name or "",
            fitness_level=row.fitness_level or "beginner",
            fitness_goals=row.fitness_goals or [],
            registration_status=row.registration_status,
            subscription_tier=row.subscription_tier,
            is_active=row.is_active,
            role=row.role,
            email_verified=row.email_verified,
            approved_by=row.approved_by,
            approved_at=row.approved_at,
            declined_at=row.declined_at,
            decline_reason=row.decline_reason,
            decline_notes=row.decline_notes,
            welcome_note=row.welcome_note,
            last_active_at=row.last_active_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
            device_type=row.device_type,
            device_id=row.device_id,
            height=float(row.height) if row.height is not None else None,
            weight=float(row.weight) if row.weight is not None else None,
            date_of_birth=row.date_of_birth,
            gender=row.gender,
            photo_url=row.photo_url,
            medical_conditions=row.medical_conditions or [],
            injuries=row.injuries or [],
            allergies=row.allergies or [],
            dietary_restrictions=row.dietary_restrictions or [],
        )

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    async def create_user(
        self, user_id: str, email: str, request: CreateUserRequest
    ) -> UserProfile:
        """Create a new user profile in PostgreSQL."""
        async with async_session() as session:
            # Check if user already exists
            result = await session.execute(select(User).where(User.id == user_id))
            existing = result.scalar_one_or_none()
            if existing is not None:
                logger.warning(f"User {user_id} already exists")
                return self._row_to_user_profile(existing)

            now = datetime.now(timezone.utc)
            new_user = User(
                id=user_id,
                email=email,
                display_name=request.display_name,
                fitness_level=request.fitness_level.value,
                fitness_goals=request.fitness_goals,
                registration_status="pending",
                subscription_tier="free",
                is_active=False,
                role="user",
                email_verified=False,
                device_type=request.device_type,
                device_id=request.device_id,
                created_at=now,
                updated_at=now,
            )

            session.add(new_user)
            await session.commit()
            await session.refresh(new_user)

            logger.info(f"Created user profile for {user_id}")
            return self._row_to_user_profile(new_user)

    async def get_user(self, user_id: str) -> Optional[UserProfile]:
        """Retrieve a user profile from PostgreSQL."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            return self._row_to_user_profile(row)

    async def update_user(
        self, user_id: str, request: UpdateUserRequest
    ) -> Optional[UserProfile]:
        """Update an existing user profile in PostgreSQL."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            update_data = request.model_dump(exclude_none=True)
            update_data["updated_at"] = datetime.now(timezone.utc)

            # Convert enums / Pydantic special types to plain values for SQLAlchemy
            for key, val in list(update_data.items()):
                if hasattr(val, "value"):
                    update_data[key] = val.value
                # Handle HttpUrl (Pydantic Url type) - convert to string
                if hasattr(val, "unicode_string"):
                    update_data[key] = str(val)

            await session.execute(
                update(User).where(User.id == user_id).values(**update_data)
            )
            await session.commit()

            # Re-fetch to return the updated state
            result = await session.execute(select(User).where(User.id == user_id))
            updated_row = result.scalar_one_or_none()

            logger.info(f"Updated user profile for {user_id}")
            return self._row_to_user_profile(updated_row)

    async def admin_update_user(
        self, user_id: str, request: AdminUpdateUserRequest
    ) -> Optional[UserProfile]:
        """Admin update: can change role, subscription_tier, device info, display_name."""
        valid_roles = {"user", "admin", "super_admin"}
        valid_tiers = {"free", "premium", "enterprise"}

        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            update_data = request.model_dump(exclude_none=True)
            if "role" in update_data and update_data["role"] not in valid_roles:
                raise ValueError(f"Invalid role: {update_data['role']}")
            if "subscription_tier" in update_data and update_data["subscription_tier"] not in valid_tiers:
                raise ValueError(f"Invalid subscription tier: {update_data['subscription_tier']}")

            update_data["updated_at"] = datetime.now(timezone.utc)

            await session.execute(
                update(User).where(User.id == user_id).values(**update_data)
            )
            await session.commit()

            result = await session.execute(select(User).where(User.id == user_id))
            updated_row = result.scalar_one_or_none()

            logger.info(f"Admin updated user {user_id}: {list(update_data.keys())}")
            return self._row_to_user_profile(updated_row)

    async def soft_delete_user(self, user_id: str) -> bool:
        """Soft delete a user by marking them inactive."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return False

            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(
                    is_active=False,
                    registration_status="deleted",
                    updated_at=datetime.now(timezone.utc),
                )
            )
            await session.commit()
            logger.info(f"Soft deleted user {user_id}")
            return True

    async def hard_delete_user(self, user_id: str) -> bool:
        """Permanently delete a user and all related data from the database."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return False

            # Delete related records first
            await session.execute(
                delete(UserPreference).where(UserPreference.user_id == user_id)
            )
            await session.execute(
                delete(UserDevice).where(UserDevice.user_id == user_id)
            )
            await session.execute(
                delete(User).where(User.id == user_id)
            )
            await session.commit()
            logger.info(f"Permanently deleted user {user_id} and related data")
            return True

    async def list_users(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None,
        subscription_tier: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple:
        """
        List users with filtering, search, sorting, and pagination.

        Returns (users, total_count).
        """
        async with async_session() as session:
            # Base queries
            query = select(User)
            count_query = select(func.count()).select_from(User)

            # Filters
            if status:
                query = query.where(User.registration_status == status)
                count_query = count_query.where(User.registration_status == status)
            if subscription_tier:
                query = query.where(User.subscription_tier == subscription_tier)
                count_query = count_query.where(
                    User.subscription_tier == subscription_tier
                )

            # Search (ILIKE for case-insensitive partial match)
            if search:
                search_filter = (
                    User.display_name.ilike(f"%{search}%")
                    | User.email.ilike(f"%{search}%")
                )
                query = query.where(search_filter)
                count_query = count_query.where(search_filter)

            # Total count (before pagination)
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0

            # Sorting
            sort_col = _SORT_COLUMNS.get(sort_by, User.created_at)
            order_func = desc if sort_order == "desc" else asc
            query = query.order_by(order_func(sort_col))

            # Pagination
            query = query.offset((page - 1) * limit).limit(limit)

            result = await session.execute(query)
            rows = result.scalars().all()

            users = [self._row_to_user_profile(r) for r in rows]
            return users, total

    async def get_pending_users(self, page: int = 1, limit: int = 20) -> tuple:
        """Get users with pending registration status."""
        return await self.list_users(
            page=page,
            limit=limit,
            status="pending",
            sort_by="created_at",
            sort_order="asc",
        )

    async def get_pending_count(self) -> int:
        """Get count of users with pending registration status."""
        async with async_session() as session:
            result = await session.execute(
                select(func.count())
                .select_from(User)
                .where(User.registration_status == "pending")
            )
            return result.scalar() or 0

    # ------------------------------------------------------------------
    # Registration approval / decline
    # ------------------------------------------------------------------
    async def approve_registration(
        self,
        user_id: str,
        admin_id: str,
        welcome_note: Optional[str] = None,
    ) -> Optional[UserProfile]:
        """Approve a user's registration."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            now = datetime.now(timezone.utc)
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(
                    registration_status="active",
                    is_active=True,
                    approved_at=now,
                    approved_by=admin_id,
                    welcome_note=welcome_note,
                    updated_at=now,
                )
            )
            await session.commit()

            # Re-fetch to return the updated state
            result = await session.execute(select(User).where(User.id == user_id))
            updated_row = result.scalar_one_or_none()

            logger.info(f"Admin {admin_id} approved registration for user {user_id}")
            return self._row_to_user_profile(updated_row)

    async def decline_registration(
        self,
        user_id: str,
        admin_id: str,
        reason: str,
        notes: Optional[str] = None,
    ) -> Optional[UserProfile]:
        """Decline a user's registration."""
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            now = datetime.now(timezone.utc)
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(
                    registration_status="declined",
                    declined_at=now,
                    decline_reason=reason,
                    decline_notes=notes,
                    updated_at=now,
                )
            )
            await session.commit()

            # Re-fetch to return the updated state
            result = await session.execute(select(User).where(User.id == user_id))
            updated_row = result.scalar_one_or_none()

            logger.info(f"Admin {admin_id} declined registration for user {user_id}")
            return self._row_to_user_profile(updated_row)

    # ------------------------------------------------------------------
    # Bootstrap (first-time production setup)
    # ------------------------------------------------------------------
    async def bootstrap_admin(self, user_id: str) -> Optional[UserProfile]:
        """
        Promote a user to super_admin if no active super_admins exist.

        Used for first-time production setup only.
        Returns None if super_admins already exist (bootstrap already done).
        """
        async with async_session() as session:
            # Check if any active super_admin exists
            result = await session.execute(
                select(func.count())
                .select_from(User)
                .where(
                    User.role == "super_admin",
                    User.is_active == True,
                )
            )
            admin_count = result.scalar() or 0
            if admin_count > 0:
                return None  # Bootstrap already completed

            # Verify the calling user exists
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            # Promote to super_admin + activate
            now = datetime.now(timezone.utc)
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(
                    role="super_admin",
                    registration_status="active",
                    is_active=True,
                    approved_at=now,
                    approved_by="system-bootstrap",
                    updated_at=now,
                )
            )
            await session.commit()

            # Set Firebase custom claims so the JWT reflects the new role
            from firebase_admin import auth

            try:
                auth.set_custom_user_claims(user_id, {"role": "super_admin"})
                logger.info(f"Set Firebase custom claims for bootstrap admin {user_id}")
            except Exception as e:
                logger.warning(f"Failed to set Firebase custom claims: {e}")

            # Re-fetch to return the updated state
            result = await session.execute(select(User).where(User.id == user_id))
            updated_row = result.scalar_one_or_none()

            logger.info(f"Bootstrap: promoted user {user_id} to super_admin")
            return self._row_to_user_profile(updated_row)

    # ------------------------------------------------------------------
    # Bulk operations
    # ------------------------------------------------------------------
    async def bulk_approve(
        self, user_ids: list[str], admin_id: str
    ) -> BulkActionResult:
        """Bulk approve multiple user registrations."""
        successful = 0
        failed = 0
        errors = []

        for uid in user_ids:
            try:
                result = await self.approve_registration(uid, admin_id)
                if result:
                    successful += 1
                else:
                    failed += 1
                    errors.append({"user_id": uid, "error": "User not found"})
            except Exception as e:
                failed += 1
                errors.append({"user_id": uid, "error": str(e)})
                logger.error(f"Failed to approve user {uid}: {e}")

        return BulkActionResult(
            total=len(user_ids),
            successful=successful,
            failed=failed,
            errors=errors,
        )

    async def bulk_decline(
        self, user_ids: list[str], admin_id: str, reason: str
    ) -> BulkActionResult:
        """Bulk decline multiple user registrations."""
        successful = 0
        failed = 0
        errors = []

        for uid in user_ids:
            try:
                result = await self.decline_registration(uid, admin_id, reason)
                if result:
                    successful += 1
                else:
                    failed += 1
                    errors.append({"user_id": uid, "error": "User not found"})
            except Exception as e:
                failed += 1
                errors.append({"user_id": uid, "error": str(e)})
                logger.error(f"Failed to decline user {uid}: {e}")

        return BulkActionResult(
            total=len(user_ids),
            successful=successful,
            failed=failed,
            errors=errors,
        )

    # ------------------------------------------------------------------
    # GDPR data export
    # ------------------------------------------------------------------
    async def export_user_data(self, user_id: str) -> Optional[dict]:
        """
        Export all user data for GDPR compliance.

        Gathers profile, preferences, and device data (excluding sensitive tokens).
        """
        async with async_session() as session:
            result = await session.execute(select(User).where(User.id == user_id))
            row = result.scalar_one_or_none()
            if row is None:
                return None

            # Build user data dict
            user_data: dict = {
                "id": row.id,
                "email": row.email,
                "display_name": row.display_name,
                "fitness_level": row.fitness_level,
                "fitness_goals": row.fitness_goals,
                "registration_status": row.registration_status,
                "subscription_tier": row.subscription_tier,
                "is_active": row.is_active,
                "role": row.role,
                "email_verified": row.email_verified,
                "approved_by": row.approved_by,
                "approved_at": row.approved_at.isoformat() if row.approved_at else None,
                "declined_at": row.declined_at.isoformat() if row.declined_at else None,
                "decline_reason": row.decline_reason,
                "decline_notes": row.decline_notes,
                "welcome_note": row.welcome_note,
                "medical_conditions": row.medical_conditions,
                "injuries": row.injuries,
                "allergies": row.allergies,
                "dietary_restrictions": row.dietary_restrictions,
                "last_active_at": (
                    row.last_active_at.isoformat() if row.last_active_at else None
                ),
                "created_at": (
                    row.created_at.isoformat() if row.created_at else None
                ),
                "updated_at": (
                    row.updated_at.isoformat() if row.updated_at else None
                ),
            }

            # Get preferences
            prefs_result = await session.execute(
                select(UserPreference).where(UserPreference.user_id == user_id)
            )
            prefs_row = prefs_result.scalar_one_or_none()
            if prefs_row is not None:
                user_data["preferences"] = {
                    "user_id": prefs_row.user_id,
                    "notifications": prefs_row.notifications,
                    "privacy": prefs_row.privacy,
                    "display": prefs_row.display,
                    "updated_at": (
                        prefs_row.updated_at.isoformat()
                        if prefs_row.updated_at
                        else None
                    ),
                }

            # Get devices (strip sensitive token data)
            devices_result = await session.execute(
                select(UserDevice).where(UserDevice.user_id == user_id)
            )
            devices = []
            for dev in devices_result.scalars().all():
                devices.append(
                    {
                        "id": dev.id,
                        "user_id": dev.user_id,
                        "provider": dev.provider,
                        "provider_user_id": dev.provider_user_id,
                        "scopes": dev.scopes,
                        "is_active": dev.is_active,
                        "last_sync_at": (
                            dev.last_sync_at.isoformat()
                            if dev.last_sync_at
                            else None
                        ),
                        "created_at": (
                            dev.created_at.isoformat() if dev.created_at else None
                        ),
                        "updated_at": (
                            dev.updated_at.isoformat() if dev.updated_at else None
                        ),
                        # access_token, refresh_token, token_expiry intentionally excluded
                    }
                )
            user_data["devices"] = devices

            return user_data


# Singleton instance
user_service = UserService()
