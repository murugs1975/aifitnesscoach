"""Migration 005: Add profile columns (height, weight, date_of_birth, gender, photo_url) to users table."""
import psycopg2

# Read password from file to avoid shell escaping issues
import os
with open(os.path.join(os.path.dirname(__file__), "dbpass.txt"), "r") as f:
    DB_PASS = f.read().strip()

conn = psycopg2.connect(
    host="127.0.0.1", port=5433, dbname="fitness_coach", user="postgres", password=DB_PASS
)
conn.autocommit = False
cur = conn.cursor()

try:
    print("Migration 005: Adding profile columns to users table...")

    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS height NUMERIC(5,1)")
    print("  Added: height")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS weight NUMERIC(5,1)")
    print("  Added: weight")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS date_of_birth VARCHAR(20)")
    print("  Added: date_of_birth")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS gender VARCHAR(30)")
    print("  Added: gender")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS photo_url TEXT")
    print("  Added: photo_url")

    # Update alembic version
    cur.execute("SELECT version_num FROM alembic_version")
    row = cur.fetchone()
    current = row[0] if row else None
    print(f"  Current alembic version: {current}")
    cur.execute("UPDATE alembic_version SET version_num = '005' WHERE version_num = '004'")

    conn.commit()
    print("Migration 005 completed successfully!")

    # Verify
    cur.execute("""
        SELECT column_name, data_type FROM information_schema.columns
        WHERE table_name = 'users' AND column_name IN ('height', 'weight', 'date_of_birth', 'gender', 'photo_url')
        ORDER BY column_name
    """)
    for row in cur.fetchall():
        print(f"  Verified: {row[0]} ({row[1]})")

except Exception as e:
    conn.rollback()
    print(f"ERROR: Migration failed: {e}")
    raise
finally:
    cur.close()
    conn.close()
