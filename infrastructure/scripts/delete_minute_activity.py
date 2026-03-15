"""Delete minute_activity records for a specific user.

Run via Cloud Run Job with DATABASE_URL env var set.
"""
import asyncio
import os
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/app/shared/libraries")


async def main():
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy import text

    db_url = os.environ.get("DATABASE_URL", "").replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    engine = create_async_engine(db_url)
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    uids = [
        "9bv1UghA1JNonpnCI0XZCLDRUa72",
        "5fWU8do167Zw9whvMkTiMBHnsRA3",
    ]
    target_email = "smurughanandam@gmail.com"

    async with async_session() as session:
        user_info = []
        target_uid = None

        for uid in uids:
            result = await session.execute(
                text("SELECT email FROM public.users WHERE id = :uid"),
                {"uid": uid},
            )
            row = result.fetchone()
            email = row[0] if row else "NOT FOUND"
            user_info.append(uid + "=" + email)
            if row and row[0] == target_email:
                target_uid = uid

        info_str = " | ".join(user_info)

        if not target_uid:
            raise RuntimeError(
                "NO MATCH for " + target_email + ". Users: " + info_str
            )

        result = await session.execute(
            text(
                "SELECT COUNT(*) FROM device.minute_activity WHERE user_id = :uid"
            ),
            {"uid": target_uid},
        )
        count = result.scalar()

        if count == 0:
            raise RuntimeError(
                "ALREADY EMPTY: "
                + target_uid
                + " minute_activity=0. Users: "
                + info_str
            )

        result = await session.execute(
            text(
                "DELETE FROM device.minute_activity WHERE user_id = :uid"
            ),
            {"uid": target_uid},
        )
        deleted = result.rowcount
        await session.commit()

        raise RuntimeError(
            "DELETED "
            + str(deleted)
            + " rows for "
            + target_uid
            + "="
            + target_email
            + ". Users: "
            + info_str
        )

    await engine.dispose()


asyncio.run(main())
