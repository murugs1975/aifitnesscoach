"""Migration 006: Add auto-sync configuration columns to user_devices table."""

import os
import psycopg2

DB_HOST = "127.0.0.1"
DB_PORT = "5433"
DB_NAME = "fitness_coach"
DB_USER = "fitness_coach_user"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PASSWORD_FILE = os.path.join(SCRIPT_DIR, "dbpass.txt")

def run():
    with open(PASSWORD_FILE, "r") as f:
        password = f.read().strip()

    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=password
    )
    conn.autocommit = False
    cur = conn.cursor()

    try:
        print("Adding auto-sync columns to user_devices...")

        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS sync_enabled BOOLEAN DEFAULT false NOT NULL")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS sync_frequency VARCHAR(20) DEFAULT '24h' NOT NULL")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS custom_cron VARCHAR(100)")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS connection_status VARCHAR(20) DEFAULT 'disconnected' NOT NULL")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS last_sync_status VARCHAR(20)")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS last_sync_error TEXT")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS api_base_url TEXT")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS client_id TEXT")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS client_secret_encrypted TEXT")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS api_key_encrypted TEXT")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS next_sync_at TIMESTAMP WITH TIME ZONE")
        cur.execute("ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS sync_metadata JSONB DEFAULT '{}' NOT NULL")

        # Update alembic version
        cur.execute("UPDATE alembic_version SET version_num = '006' WHERE version_num = '005'")

        conn.commit()
        print("Migration 006 completed successfully.")

        # Verify
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'user_devices' AND column_name IN (
                'sync_enabled', 'sync_frequency', 'connection_status', 'sync_metadata'
            )
            ORDER BY column_name
        """)
        cols = [r[0] for r in cur.fetchall()]
        print(f"Verified columns: {cols}")

    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    run()
