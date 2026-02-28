"""
Analytics Service
AI Fitness Coach Platform - Admin Service

Provides aggregated analytics data by querying PostgreSQL via SQLAlchemy.
Includes dashboard overview metrics and time-series data for user growth
and AI response performance.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import select, func, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.user import User as UserDB
from shared.libraries.db.models.rule import Rule as RuleDB
from shared.libraries.db.models.audit import AIInteraction as AIInteractionDB

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for computing analytics from PostgreSQL data."""

    def __init__(self):
        pass

    async def get_overview(self, session: AsyncSession) -> Dict[str, Any]:
        """
        Get dashboard overview statistics.

        Aggregates counts from PostgreSQL tables to produce:
        - totalUsers: number of rows in the users table.
        - activeUsers: users with is_active == True.
        - pendingRegistrations: users with registration_status in ('pending', 'pending_approval').
        - totalRules: total rules in the rules table.
        - activeRules: rules with status == 'active'.
        - aiResponseAvg: average AI response time from recent interactions.

        Args:
            session: AsyncSession for database operations.

        Returns:
            Dictionary of overview metrics.
        """
        # User metrics
        total_users = 0
        active_users = 0
        pending_registrations = 0

        try:
            # Exclude soft-deleted users from all counts
            not_deleted = UserDB.registration_status != "deleted"

            total_q = select(func.count(UserDB.id)).where(not_deleted)
            total_users = (await session.execute(total_q)).scalar() or 0

            active_q = select(func.count(UserDB.id)).where(
                UserDB.is_active == True, not_deleted
            )
            active_users = (await session.execute(active_q)).scalar() or 0

            pending_q = select(func.count(UserDB.id)).where(
                UserDB.registration_status.in_(["pending", "pending_approval"])
            )
            pending_registrations = (await session.execute(pending_q)).scalar() or 0
        except Exception as e:
            logger.error(f"Failed to query users table: {e}")

        # Rules metrics
        total_rules = 0
        active_rules = 0

        try:
            total_rules_q = select(func.count(RuleDB.id))
            total_rules = (await session.execute(total_rules_q)).scalar() or 0

            active_rules_q = select(func.count(RuleDB.id)).where(
                RuleDB.status == "active"
            )
            active_rules = (await session.execute(active_rules_q)).scalar() or 0
        except Exception as e:
            logger.error(f"Failed to query rules table: {e}")

        # AI response average from recent interactions (last 7 days)
        ai_response_avg = 0.0
        total_interactions = 0

        try:
            cutoff = datetime.now(timezone.utc) - timedelta(days=7)

            count_q = select(func.count(AIInteractionDB.id)).where(
                AIInteractionDB.created_at >= cutoff
            )
            total_interactions = (await session.execute(count_q)).scalar() or 0

            if total_interactions > 0:
                avg_q = select(func.avg(AIInteractionDB.response_time_ms)).where(
                    AIInteractionDB.created_at >= cutoff
                )
                avg_val = (await session.execute(avg_q)).scalar()
                ai_response_avg = round(float(avg_val), 2) if avg_val else 0.0
        except Exception as e:
            logger.debug(f"Failed to query ai_interactions table: {e}")

        return {
            "totalUsers": total_users,
            "activeUsers": active_users,
            "pendingRegistrations": pending_registrations,
            "totalRules": total_rules,
            "activeRules": active_rules,
            "totalInteractions": total_interactions,
            "aiResponseAvg": ai_response_avg,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def get_time_series(
        self, session: AsyncSession, period: str = "30d"
    ) -> Dict[str, Any]:
        """
        Get time-series data for user growth and AI response times.

        Uses SQL date aggregation to build daily data points for the
        requested period.

        Args:
            session: AsyncSession for database operations.
            period: Time period string ('7d', '30d', or '90d').

        Returns:
            Dictionary with userGrowth and aiResponseTime data point lists.
        """
        # Parse period
        period_days = 30
        if period == "7d":
            period_days = 7
        elif period == "90d":
            period_days = 90

        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=period_days)

        # -------------------------------------------------------------------
        # User growth: count new users grouped by creation date
        # -------------------------------------------------------------------
        user_growth: List[Dict[str, Any]] = []
        user_counts_by_date: Dict[str, int] = {}

        try:
            user_q = (
                select(
                    cast(UserDB.created_at, Date).label("day"),
                    func.count(UserDB.id).label("cnt"),
                )
                .where(UserDB.created_at >= start_date)
                .group_by(cast(UserDB.created_at, Date))
                .order_by(cast(UserDB.created_at, Date))
            )
            rows = (await session.execute(user_q)).all()
            for row in rows:
                user_counts_by_date[str(row.day)] = row.cnt
        except Exception as e:
            logger.error(f"Failed to query users for time series: {e}")

        # -------------------------------------------------------------------
        # AI response times: average response_time_ms grouped by date
        # -------------------------------------------------------------------
        ai_response_data: List[Dict[str, Any]] = []
        ai_by_date: Dict[str, Dict[str, Any]] = {}

        try:
            ai_q = (
                select(
                    cast(AIInteractionDB.created_at, Date).label("day"),
                    func.avg(AIInteractionDB.response_time_ms).label("avg_ms"),
                    func.count(AIInteractionDB.id).label("cnt"),
                )
                .where(AIInteractionDB.created_at >= start_date)
                .group_by(cast(AIInteractionDB.created_at, Date))
                .order_by(cast(AIInteractionDB.created_at, Date))
            )
            rows = (await session.execute(ai_q)).all()
            for row in rows:
                ai_by_date[str(row.day)] = {
                    "avg_ms": round(float(row.avg_ms), 2) if row.avg_ms else 0.0,
                    "count": row.cnt,
                }
        except Exception as e:
            logger.debug(f"Failed to query ai_interactions for time series: {e}")

        # -------------------------------------------------------------------
        # Build daily data points (fill in zeroes for missing days)
        # -------------------------------------------------------------------
        for day_offset in range(period_days):
            day = start_date + timedelta(days=day_offset)
            day_label = day.strftime("%Y-%m-%d")

            user_growth.append({
                "date": day_label,
                "newUsers": user_counts_by_date.get(day_label, 0),
            })

            ai_day = ai_by_date.get(day_label, {})
            ai_response_data.append({
                "date": day_label,
                "avgResponseMs": ai_day.get("avg_ms", 0.0),
                "count": ai_day.get("count", 0),
            })

        return {
            "period": period,
            "startDate": start_date.strftime("%Y-%m-%d"),
            "endDate": now.strftime("%Y-%m-%d"),
            "userGrowth": user_growth,
            "aiResponseTime": ai_response_data,
        }


# Global singleton
analytics_service = AnalyticsService()
