"""Health summary and trend aggregation service."""

from datetime import datetime, date as date_type, timedelta, timezone
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.device import (
    DailyActivity, Heartrate, SleepDaily, WeightLog,
)
from shared.libraries.db.models.health import HealthSummary as HealthSummaryDB
from src.models.health import (
    HealthMetric,
    HealthMetricType,
    HealthSummary,
    TrendDataPoint,
    TrendResponse,
    TrendStatistics,
)
from src.services.health_service import HealthService
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SummaryService:
    """Service for generating health summaries and trend analysis.

    Aggregates raw health metrics into daily summaries and computes
    trend statistics over configurable time periods.

    Uses the health_summaries table with PostgreSQL UPSERT for caching.
    """

    def __init__(self, health_service: Optional[HealthService] = None):
        self._health_service = health_service or HealthService()

    async def get_summary(
        self,
        user_id: str,
        session: AsyncSession,
        date: Optional[str] = None,
        period: str = "daily",
    ) -> HealthSummary:
        """Get or compute a health summary for a given date and period.

        First attempts to load a cached summary from PostgreSQL. If not
        found, computes the summary from raw metrics.

        Args:
            user_id: The user's unique identifier.
            session: Async database session.
            date: Date string in YYYY-MM-DD format. Defaults to today.
            period: Aggregation period (daily, weekly, monthly).

        Returns:
            HealthSummary with aggregated metric data.
        """
        if date is None:
            date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        logger.info(
            "Getting health summary",
            user_id=user_id,
            date=date,
            period=period,
        )

        # Always recompute from device fact tables (30-day averages change daily)
        target_date = datetime.strptime(date, "%Y-%m-%d").date()

        # Compute summary from raw metrics
        summary = await self._compute_summary(user_id, date, period, session)

        # Cache the computed summary via UPSERT
        try:
            summary_data = summary.model_dump()
            upsert_stmt = insert(HealthSummaryDB).values(
                user_id=user_id,
                date=target_date,
                period=period,
                steps=summary_data["steps"],
                calories=summary_data["calories"],
                sleep=summary_data["sleep"],
                heart_rate=summary_data["heart_rate"],
                active_minutes=summary_data["active_minutes"],
                weight=summary_data.get("weight") or {},
            )
            upsert_stmt = upsert_stmt.on_conflict_do_update(
                constraint="uq_health_summary",
                set_={
                    "steps": upsert_stmt.excluded.steps,
                    "calories": upsert_stmt.excluded.calories,
                    "sleep": upsert_stmt.excluded.sleep,
                    "heart_rate": upsert_stmt.excluded.heart_rate,
                    "active_minutes": upsert_stmt.excluded.active_minutes,
                    "weight": upsert_stmt.excluded.weight,
                },
            )
            await session.execute(upsert_stmt)
            await session.commit()
            logger.info("Cached computed summary", user_id=user_id, date=date)
        except Exception as e:
            await session.rollback()
            logger.warning(
                "Failed to cache summary",
                user_id=user_id,
                date=date,
                error=str(e),
            )

        return summary

    async def _compute_summary(
        self, user_id: str, date: str, period: str, session: AsyncSession
    ) -> HealthSummary:
        """Compute a health summary from device fact tables.

        Averages metrics over the last 30 days for consistency with the
        Health Data Explorer view. Weight uses the most recent value.
        """
        from sqlalchemy import func as sa_func

        target_date = datetime.strptime(date, "%Y-%m-%d").date()
        start_date = target_date - timedelta(days=29)  # 30-day window

        # ── Steps, Calories, Active Minutes: 30-day average ──
        steps_data = {"total": 0, "goal": 10000, "goal_percentage": 0}
        calories_data = {"active": 0, "total": 0, "goal": 2000}
        active_data = {"total": 0, "goal": 30}

        stmt = select(DailyActivity).where(
            and_(
                DailyActivity.user_id == user_id,
                DailyActivity.activity_date.between(start_date, target_date),
            )
        )
        result = await session.execute(stmt)
        activities = result.scalars().all()

        if activities:
            n = len(activities)
            avg_steps = round(sum(a.total_steps or 0 for a in activities) / n)
            avg_cals = round(sum(a.calories or 0 for a in activities) / n)
            avg_active = round(
                sum(
                    (a.very_active_minutes or 0)
                    + (a.fairly_active_minutes or 0)
                    + (a.lightly_active_minutes or 0)
                    for a in activities
                )
                / n
            )
            steps_data = {
                "total": avg_steps,
                "goal": 10000,
                "goal_percentage": round(min(avg_steps / 10000 * 100, 100), 1) if avg_steps else 0,
            }
            calories_data = {"active": avg_cals, "total": avg_cals, "goal": 2000}
            active_data = {"total": avg_active, "goal": 30}

        # ── Heart Rate: 30-day average ──
        heart_rate_data = {"resting": 0, "average": 0, "max": 0}
        hr_start = datetime(start_date.year, start_date.month, start_date.day)
        hr_end = datetime(target_date.year, target_date.month, target_date.day) + timedelta(days=1)

        stmt = select(Heartrate.bpm).where(
            and_(
                Heartrate.user_id == user_id,
                Heartrate.recorded_at >= hr_start,
                Heartrate.recorded_at < hr_end,
            )
        )
        result = await session.execute(stmt)
        hr_values = [row[0] for row in result.all()]

        if hr_values:
            heart_rate_data = {
                "resting": min(hr_values),
                "average": round(sum(hr_values) / len(hr_values)),
                "max": max(hr_values),
            }

        # ── Sleep: 30-day average ──
        sleep_data = {"duration_minutes": 0, "quality_score": 0}
        stmt = select(SleepDaily).where(
            and_(
                SleepDaily.user_id == user_id,
                SleepDaily.sleep_day.between(start_date, target_date),
            )
        )
        result = await session.execute(stmt)
        sleep_recs = result.scalars().all()

        if sleep_recs:
            avg_sleep_min = round(
                sum(s.total_minutes_asleep or 0 for s in sleep_recs) / len(sleep_recs)
            )
            total_bed = sum(s.total_time_in_bed or 0 for s in sleep_recs)
            total_asleep = sum(s.total_minutes_asleep or 0 for s in sleep_recs)
            quality = round(total_asleep / total_bed * 100, 1) if total_bed > 0 else 0
            sleep_data = {
                "duration_minutes": avg_sleep_min,
                "quality_score": quality,
            }

        # ── Weight: most recent ──
        weight_data = None
        stmt = (
            select(WeightLog)
            .where(WeightLog.user_id == user_id)
            .order_by(WeightLog.recorded_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        weight_rec = result.scalar_one_or_none()

        if weight_rec:
            weight_data = {
                "value": float(weight_rec.weight_kg),
                "unit": "kg",
            }

        return HealthSummary(
            user_id=user_id,
            date=date,
            period=period,
            steps=steps_data,
            calories=calories_data,
            sleep=sleep_data,
            heart_rate=heart_rate_data,
            active_minutes=active_data,
            weight=weight_data,
        )

    async def get_trends(
        self,
        user_id: str,
        metric_type: str,
        session: AsyncSession,
        period: str = "30d",
        aggregation: str = "daily",
    ) -> TrendResponse:
        """Calculate trends for a specific metric over a time period.

        Args:
            user_id: The user's unique identifier.
            metric_type: The metric type to analyze (e.g., "steps").
            session: Async database session.
            period: Time period string (e.g., "7d", "30d", "90d").
            aggregation: How to aggregate data ("daily" or "weekly").

        Returns:
            TrendResponse with data points and statistics.
        """
        logger.info(
            "Calculating health trends",
            user_id=user_id,
            metric_type=metric_type,
            period=period,
            aggregation=aggregation,
        )

        # Parse period to determine date range
        days = self._parse_period_days(period)
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)

        # Get raw metrics for the period
        metrics = await self._health_service.get_metrics_for_date_range(
            user_id, metric_type, start_date, end_date, session
        )

        # Aggregate by day or week
        data_points = self._aggregate_data_points(metrics, aggregation)

        # Calculate statistics
        statistics = self._calculate_statistics(data_points)

        return TrendResponse(
            metric_type=metric_type,
            period=period,
            aggregation=aggregation,
            data_points=data_points,
            statistics=statistics,
        )

    def _parse_period_days(self, period: str) -> int:
        """Parse a period string like '30d' into number of days."""
        period = period.strip().lower()
        if period.endswith("d"):
            try:
                return int(period[:-1])
            except ValueError:
                return 30
        elif period.endswith("w"):
            try:
                return int(period[:-1]) * 7
            except ValueError:
                return 30
        elif period.endswith("m"):
            try:
                return int(period[:-1]) * 30
            except ValueError:
                return 30
        return 30

    def _aggregate_data_points(
        self, metrics: list[HealthMetric], aggregation: str
    ) -> list[TrendDataPoint]:
        """Aggregate metrics into daily or weekly data points."""
        if not metrics:
            return []

        # Group by date
        daily_groups: dict[str, list[float]] = {}
        daily_sources: dict[str, set[str]] = {}

        for metric in metrics:
            date_key = metric.timestamp.strftime("%Y-%m-%d")
            if date_key not in daily_groups:
                daily_groups[date_key] = []
                daily_sources[date_key] = set()
            daily_groups[date_key].append(metric.value)
            daily_sources[date_key].add(metric.source.value if hasattr(metric.source, 'value') else str(metric.source))

        if aggregation == "weekly":
            # Aggregate daily groups into weekly
            weekly_groups: dict[str, list[float]] = {}
            for date_str, values in sorted(daily_groups.items()):
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                # Use Monday as week start
                week_start = dt - timedelta(days=dt.weekday())
                week_key = week_start.strftime("%Y-%m-%d")
                if week_key not in weekly_groups:
                    weekly_groups[week_key] = []
                weekly_groups[week_key].extend(values)

            return [
                TrendDataPoint(
                    date=date_key,
                    value=round(sum(values) / len(values), 2),
                )
                for date_key, values in sorted(weekly_groups.items())
            ]

        # Daily aggregation (sum for steps/calories/active_minutes, average for others)
        return [
            TrendDataPoint(
                date=date_key,
                value=round(sum(values), 2),
                source=", ".join(daily_sources.get(date_key, set())) or None,
            )
            for date_key, values in sorted(daily_groups.items())
        ]

    def _calculate_statistics(
        self, data_points: list[TrendDataPoint]
    ) -> TrendStatistics:
        """Calculate trend statistics from data points."""
        if not data_points:
            return TrendStatistics()

        values = [dp.value for dp in data_points]
        avg = round(sum(values) / len(values), 2)
        min_val = round(min(values), 2)
        max_val = round(max(values), 2)

        # Calculate trend direction
        trend = "stable"
        trend_percentage = 0.0

        if len(values) >= 2:
            first_half = values[: len(values) // 2]
            second_half = values[len(values) // 2 :]

            first_avg = sum(first_half) / len(first_half)
            second_avg = sum(second_half) / len(second_half)

            if first_avg > 0:
                trend_percentage = round(
                    ((second_avg - first_avg) / first_avg) * 100, 2
                )

            if trend_percentage > 5:
                trend = "increasing"
            elif trend_percentage < -5:
                trend = "decreasing"
            else:
                trend = "stable"

        return TrendStatistics(
            average=avg,
            min_val=min_val,
            max_val=max_val,
            trend=trend,
            trend_percentage=trend_percentage,
        )
