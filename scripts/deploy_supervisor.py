#!/usr/bin/env python3
"""Prepare/deploy the read-only supervisor ADK agent. No cloud calls without --apply."""
from __future__ import annotations
import argparse
import base64
import io
import tarfile
from contextlib import contextmanager
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def working_directory(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True)
    p.add_argument("--region", default="us-central1")
    p.add_argument("--public-url", required=True, help="Verified Cloud Run HTTPS URL used in revision-bound review links")
    p.add_argument("--model", default="gemini-3.8-flash", help="Current Cloud model; availability still requires a project-level query test")
    p.add_argument("--existing-engine", help="Full existing reasoningEngines resource to update instead of creating")
    p.add_argument("--prepare", action="store_true", help="Build a local source package and validate SDK config; no cloud calls")
    p.add_argument("--apply", action="store_true", help="Deploy to Agent Runtime using ADC")
    return p


def validate(args):
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", args.project) or args.project.startswith("demo-"):
        raise ValueError("A real project ID is required")
    if not re.fullmatch(r"[a-z0-9-]+", args.region) or not re.fullmatch(r"[a-zA-Z0-9._-]+", args.model):
        raise ValueError("Invalid region or model")
    url = urlparse(args.public_url)
    if url.scheme != "https" or not url.netloc or url.username or url.password or url.query or url.fragment or url.path not in {"", "/"}:
        raise ValueError("Provide the verified HTTPS application origin without credentials/query/fragment")
    if args.existing_engine and not re.fullmatch(rf"projects/(?:{re.escape(args.project)}|[0-9]+)/locations/{re.escape(args.region)}/reasoningEngines/[a-zA-Z0-9_-]+", args.existing_engine):
        raise ValueError("Existing engine must use the selected project ID or a project number and selected region; numeric ownership is verified before update")


def base_config(args):
    return {
        "display_name": "DockSuno Supervisor", "description": "Read-only discrepancy review assistant with revision-bound human approval links.",
        "service_account": f"docksuno-supervisor@{args.project}.iam.gserviceaccount.com",
        "env_vars": {"DOCKSUNO_AGENT_READ_ONLY": "1", "GOOGLE_CLOUD_PROJECT": args.project,
                     "GOOGLE_CLOUD_LOCATION": args.region, "GOOGLE_GENAI_USE_VERTEXAI": "true",
                     "DOCKSUNO_COLLECTION_PREFIX": "docksuno_", "DOCKSUNO_PUBLIC_URL": args.public_url.rstrip('/'),
                     "GEMINI_SUPERVISOR_MODEL": args.model},
        "agent_framework": "google-adk", "python_version": "3.12", "min_instances": 0, "max_instances": 1,
        "resource_limits": {"cpu": "1", "memory": "1Gi"}, "container_concurrency": 4,
    }


def prepare(args, destination):
    # This is the same operation schema used by the installed/pinned official ADK CLI
    # for its source deployment. The SDK validates the resulting config below.
    from google.adk.cli.cli_deploy import _AGENT_ENGINE_CLASS_METHODS
    from vertexai import types
    package = destination / "docksuno_runtime"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    shutil.copytree(ROOT / "backend/docksuno", package / "docksuno", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (package / "agent_engine_app.py").write_text('''import os
import logging
import sys
logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout, force=True)
import vertexai
from google.adk.apps import App
from vertexai.agent_engines import AdkApp
from .docksuno.agents import create_supervisor_agent
from .docksuno.deployment_observability import attach_tool_logging
vertexai.init(project=os.environ["GOOGLE_CLOUD_PROJECT"], location=os.environ["GOOGLE_CLOUD_LOCATION"])
agent = attach_tool_logging(create_supervisor_agent())
adk_app = AdkApp(app=App(name="docksuno_supervisor", root_agent=agent), enable_tracing=False)
''')
    requirements = package / "requirements.txt"
    subprocess.run(["uv", "export", "--project", str(ROOT / "backend"), "--frozen", "--no-dev", "--extra", "deploy", "--no-emit-project", "--no-hashes", "--format", "requirements-txt", "--output-file", str(requirements)], check=True, capture_output=True, text=True)
    exported = requirements.read_text()
    if any(line.startswith(("-e ", "file:")) or " @ file:" in line for line in exported.splitlines()):
        raise RuntimeError("Runtime requirements contain a machine-local dependency")
    config = {**base_config(args), "source_packages": ["docksuno_runtime"],
              "entrypoint_module": "docksuno_runtime.agent_engine_app", "entrypoint_object": "adk_app",
              "requirements_file": "docksuno_runtime/requirements.txt", "class_methods": _AGENT_ENGINE_CLASS_METHODS}
    types.AgentEngineConfig.model_validate(config)
    from vertexai._genai import _agent_engines_utils
    with working_directory(destination):
        archive = _agent_engines_utils._create_base64_encoded_tarball(source_packages=config["source_packages"])
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(archive)), mode="r:gz") as tar:
        paths = set(tar.getnames())
        expected = {"docksuno_runtime/agent_engine_app.py", "docksuno_runtime/docksuno/agents.py", config["requirements_file"]}
        if not expected.issubset(paths) or any(name.startswith("/") or ".." in Path(name).parts for name in paths):
            raise RuntimeError("Invalid Agent Runtime archive paths")
    # Import the staged package in a clean process with no credentials/model calls.
    # This catches missing relative imports and runtime requirements before upload.
    env = dict(os.environ)
    env.update(config["env_vars"])
    env.pop("FIRESTORE_EMULATOR_HOST", None)
    for key in ["DOCKSUNO_OPERATOR_TOKEN", "DOCKSUNO_SUPERVISOR_TOKEN", "GEMINI_API_KEY", "GOOGLE_API_KEY"]:
        env.pop(key, None)
    smoke = "import importlib,socket,sys; sys.path.insert(0,sys.argv[1]); socket.socket.connect=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Network forbidden during package validation')); m=importlib.import_module('docksuno_runtime.agent_engine_app'); assert m.adk_app is not None; assert {t.__name__ for t in m.agent.tools} == {'list_pending_receipts','inspect_receipt','open_revision_review'}; assert m.agent.after_tool_callback is not None"
    subprocess.run([sys.executable, "-c", smoke, str(destination)], env=env, check=True, capture_output=True, text=True)
    return config


def main():
    args = parser().parse_args()
    validate(args)
    if not args.prepare and not args.apply:
        print("DRY RUN — no files changed or cloud calls")
        print(json.dumps(base_config(args), indent=2))
        print("Requires ADC, active billing, Agent Runtime API/quotas and pre-created dedicated supervisor identity.")
        print("Run --prepare to validate source packaging locally, then --apply only after readiness checks.")
        return
    with tempfile.TemporaryDirectory(prefix="docksuno-runtime-") as tmp:
        config = prepare(args, Path(tmp))
        if not args.apply:
            print(json.dumps({"source_package_validated": True, "source_import_validated": True, "source_archive_validated": True, "vertexai_version": importlib.metadata.version("google-cloud-aiplatform"), "adk_version": importlib.metadata.version("google-adk"), "operation_names": [m["name"] for m in config["class_methods"]], "cloud_calls": 0}, indent=2))
            return
        import vertexai
        # No HTTP role secrets, API keys or emulator variables are sent to this agent.
        record = ROOT / ".local/cloud/runtime.json"
        if record.exists() and not args.existing_engine:
            raise RuntimeError("A runtime deployment record exists. Review it and pass --existing-engine explicitly to update; avoiding duplicate deployment.")
        client = vertexai.Client(project=args.project, location=args.region)
        if args.existing_engine:
            from google.cloud import resourcemanager_v3
            project = resourcemanager_v3.ProjectsClient().get_project(name=f"projects/{args.project}")
            project_number = project.name.rsplit("/", 1)[-1]
            owner = args.existing_engine.split("/")[1]
            if owner not in {args.project, project_number}:
                raise RuntimeError("Existing runtime belongs to a different project; no update performed")
            current = client.agent_engines.get(name=args.existing_engine)
            args.existing_engine = current.api_resource.name
            with working_directory(tmp):
                result = client.agent_engines.update(name=args.existing_engine, config=config)
        else:
            with working_directory(tmp):
                result = client.agent_engines.create(config=config)
        name = result.api_resource.name
        info = {"name": name, "project": args.project, "region": args.region, "model": args.model,
                "public_url": args.public_url, "read_only": True, "enterprise_registered": False}
        record.parent.mkdir(parents=True, exist_ok=True)
        record.write_text(json.dumps(info, indent=2)+"\n")
        print(json.dumps(info, indent=2))
        print("Runtime created/updated. Verify a real query before registering in Gemini Enterprise.")


if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print(f"Supervisor deployment stopped: {exc}", file=sys.stderr)
        sys.exit(1)
