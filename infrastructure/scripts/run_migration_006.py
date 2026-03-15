"""Run migration 006 using asyncpg (matches health-service runtime).

Adds updated_at TIMESTAMP column to 5 device fact tables:
  daily_activity, sleep_daily, sleep_minute, heartrate, weight_log

Also creates an index on updated_at for efficient range queries in
get_sync_records.
"""
import asyncio
import os
from urllib.parse import urlparse, urlunparse, quote_plus

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://fitness_coach_user@/fitness_coach"
    "?host=/cloudsql/ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres",
)
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "")

TABLES = [
    "daily_activity",
    "sleep_daily",
    "sleep_minute",
    "heartrate",
    "weight_log",
]


def _build_dsn() -> str:
    """Build asyncpg-compatible DSN from DATABASE_URL + DATABASE_PASSWORD."""
    # Strip SQLAlchemy dialect prefix
    url = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    if DATABASE_PASSWORD:
        parsed = urlparse(url)
        netloc = f"{parsed.username}:{quote_plus(DATABASE_PASSWORD)}@{parsed.hostname or ''}"
        if parsed.port:
            netloc += f":{parsed.port}"
        url = urlunparse(parsed._replace(netloc=netloc))
    return url


async def main():
    import asyncpg

    dsn = _build_dsn()
    print(f"Connecting to database...")
    conn = await asyncpg.connect(dsn=dsn)

    try:
        # Verify current version
        row = await conn.fetchrow("SELECT version_num FROM alembic_version")
        current = row["version_num"] if row else None
        print(f"Current alembic version: {current}")
        if current != "005":
            print(f"ERROR: Expected version 005, got {current}. Aborting.")
            raise SystemExit(1)

        print("Running migration 006: adding updated_at to 5 device fact tables...")

        for i, table in enumerate(TABLES, 1):
            print(f"  [{i}/{len(TABLES)}] Altering device.{table}...")

            # Add updated_at column (idempotent via IF NOT EXISTS)
            await conn.execute(f"""
                ALTER TABLE device.{table}
                    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT now()
            """)

            # Backfill existing rows so updated_at is never NULL
            affected = await conn.execute(f"""
                UPDATE device.{table}
                SET updated_at = created_at
                WHERE updated_at IS NULL
            """)
            print(f"    Backfilled: {affected}")

            # Index for efficient range queries
            await conn.execute(f"""
                CREATE INDEX IF NOT EXISTS idx_{table}_updated_at
                ON device.{table} (updated_at)
            """)
            print(f"    Index idx_{table}_updated_at: ok")

        # Update alembic version
        print("  Updating alembic_version to 006...")
        await conn.execute(
            "UPDATE alembic_version SET version_num = '006' WHERE version_num = '005'"
        )

        # Verify
        row = await conn.fetchrow("SELECT version_num FROM alembic_version")
        print(f"Migration 006 completed! Alembic version: {row['version_num']}")

    except Exception as e:
        print(f"ERROR: Migration failed: {e}")
        raise
    finally:
        await conn.close()


asyncio.run(main())
