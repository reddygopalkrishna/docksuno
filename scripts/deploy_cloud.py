#!/usr/bin/env python3
"""Reviewable Cloud Run provision/deploy plan. Dry-run by default; never prints secrets."""
from __future__ import annotations
import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APIS = ["run.googleapis.com", "cloudbuild.googleapis.com", "artifactregistry.googleapis.com", "firestore.googleapis.com", "secretmanager.googleapis.com", "aiplatform.googleapis.com", "discoveryengine.googleapis.com", "iam.googleapis.com", "cloudresourcemanager.googleapis.com", "storage.googleapis.com", "logging.googleapis.com", "monitoring.googleapis.com", "cloudtrace.googleapis.com", "telemetry.googleapis.com"]


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True)
    p.add_argument("--region", default="us-central1")
    p.add_argument("--database-location", default=None, help="Only used when creating the missing default database")
    p.add_argument("--service", default="docksuno")
    p.add_argument("--live-model", required=True, help="Exact Google Cloud Live model verified for this project/region")
    p.add_argument("--public", action="store_true", help="Allow public HTTP access; APIs still require named-user sign-in")
    p.add_argument("--apply", action="store_true", help="Perform the displayed Google Cloud changes")
    p.add_argument("--gcloud", default="gcloud")
    return p


def validate(args):
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", args.project) or args.project.startswith("demo-"):
        raise ValueError("Select a real Google Cloud project ID")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,29}", args.service):
        raise ValueError("Service must be a lowercase DNS label (up to 30 characters)")
    for value in [args.region, args.database_location or args.region, args.live_model]:
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", value):
            raise ValueError("Invalid region, database location or model identifier")


def env_config(args):
    return {
        "DOCKSUNO_MODE": "cloud", "DOCKSUNO_DEV_AUTH": "0", "GOOGLE_CLOUD_PROJECT": args.project,
        "GOOGLE_CLOUD_LOCATION": args.region, "GOOGLE_GENAI_USE_VERTEXAI": "true",
        "GEMINI_LIVE_PROVIDER": "vertex", "GEMINI_LIVE_MODEL": args.live_model,
        "DOCKSUNO_COLLECTION_PREFIX": "docksuno_", "DOCKSUNO_LIVE_MAX_SESSIONS": "2",
        "DOCKSUNO_LIVE_MAX_SECONDS": "300", "DOCKSUNO_HTTP_RATE_LIMIT": "180",
    }


def deploy_command(args, versions=None):
    runtime = f"docksuno-runtime@{args.project}.iam.gserviceaccount.com"
    builder = f"docksuno-build@{args.project}.iam.gserviceaccount.com"
    return [args.gcloud, "run", "deploy", args.service, "--project", args.project,
            "--region", args.region, "--source", str(ROOT), "--service-account", runtime,
            "--build-service-account", f"projects/{args.project}/serviceAccounts/{builder}",
            "--port", "8080", "--cpu", "1", "--memory", "1Gi", "--min-instances", "0",
            "--max-instances", "1", "--concurrency", "16", "--timeout", "600",
            "--set-env-vars", ",".join(f"{k}={v}" for k,v in env_config(args).items()),
            "--allow-unauthenticated" if args.public else "--no-allow-unauthenticated", "--quiet"]


class Gcloud:
    def __init__(self, args): self.args = args
    def call(self, *parts, input_data=None):
        command = [self.args.gcloud, *parts, "--project", self.args.project, "--quiet", "--format=json"]
        # No secret bytes are ever included in arguments or logs.
        result = subprocess.run(command, input=input_data, text=True, capture_output=True, cwd=ROOT)
        if result.returncode:
            raise RuntimeError(f"gcloud {' '.join(parts[:3])} failed: {result.stderr.strip()}")
        return json.loads(result.stdout) if result.stdout.strip() else None


def preview(args):
    print("DRY RUN — no cloud calls or changes")
    print(f"Project {args.project}; region {args.region}; Cloud Run service {args.service}")
    print("1. Verify project access and active project billing; stop if either fails.")
    print("2. Enable APIs: " + ", ".join(APIS))
    print("3. Reuse the existing default Firestore Native database, or create it with delete protection.")
    print("4. Create dedicated runtime, build and read-only supervisor identities if missing.")
    print("   Runtime: datastore.user + aiplatform.user + logging.logWriter.")
    print("   Supervisor: datastore.viewer + aiplatform.user + logging.logWriter.")
    print("   Build: run.builder. Named authentication uses server-side Firestore user hashes and opaque sessions.")
    print("5. Require private named-user provisioning before sharing the URL; no role bearer secrets are deployed.")
    print("6. Deploy via repository Dockerfile, one max instance, 2 native voice sessions, 300 seconds/session.")
    print(shlex.join(deploy_command(args, {"operator": "VERSION", "supervisor": "VERSION"})))
    print("No credential values are printed. Named reviewer passwords must be provisioned and distributed privately.")
    print("Gemini Live access and Gemini Enterprise licensing are separate gates; deployment is not proof.")


def apply(args):
    if not shutil.which(args.gcloud):
        raise RuntimeError("Install/authenticate the official Google Cloud CLI before applying")
    gc = Gcloud(args)
    project = gc.call("projects", "describe", args.project)
    billing = gc.call("billing", "projects", "describe", args.project)
    if not billing.get("billingEnabled"):
        raise RuntimeError("Project billing is not enabled; stopped before any cloud mutation")
    gc.call("services", "enable", *APIS)
    databases = gc.call("firestore", "databases", "list") or []
    existing = next((db for db in databases if db.get("name", "").endswith("/databases/(default)")), None)
    if existing:
        if existing.get("type") != "FIRESTORE_NATIVE":
            raise RuntimeError("Existing default database is not Firestore Native; it will not be modified")
        print(f"Reusing Firestore in {existing.get('locationId', 'its existing location')}")
    else:
        gc.call("firestore", "databases", "create", "--database=(default)", "--location", args.database_location or args.region, "--type=firestore-native", "--edition=standard", "--delete-protection")
    accounts = gc.call("iam", "service-accounts", "list") or []
    existing_emails = {a.get("email") for a in accounts}
    roles = {
        "docksuno-runtime": ["roles/datastore.user", "roles/aiplatform.user", "roles/logging.logWriter"],
        "docksuno-build": ["roles/run.builder"],
        "docksuno-supervisor": ["roles/datastore.viewer", "roles/aiplatform.user", "roles/logging.logWriter"],
    }
    for name, grants in roles.items():
        email = f"{name}@{args.project}.iam.gserviceaccount.com"
        if email not in existing_emails:
            gc.call("iam", "service-accounts", "create", name, "--display-name", name)
        for role in grants:
            gc.call("projects", "add-iam-policy-binding", args.project, "--member", f"serviceAccount:{email}", "--role", role, "--condition=None")
    # Cloud Build output contains build logs and resource names, not secret payloads.
    subprocess.run(deploy_command(args), cwd=ROOT, check=True)
    service = gc.call("run", "services", "describe", args.service, "--region", args.region)
    result = {"project": args.project, "project_number": project["projectNumber"], "region": args.region,
              "service": args.service, "url": service.get("status",{}).get("url"),
              "revision": service.get("status",{}).get("latestReadyRevisionName"),
              "public_http": args.public, "collection_prefix": "docksuno_", "live_model": args.live_model,
              "auth_mode": "named_sessions", "named_users_provisioned": False, "native_voice_verified": False, "enterprise_verified": False}
    target = ROOT / ".local/cloud/deployment.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))
    print("Deployment metadata saved. Run authenticated synthetic workflow and native voice checks next.")


def main():
    args = parser().parse_args()
    validate(args)
    if args.apply: apply(args)
    else: preview(args)


if __name__ == "__main__":
    try: main()
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Deployment stopped: {exc}", file=sys.stderr)
        sys.exit(1)
