#!/usr/bin/env python3
"""
Bootstrap the first super_admin user in production.

Two modes:
  --create   Create a brand-new Firebase Auth user + PostgreSQL record as
             super_admin.  Best for first-time production setup when no users
             exist yet.
  (default)  Promote an existing registered user to super_admin by updating
             both Firebase Auth custom claims and the PostgreSQL record.

Prerequisites:
  1. Cloud SQL Proxy must be running:
       cloud-sql-proxy "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433
  2. GCP credentials must be available (gcloud auth application-default login).

Usage:
  # Create a new admin user from scratch (recommended for first-time setup):
  python bootstrap-admin.py --email admin@example.com --create \
    --password "SecurePass123!" --display-name "Admin User"

  # Promote an existing registered user:
  python bootstrap-admin.py --email admin@example.com

  # With explicit database URL:
  DATABASE_URL="postgresql://fitness_coach_user:PASSWORD@localhost:5433/fitness_coach" \
    python bootstrap-admin.py --email admin@example.com --create \
    --password "SecurePass123!" --display-name "Admin User"
"""

import argparse
import os
import sys
from datetime import datetime, timezone

try:
    import psycopg2
except ImportError:
    print("ERROR: psycopg2 not installed. Run: pip install psycopg2-binary")
    sys.exit(1)

try:
    import firebase_admin
    from firebase_admin import auth, credentials
except ImportError:
    print("ERROR: firebase-admin not installed. Run: pip install firebase-admin")
    sys.exit(1)


def init_firebase():
    """Initialize Firebase Admin SDK."""
    if firebase_admin._apps:
        return

    project_id = os.getenv("GCP_PROJECT_ID", "ai-fitness-coach-prod")
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if cred_path and os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    else:
        # Uses Application Default Credentials (gcloud auth application-default login)
        firebase_admin.initialize_app(options={"projectId": project_id})

    print(f"[OK] Firebase Admin SDK initialized (project: {project_id})")


def get_db_connection():
    """Connect to PostgreSQL via DATABASE_URL or default Cloud SQL Proxy settings."""
    db_url = os.getenv("DATABASE_URL")

    if db_url:
        # Strip async driver prefix if present
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        conn = psycopg2.connect(db_url)
    else:
        # Default: Cloud SQL Proxy on localhost:5433
        password = os.getenv("DATABASE_PASSWORD", "")
        if not password:
            print("ERROR: Set DATABASE_URL or DATABASE_PASSWORD environment variable.")
            print("  Get password: gcloud secrets versions access latest --secret=database-password --project=ai-fitness-coach-prod")
            sys.exit(1)

        conn = psycopg2.connect(
            host="localhost",
            port=5433,
            dbname="fitness_coach",
            user="fitness_coach_user",
            password=password,
        )

    print("[OK] Connected to PostgreSQL")
    return conn


def check_existing_admins(cur):
    """Check if super_admins already exist. Returns True if user wants to continue."""
    cur.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'super_admin' AND is_active = TRUE"
    )
    admin_count = cur.fetchone()[0]
    if admin_count > 0:
        print(f"\nWARNING: {admin_count} active super_admin(s) already exist.")
        response = input("Continue anyway? (y/N): ").strip().lower()
        if response != "y":
            return False
    return True


def create_admin(email, password, display_name):
    """Create a new Firebase Auth user + PostgreSQL record as super_admin."""
    # 1. Initialize Firebase
    init_firebase()

    # 2. Check if Firebase user already exists
    try:
        existing = auth.get_user_by_email(email)
        print(f"ERROR: Firebase Auth user already exists with email '{email}' (uid: {existing.uid}).")
        print("  Use the promote mode instead (omit --create flag).")
        sys.exit(1)
    except auth.UserNotFoundError:
        pass  # Good — user doesn't exist yet

    # 3. Create Firebase Auth user
    try:
        fb_user = auth.create_user(
            email=email,
            password=password,
            display_name=display_name,
            email_verified=True,
        )
        uid = fb_user.uid
        print(f"[OK] Created Firebase Auth user: {uid} ({display_name})")
    except Exception as e:
        print(f"ERROR: Failed to create Firebase Auth user: {e}")
        sys.exit(1)

    # 4. Connect to PostgreSQL
    conn = get_db_connection()
    cur = conn.cursor()

    # 5. Check if super_admins already exist
    if not check_existing_admins(cur):
        print("Aborted.")
        cur.close()
        conn.close()
        sys.exit(0)

    # 6. Check if user already exists in PostgreSQL (shouldn't, but be safe)
    cur.execute("SELECT id FROM users WHERE id = %s", (uid,))
    if cur.fetchone() is not None:
        print(f"WARNING: User {uid} already exists in PostgreSQL. Updating to super_admin.")
        now = datetime.now(timezone.utc)
        cur.execute(
            """
            UPDATE users
            SET role = 'super_admin',
                registration_status = 'active',
                is_active = TRUE,
                approved_at = %s,
                approved_by = 'system-bootstrap',
                updated_at = %s
            WHERE id = %s
            """,
            (now, now, uid),
        )
    else:
        # 7. INSERT new user record as super_admin
        now = datetime.now(timezone.utc)
        cur.execute(
            """
            INSERT INTO users (
                id, email, display_name, fitness_level, fitness_goals,
                registration_status, subscription_tier, is_active, role,
                email_verified, approved_at, approved_by, created_at, updated_at
            ) VALUES (
                %s, %s, %s, 'beginner', '{}',
                'active', 'free', TRUE, 'super_admin',
                TRUE, %s, 'system-bootstrap', %s, %s
            )
            """,
            (uid, email, display_name, now, now, now),
        )
        print(f"[OK] PostgreSQL record created: role=super_admin, status=active")

    conn.commit()

    # 8. Set Firebase custom claims
    try:
        auth.set_custom_user_claims(uid, {"role": "super_admin"})
        print(f"[OK] Firebase custom claims set: role=super_admin")
    except Exception as e:
        print(f"WARNING: Failed to set Firebase custom claims: {e}")
        print("  The user may need to have claims set manually via Firebase Console.")

    cur.close()
    conn.close()

    print(f"\n{'=' * 50}")
    print(f"SUCCESS: {email} is now a super_admin!")
    print(f"{'=' * 50}")
    print(f"\nNext steps:")
    print(f"  1. Sign in at https://ai-fitness-coach-prod.web.app")
    print(f"     with email: {email} and the password you provided")
    print(f"  2. You should have full admin dashboard access immediately")
    print(f"  3. Go to /users/pending to approve other registrations")


def promote_admin(email):
    """Promote an existing registered user to super_admin."""
    # 1. Initialize Firebase
    init_firebase()

    # 2. Find user in Firebase Auth
    try:
        fb_user = auth.get_user_by_email(email)
        uid = fb_user.uid
        print(f"[OK] Found Firebase user: {uid} ({fb_user.display_name or 'no name'})")
    except auth.UserNotFoundError:
        print(f"ERROR: No Firebase Auth user found with email '{email}'.")
        print("  The user must register via the web app first, or use --create to create from scratch.")
        sys.exit(1)

    # 3. Connect to PostgreSQL
    conn = get_db_connection()
    cur = conn.cursor()

    # 4. Check if super_admins already exist
    if not check_existing_admins(cur):
        print("Aborted.")
        cur.close()
        conn.close()
        sys.exit(0)

    # 5. Check if user exists in PostgreSQL
    cur.execute("SELECT id, email, role, registration_status, is_active FROM users WHERE id = %s", (uid,))
    row = cur.fetchone()
    if row is None:
        print(f"ERROR: User {uid} not found in PostgreSQL.")
        print("  The user must complete registration via the web app first, or use --create to create from scratch.")
        cur.close()
        conn.close()
        sys.exit(1)

    print(f"[OK] Found DB user: id={row[0]}, email={row[1]}, role={row[2]}, status={row[3]}, active={row[4]}")

    # 6. Update PostgreSQL
    now = datetime.now(timezone.utc)
    cur.execute(
        """
        UPDATE users
        SET role = 'super_admin',
            registration_status = 'active',
            is_active = TRUE,
            approved_at = %s,
            approved_by = 'system-bootstrap',
            updated_at = %s
        WHERE id = %s
        """,
        (now, now, uid),
    )
    conn.commit()
    print(f"[OK] PostgreSQL updated: role=super_admin, status=active, is_active=True")

    # 7. Set Firebase custom claims
    try:
        auth.set_custom_user_claims(uid, {"role": "super_admin"})
        print(f"[OK] Firebase custom claims set: role=super_admin")
    except Exception as e:
        print(f"WARNING: Failed to set Firebase custom claims: {e}")
        print("  The user may need to have claims set manually via Firebase Console.")

    cur.close()
    conn.close()

    print(f"\n{'=' * 50}")
    print(f"SUCCESS: {email} is now a super_admin!")
    print(f"{'=' * 50}")
    print(f"\nNext steps:")
    print(f"  1. Sign out of the web app (if currently signed in)")
    print(f"  2. Sign back in — the new role will be in the JWT token")
    print(f"  3. You should now have full admin dashboard access")
    print(f"  4. Go to /users/pending to approve other registrations")


def main():
    parser = argparse.ArgumentParser(
        description="Bootstrap the first super_admin user in production."
    )
    parser.add_argument(
        "--email",
        required=True,
        help="Email address for the super_admin user.",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create a new Firebase Auth user + PostgreSQL record from scratch.",
    )
    parser.add_argument(
        "--password",
        help="Password for the new user (required with --create, min 6 chars).",
    )
    parser.add_argument(
        "--display-name",
        help="Display name for the new user (required with --create).",
    )
    args = parser.parse_args()

    # Validate --create arguments
    if args.create:
        if not args.password:
            parser.error("--password is required when using --create")
        if len(args.password) < 6:
            parser.error("--password must be at least 6 characters (Firebase requirement)")
        if not args.display_name:
            parser.error("--display-name is required when using --create")

    print(f"\n=== AI Fitness Coach — Admin Bootstrap ===")
    print(f"Email: {args.email}")
    print(f"Mode:  {'CREATE new user' if args.create else 'PROMOTE existing user'}\n")

    if args.create:
        create_admin(args.email, args.password, args.display_name)
    else:
        promote_admin(args.email)


if __name__ == "__main__":
    main()
