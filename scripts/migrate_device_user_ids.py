"""One-time migration: convert device fact table user_id from email to Firebase UID.

The ingestion pipeline previously stored email addresses as user_id in device.*
tables. The fix in ingestion_service.py now stores Firebase UIDs. This script
migrates existing data to use Firebase UIDs.

Usage:
    docker compose exec health-service python -m scripts.migrate_device_user_ids
    # or run directly with DATABASE_URL set:
    python scripts/migrate_device_user_ids.py

Safe to run multiple times (idempotent) — only updates rows where user_id
contains '@' (i.e., still an email address).
"""

import asyncio
import os
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker


DEVICE_TABLES = [
    "device.daily_activity",
    "device.hourly_activity",
    "device.minute_activity",
    "device.sleep_daily",
    "device.sleep_minute",
    "device.heartrate",
    "device.weight_log",
]


async def migrate():
    db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/fitness_coach",
    )
    engine = create_async_engine(db_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Build email -> Firebase UID mapping from users table
        result = await session.execute(
            text("SELECT lower(email), id FROM users WHERE email IS NOT NULL")
        )
        email_to_uid = {row[0]: row[1] for row in result.all()}
        print(f"Found {len(email_to_uid)} users in mapping table")

        if not email_to_uid:
            print("No users found. Nothing to migrate.")
            return

        total_updated = 0

        for table in DEVICE_TABLES:
            # Find distinct email-based user_ids in this table
            result = await session.execute(
                text(f"SELECT DISTINCT user_id FROM {table} WHERE user_id LIKE '%@%'")
            )
            emails_in_table = [row[0] for row in result.all()]

            if not emails_in_table:
                print(f"  {table}: no email-based user_ids found (already migrated or empty)")
                continue

            table_updated = 0
            for email in emails_in_table:
                uid = email_to_uid.get(email.lower())
                if not uid:
                    print(f"  {table}: WARNING - no Firebase UID found for email '{email}' (skipping)")
                    continue

                result = await session.execute(
                    text(f"UPDATE {table} SET user_id = :uid WHERE user_id = :email"),
                    {"uid": uid, "email": email},
                )
                count = result.rowcount or 0
                table_updated += count
                print(f"  {table}: updated {count} rows for {email} -> {uid}")

            await session.commit()
            total_updated += table_updated
            print(f"  {table}: {table_updated} total rows migrated")

        print(f"\nMigration complete: {total_updated} total rows updated across all tables")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(migrate())
