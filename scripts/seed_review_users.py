#!/usr/bin/env python3
"""Privately provision two named synthetic reviewers; no public signup or secrets output."""
import argparse
import json
import os
from pathlib import Path
import secrets

from docksuno.auth import AuthStore
from docksuno.config import settings
from docksuno.service import WorkflowService


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", action="append", help="Explicit local collection namespace; repeat for dev and review")
    parser.add_argument("--rotate", action="store_true", help="Replace existing passwords and invalidate existing sessions")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    folder = root / ".local/auth"
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    path = folder / "reviewer-credentials.json"
    if path.exists() and not args.rotate:
        users = json.loads(path.read_text())["users"]
    else:
        users = [{"username": "reviewer.operator", "display_name": "Receiving Reviewer", "role": "operator", "password": secrets.token_urlsafe(24)},
                 {"username": "reviewer.supervisor", "display_name": "Supervisor Reviewer", "role": "supervisor", "password": secrets.token_urlsafe(24)}]
        path.write_text(json.dumps({"kind": "Private synthetic reviewer identities; not verified email or SSO", "users": users}, indent=2) + "\n")
        path.chmod(0o600)
    prefixes = args.prefix or ["review_"]
    summary = []
    for prefix in prefixes:
        if prefix and not prefix.startswith(("review_", "wms_")):
            raise SystemExit("Only default dev, review_ and wms_ namespaces are allowed")
        os.environ.update(DOCKSUNO_MODE="local", GOOGLE_CLOUD_PROJECT="demo-docksuno", DOCKSUNO_COLLECTION_PREFIX=prefix, DOCKSUNO_PUBLIC_SANDBOX="0", DOCKSUNO_DEV_AUTH="0")
        service = WorkflowService(settings())
        auth = AuthStore(service)
        for user in users:
            changed = auth.seed_user(**user, rotate=args.rotate)
            summary.append({"namespace": prefix or "default-dev", "username": user["username"], "role": user["role"], "created_or_rotated": changed})
        service.db.close()
    print(json.dumps({"users": summary, "private_credentials_file": str(path), "passwords_printed": False}, indent=2))
