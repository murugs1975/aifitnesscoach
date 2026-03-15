"""Device data ingestion service layer."""

import math
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select, func, delete, and_, cast, Date
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.device import (
    IngestionSource, DeviceType, UserDeviceLink,
    DailyActivity, HourlyActivity, MinuteActivity,
    SleepDaily, SleepMinute, Heartrate, WeightLog,
)
from shared.libraries.db.models.user import User
from src.models.device import (
    CreateIngestionSourceRequest, UpdateIngestionSourceRequest, IngestionSourceResponse,
    CreateDeviceTypeRequest, UpdateDeviceTypeRequest, DeviceTypeResponse,
    CreateUserDeviceRequest, UpdateUserDeviceRequest, UserDeviceResponse,
    DailyActivityResponse, CreateDailyActivityRequest, UpdateDailyActivityRequest,
    HourlyActivityResponse, CreateHourlyActivityRequest, UpdateHourlyActivityRequest,
    MinuteActivityResponse, CreateMinuteActivityRequest, UpdateMinuteActivityRequest,
    SleepDailyResponse, CreateSleepDailyRequest, UpdateSleepDailyRequest,
    SleepMinuteResponse, CreateSleepMinuteRequest, UpdateSleepMinuteRequest,
    HeartrateResponse, CreateHeartrateRequest, UpdateHeartrateRequest,
    WeightLogResponse, CreateWeightLogRequest, UpdateWeightLogRequest,
    PaginatedResponse, DataOverviewResponse, TableStats, UserDataSummaryResponse,
    HeartrateDailyAvg,
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


class DeviceService:
    """Service for managing device ingestion configuration and data queries."""

    # ── Ingestion Sources ───────────────────────────────────

    async def list_sources(
        self, session: AsyncSession, is_active: Optional[bool] = None
    ) -> list[IngestionSourceResponse]:
        stmt = select(IngestionSource)
        if is_active is not None:
            stmt = stmt.where(IngestionSource.is_active == is_active)
        stmt = stmt.order_by(IngestionSource.source_id)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [IngestionSourceResponse.model_validate(r) for r in rows]

    async def get_source(
        self, session: AsyncSession, source_id: int
    ) -> Optional[IngestionSourceResponse]:
        stmt = select(IngestionSource).where(IngestionSource.source_id == source_id)
        result = await session.execute(stmt)
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return IngestionSourceResponse.model_validate(row)

    async def create_source(
        self, session: AsyncSession, data: CreateIngestionSourceRequest
    ) -> IngestionSourceResponse:
        obj = IngestionSource(**data.model_dump())
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return IngestionSourceResponse.model_validate(obj)

    async def update_source(
        self, session: AsyncSession, source_id: int, data: UpdateIngestionSourceRequest
    ) -> Optional[IngestionSourceResponse]:
        stmt = select(IngestionSource).where(IngestionSource.source_id == source_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return None
        updates = data.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(obj, key, value)
        obj.updated_at = datetime.utcnow()
        await session.commit()
        await session.refresh(obj)
        return IngestionSourceResponse.model_validate(obj)

    async def delete_source(self, session: AsyncSession, source_id: int) -> bool:
        stmt = select(IngestionSource).where(IngestionSource.source_id == source_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return False
        await session.delete(obj)
        await session.commit()
        return True

    # ── Device Types ────────────────────────────────────────

    async def list_device_types(self, session: AsyncSession) -> list[DeviceTypeResponse]:
        stmt = select(DeviceType).order_by(DeviceType.manufacturer, DeviceType.model)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [DeviceTypeResponse.model_validate(r) for r in rows]

    async def get_device_type(
        self, session: AsyncSession, device_type_id: int
    ) -> Optional[DeviceTypeResponse]:
        stmt = select(DeviceType).where(DeviceType.device_type_id == device_type_id)
        result = await session.execute(stmt)
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return DeviceTypeResponse.model_validate(row)

    async def create_device_type(
        self, session: AsyncSession, data: CreateDeviceTypeRequest
    ) -> DeviceTypeResponse:
        obj = DeviceType(**data.model_dump())
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return DeviceTypeResponse.model_validate(obj)

    async def update_device_type(
        self, session: AsyncSession, device_type_id: int, data: UpdateDeviceTypeRequest
    ) -> Optional[DeviceTypeResponse]:
        stmt = select(DeviceType).where(DeviceType.device_type_id == device_type_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return None
        updates = data.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(obj, key, value)
        await session.commit()
        await session.refresh(obj)
        return DeviceTypeResponse.model_validate(obj)

    async def delete_device_type(self, session: AsyncSession, device_type_id: int) -> bool:
        stmt = select(DeviceType).where(DeviceType.device_type_id == device_type_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return False
        await session.delete(obj)
        await session.commit()
        return True

    # ── User Devices ────────────────────────────────────────

    async def list_user_devices(
        self, session: AsyncSession, user_id: Optional[str] = None
    ) -> list[UserDeviceResponse]:
        stmt = select(UserDeviceLink)
        if user_id is not None:
            stmt = stmt.where(UserDeviceLink.user_id == user_id)
        stmt = stmt.order_by(UserDeviceLink.registered_at.desc())
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [UserDeviceResponse.model_validate(r) for r in rows]

    async def create_user_device(
        self, session: AsyncSession, user_id: str, data: CreateUserDeviceRequest
    ) -> UserDeviceResponse:
        obj = UserDeviceLink(
            user_id=user_id,
            device_type_id=data.device_type_id,
            device_serial=data.device_serial,
            registered_at=data.registered_at or date.today(),
        )
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return UserDeviceResponse.model_validate(obj)

    async def update_user_device(
        self, session: AsyncSession, device_link_id: int, data: UpdateUserDeviceRequest
    ) -> Optional[UserDeviceResponse]:
        stmt = select(UserDeviceLink).where(UserDeviceLink.id == device_link_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return None
        updates = data.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(obj, key, value)
        await session.commit()
        await session.refresh(obj)
        return UserDeviceResponse.model_validate(obj)

    # ── Data Overview ───────────────────────────────────────

    async def get_data_overview(self, session: AsyncSession) -> DataOverviewResponse:
        # Count distinct user emails across all fact tables
        user_count = (
            await session.execute(
                select(func.count(func.distinct(DailyActivity.user_id)))
            )
        ).scalar() or 0

        tables_info = []
        fact_tables = [
            ("daily_activity", DailyActivity, DailyActivity.activity_date),
            ("hourly_activity", HourlyActivity, HourlyActivity.activity_hour),
            ("minute_activity", MinuteActivity, MinuteActivity.activity_minute),
            ("sleep_daily", SleepDaily, SleepDaily.sleep_day),
            ("sleep_minute", SleepMinute, SleepMinute.recorded_at),
            ("heartrate", Heartrate, Heartrate.recorded_at),
            ("weight_log", WeightLog, WeightLog.recorded_at),
        ]

        for table_name, model_cls, date_col in fact_tables:
            count = (
                await session.execute(select(func.count()).select_from(model_cls))
            ).scalar() or 0

            earliest = None
            latest = None
            if count > 0:
                min_val = (await session.execute(select(func.min(date_col)))).scalar()
                max_val = (await session.execute(select(func.max(date_col)))).scalar()
                earliest = str(min_val) if min_val else None
                latest = str(max_val) if max_val else None

            tables_info.append(TableStats(
                table_name=table_name,
                row_count=count,
                earliest_date=earliest,
                latest_date=latest,
            ))

        return DataOverviewResponse(total_users=user_count, tables=tables_info)

    async def get_user_data_summary(
        self, session: AsyncSession, user_id: str
    ) -> UserDataSummaryResponse:
        async def _count(model_cls):
            stmt = select(func.count()).select_from(model_cls).where(model_cls.user_id == user_id)
            return (await session.execute(stmt)).scalar() or 0

        return UserDataSummaryResponse(
            user_id=user_id,
            daily_activity_count=await _count(DailyActivity),
            hourly_activity_count=await _count(HourlyActivity),
            minute_activity_count=await _count(MinuteActivity),
            sleep_daily_count=await _count(SleepDaily),
            sleep_minute_count=await _count(SleepMinute),
            heartrate_count=await _count(Heartrate),
            weight_log_count=await _count(WeightLog),
        )

    # ── Fact Table Queries ──────────────────────────────────

    async def _paginated_fact_query(
        self, session, model_cls, response_cls, date_col,
        user_id: Optional[str], start_date: Optional[str],
        end_date: Optional[str], page: int, limit: int,
    ):
        stmt = select(model_cls)
        count_stmt = select(func.count()).select_from(model_cls)

        conditions = []
        if user_id is not None:
            conditions.append(model_cls.user_id == user_id)
        if start_date:
            conditions.append(date_col >= date.fromisoformat(start_date))
        if end_date:
            conditions.append(date_col <= date.fromisoformat(end_date))

        if conditions:
            stmt = stmt.where(and_(*conditions))
            count_stmt = count_stmt.where(and_(*conditions))

        total = (await session.execute(count_stmt)).scalar() or 0
        stmt = stmt.order_by(date_col.desc()).offset((page - 1) * limit).limit(limit)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        items = [response_cls.model_validate(r) for r in rows]

        return PaginatedResponse(
            items=items, total=total, page=page, limit=limit,
            pages=max(1, math.ceil(total / limit)),
        )

    async def list_daily_activity(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 20,
    ):
        return await self._paginated_fact_query(
            session, DailyActivity, DailyActivityResponse,
            DailyActivity.activity_date, user_id, start_date, end_date, page, limit,
        )

    async def list_hourly_activity(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 20,
    ):
        return await self._paginated_fact_query(
            session, HourlyActivity, HourlyActivityResponse,
            HourlyActivity.activity_hour, user_id, start_date, end_date, page, limit,
        )

    async def list_minute_activity(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 50,
    ):
        return await self._paginated_fact_query(
            session, MinuteActivity, MinuteActivityResponse,
            MinuteActivity.activity_minute, user_id, start_date, end_date, page, limit,
        )

    async def list_sleep_daily(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 20,
    ):
        return await self._paginated_fact_query(
            session, SleepDaily, SleepDailyResponse,
            SleepDaily.sleep_day, user_id, start_date, end_date, page, limit,
        )

    async def list_sleep_minute(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 50,
    ):
        return await self._paginated_fact_query(
            session, SleepMinute, SleepMinuteResponse,
            SleepMinute.recorded_at, user_id, start_date, end_date, page, limit,
        )

    async def list_heartrate(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 50,
    ):
        return await self._paginated_fact_query(
            session, Heartrate, HeartrateResponse,
            Heartrate.recorded_at, user_id, start_date, end_date, page, limit,
        )

    async def get_heartrate_daily_avg(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
    ) -> list[HeartrateDailyAvg]:
        """Aggregate heartrate readings into daily avg/min/max."""
        day_col = cast(Heartrate.recorded_at, Date).label("day")
        stmt = (
            select(
                day_col,
                func.round(func.avg(Heartrate.bpm), 1).label("avg_bpm"),
                func.min(Heartrate.bpm).label("min_bpm"),
                func.max(Heartrate.bpm).label("max_bpm"),
                func.count().label("reading_count"),
            )
            .group_by(day_col)
            .order_by(day_col.desc())
        )

        conditions = []
        if user_id is not None:
            conditions.append(Heartrate.user_id == user_id)
        if start_date:
            conditions.append(Heartrate.recorded_at >= datetime.fromisoformat(start_date))
        if end_date:
            conditions.append(Heartrate.recorded_at <= datetime.fromisoformat(end_date))
        if conditions:
            stmt = stmt.where(and_(*conditions))

        result = await session.execute(stmt)
        return [
            HeartrateDailyAvg(
                day=str(r.day),
                avg_bpm=float(r.avg_bpm),
                min_bpm=int(r.min_bpm),
                max_bpm=int(r.max_bpm),
                reading_count=int(r.reading_count),
            )
            for r in result.all()
        ]

    async def list_weight_log(
        self, session: AsyncSession, user_id: Optional[str] = None,
        start_date: Optional[str] = None, end_date: Optional[str] = None,
        page: int = 1, limit: int = 20,
    ):
        return await self._paginated_fact_query(
            session, WeightLog, WeightLogResponse,
            WeightLog.recorded_at, user_id, start_date, end_date, page, limit,
        )

    # ── Generic Fact Table CRUD Helpers ─────────────────────

    async def _fact_get_by_id(self, session: AsyncSession, model_cls, response_cls, record_id: int):
        stmt = select(model_cls).where(model_cls.id == record_id)
        result = await session.execute(stmt)
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return response_cls.model_validate(row)

    async def _fact_create(self, session: AsyncSession, model_cls, response_cls, data):
        payload = data.model_dump()
        # Validate user exists (user_id is a Firebase UID stored in users.id)
        user_check = await session.execute(
            select(User.id).where(User.id == payload["user_id"])
        )
        if user_check.scalar_one_or_none() is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"No registered user with id={payload['user_id']}")
        obj = model_cls(**payload)
        session.add(obj)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            from fastapi import HTTPException
            raise HTTPException(status_code=409, detail="Record with these key values already exists")
        await session.refresh(obj)
        return response_cls.model_validate(obj)

    async def _fact_update(self, session: AsyncSession, model_cls, response_cls, record_id: int, data):
        stmt = select(model_cls).where(model_cls.id == record_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return None
        updates = data.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(obj, key, value)
        await session.commit()
        await session.refresh(obj)
        return response_cls.model_validate(obj)

    async def _fact_delete(self, session: AsyncSession, model_cls, record_id: int) -> bool:
        stmt = select(model_cls).where(model_cls.id == record_id)
        result = await session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            return False
        await session.delete(obj)
        await session.commit()
        return True

    # ── Daily Activity CRUD ──────────────────────────────────

    async def get_daily_activity(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, DailyActivity, DailyActivityResponse, record_id)

    async def create_daily_activity(self, session: AsyncSession, data: CreateDailyActivityRequest):
        return await self._fact_create(session, DailyActivity, DailyActivityResponse, data)

    async def update_daily_activity(self, session: AsyncSession, record_id: int, data: UpdateDailyActivityRequest):
        return await self._fact_update(session, DailyActivity, DailyActivityResponse, record_id, data)

    async def delete_daily_activity(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, DailyActivity, record_id)

    # ── Hourly Activity CRUD ─────────────────────────────────

    async def get_hourly_activity(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, HourlyActivity, HourlyActivityResponse, record_id)

    async def create_hourly_activity(self, session: AsyncSession, data: CreateHourlyActivityRequest):
        return await self._fact_create(session, HourlyActivity, HourlyActivityResponse, data)

    async def update_hourly_activity(self, session: AsyncSession, record_id: int, data: UpdateHourlyActivityRequest):
        return await self._fact_update(session, HourlyActivity, HourlyActivityResponse, record_id, data)

    async def delete_hourly_activity(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, HourlyActivity, record_id)

    # ── Minute Activity CRUD ─────────────────────────────────

    async def get_minute_activity(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, MinuteActivity, MinuteActivityResponse, record_id)

    async def create_minute_activity(self, session: AsyncSession, data: CreateMinuteActivityRequest):
        return await self._fact_create(session, MinuteActivity, MinuteActivityResponse, data)

    async def update_minute_activity(self, session: AsyncSession, record_id: int, data: UpdateMinuteActivityRequest):
        return await self._fact_update(session, MinuteActivity, MinuteActivityResponse, record_id, data)

    async def delete_minute_activity(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, MinuteActivity, record_id)

    # ── Sleep Daily CRUD ─────────────────────────────────────

    async def get_sleep_daily(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, SleepDaily, SleepDailyResponse, record_id)

    async def create_sleep_daily(self, session: AsyncSession, data: CreateSleepDailyRequest):
        return await self._fact_create(session, SleepDaily, SleepDailyResponse, data)

    async def update_sleep_daily(self, session: AsyncSession, record_id: int, data: UpdateSleepDailyRequest):
        return await self._fact_update(session, SleepDaily, SleepDailyResponse, record_id, data)

    async def delete_sleep_daily(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, SleepDaily, record_id)

    # ── Sleep Minute CRUD ────────────────────────────────────

    async def get_sleep_minute(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, SleepMinute, SleepMinuteResponse, record_id)

    async def create_sleep_minute(self, session: AsyncSession, data: CreateSleepMinuteRequest):
        return await self._fact_create(session, SleepMinute, SleepMinuteResponse, data)

    async def update_sleep_minute(self, session: AsyncSession, record_id: int, data: UpdateSleepMinuteRequest):
        return await self._fact_update(session, SleepMinute, SleepMinuteResponse, record_id, data)

    async def delete_sleep_minute(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, SleepMinute, record_id)

    # ── Heartrate CRUD ───────────────────────────────────────

    async def get_heartrate(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, Heartrate, HeartrateResponse, record_id)

    async def create_heartrate(self, session: AsyncSession, data: CreateHeartrateRequest):
        return await self._fact_create(session, Heartrate, HeartrateResponse, data)

    async def update_heartrate(self, session: AsyncSession, record_id: int, data: UpdateHeartrateRequest):
        return await self._fact_update(session, Heartrate, HeartrateResponse, record_id, data)

    async def delete_heartrate(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, Heartrate, record_id)

    # ── Weight Log CRUD ──────────────────────────────────────

    async def get_weight_log(self, session: AsyncSession, record_id: int):
        return await self._fact_get_by_id(session, WeightLog, WeightLogResponse, record_id)

    async def create_weight_log(self, session: AsyncSession, data: CreateWeightLogRequest):
        return await self._fact_create(session, WeightLog, WeightLogResponse, data)

    async def update_weight_log(self, session: AsyncSession, record_id: int, data: UpdateWeightLogRequest):
        return await self._fact_update(session, WeightLog, WeightLogResponse, record_id, data)

    async def delete_weight_log(self, session: AsyncSession, record_id: int) -> bool:
        return await self._fact_delete(session, WeightLog, record_id)
