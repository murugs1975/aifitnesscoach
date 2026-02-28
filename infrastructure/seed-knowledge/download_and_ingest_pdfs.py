"""
Download RAG knowledge base PDFs and ingest them via the Knowledge Service API.

Usage:
    python download_and_ingest_pdfs.py                        # Local dev (Firebase emulator)
    python download_and_ingest_pdfs.py --production --token=<JWT>  # Production

Prerequisites:
    - Knowledge Service running at KNOWLEDGE_SERVICE_URL (default: http://localhost:8008)
    - Firebase Auth Emulator running (local) or a valid admin JWT (production)
    - pip install requests
"""

import argparse
import json
import os
import sys
import tempfile
import time

import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(SCRIPT_DIR, "rag-documents.json")

KNOWLEDGE_SERVICE_URL = os.getenv("KNOWLEDGE_SERVICE_URL", "http://localhost:8008")
FIREBASE_EMULATOR_URL = os.getenv(
    "FIREBASE_AUTH_EMULATOR_URL",
    "http://localhost:9099/identitytoolkit.googleapis.com/v1",
)

ADMIN_EMAIL = "admin@fitness.coach"
ADMIN_PASSWORD = "FitCoach!Dev2026"


def get_admin_token_from_emulator() -> str:
    """Get admin JWT from Firebase Auth Emulator."""
    url = f"{FIREBASE_EMULATOR_URL}/accounts:signInWithPassword?key=fake-api-key"
    resp = requests.post(
        url,
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "returnSecureToken": True,
        },
        timeout=10,
    )
    if resp.status_code != 200:
        print(f"Failed to get admin token from emulator: {resp.status_code} {resp.text[:200]}")
        sys.exit(1)
    return resp.json()["idToken"]


def download_pdf(url: str, dest_path: str) -> bool:
    """Download a PDF from a URL to a local file."""
    try:
        resp = requests.get(url, timeout=60, stream=True, allow_redirects=True)
        resp.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except Exception as e:
        print(f"  Download failed: {e}")
        return False


def upload_to_knowledge_service(
    file_path: str,
    title: str,
    category: str,
    tags: list,
    description: str,
    token: str,
) -> bool:
    """Upload a PDF to the Knowledge Service via multipart form."""
    url = f"{KNOWLEDGE_SERVICE_URL}/api/v1/knowledge/documents"
    headers = {"Authorization": f"Bearer {token}"}

    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, "application/pdf")}
        data = {
            "title": title,
            "category": category,
            "tags": json.dumps(tags),
            "description": description,
        }
        try:
            resp = requests.post(
                url, headers=headers, files=files, data=data, timeout=120
            )
            if resp.status_code in (200, 201):
                return True
            else:
                print(f"  Upload failed ({resp.status_code}): {resp.text[:200]}")
                return False
        except Exception as e:
            print(f"  Upload error: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Download RAG PDFs and ingest into Knowledge Service"
    )
    parser.add_argument(
        "--production",
        action="store_true",
        help="Use production auth (requires --token)",
    )
    parser.add_argument("--token", type=str, help="Admin JWT token (production mode)")
    parser.add_argument(
        "--manifest",
        type=str,
        default=MANIFEST_PATH,
        help="Path to rag-documents.json manifest",
    )
    parser.add_argument(
        "--download-only",
        action="store_true",
        help="Only download PDFs, do not upload to knowledge service",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Directory to save downloaded PDFs (default: temp dir)",
    )
    args = parser.parse_args()

    # Load manifest
    if not os.path.exists(args.manifest):
        print(f"Manifest not found: {args.manifest}")
        sys.exit(1)

    with open(args.manifest) as f:
        manifest = json.load(f)

    documents = manifest.get("documents", [])
    print(f"Found {len(documents)} documents in manifest")

    # Get auth token
    token = None
    if not args.download_only:
        if args.production:
            if not args.token:
                print("Production mode requires --token=<JWT>")
                sys.exit(1)
            token = args.token
        else:
            print("Getting admin token from Firebase emulator...")
            token = get_admin_token_from_emulator()
            print("Admin token obtained")

    # Create output directory
    output_dir = args.output_dir or tempfile.mkdtemp(prefix="rag-pdfs-")
    os.makedirs(output_dir, exist_ok=True)
    print(f"Download directory: {output_dir}")

    # Process each document
    success_count = 0
    fail_count = 0

    for i, doc in enumerate(documents, 1):
        title = doc["title"]
        url = doc["url"]
        category = doc.get("category", "general")
        tags = doc.get("tags", [])
        description = doc.get("description", "")

        print(f"\n[{i}/{len(documents)}] {title}")
        print(f"  URL: {url}")

        # Generate safe filename
        safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in title)
        safe_name = safe_name[:80].strip()
        file_path = os.path.join(output_dir, f"{safe_name}.pdf")

        # Download
        print("  Downloading...")
        if not download_pdf(url, file_path):
            fail_count += 1
            continue

        file_size = os.path.getsize(file_path)
        print(f"  Downloaded: {file_size / 1024:.1f} KB")

        if args.download_only:
            success_count += 1
            continue

        # Upload to knowledge service
        print("  Uploading to Knowledge Service...")
        if upload_to_knowledge_service(
            file_path, title, category, tags, description, token
        ):
            print("  Uploaded successfully")
            success_count += 1
        else:
            fail_count += 1

        # Small delay between uploads to avoid overwhelming the service
        time.sleep(1)

    # Summary
    print(f"\n{'=' * 60}")
    print(f"RAG Document Ingestion Summary")
    print(f"{'=' * 60}")
    print(f"Total documents:  {len(documents)}")
    print(f"Successful:       {success_count}")
    print(f"Failed:           {fail_count}")
    print(f"Download dir:     {output_dir}")

    if fail_count > 0:
        print(
            "\nSome documents failed to download or upload. "
            "This may be due to URL changes or network issues. "
            "You can manually download and upload the failed documents."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
