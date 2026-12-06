#!/usr/bin/env python3
"""Register an existing ADK runtime with an existing Gemini Enterprise app. Dry-run default."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def payload(engine):
    return {"displayName": "DockSuno Supervisor", "description": "Review warehouse receiving discrepancies, inspect exact receipt revisions and open human approval links. Read-only agent; no stock changes without human approval.",
            "adkAgentDefinition": {"provisionedReasoningEngine": {"reasoningEngine": engine}}}


def host(location):
    return "discoveryengine.googleapis.com" if location == "global" else f"{location}-discoveryengine.googleapis.com"


def endpoint(project, location, app):
    return f"https://{host(location)}/v1alpha/projects/{project}/locations/{location}/collections/default_collection/engines/{app}/assistants/default_assistant/agents"


def normalize_runtime(resource, project, project_number):
    match = re.fullmatch(r"projects/([^/]+)/locations/([a-z0-9-]+)/reasoningEngines/([a-zA-Z0-9_-]+)", resource or "")
    if not match or match.group(1) not in {project, str(project_number)}:
        raise ValueError("Runtime belongs to a different project or has an invalid resource name")
    return f"projects/{project_number}/locations/{match.group(2)}/reasoningEngines/{match.group(3)}"


def same_runtime(resource, expected, project, project_number):
    try:
        return normalize_runtime(resource, project, project_number) == expected
    except ValueError:
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True)
    p.add_argument("--location", choices=["global", "us", "eu"], default="global")
    p.add_argument("--app", required=True, help="Existing Gemini Enterprise app/engine ID")
    p.add_argument("--runtime", required=True, help="Existing full projects/.../locations/.../reasoningEngines/... resource")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", args.project) or not re.fullmatch(r"[a-zA-Z0-9_-]+", args.app):
        raise ValueError("Invalid project or app identifier")
    if not re.fullmatch(rf"projects/(?:{re.escape(args.project)}|[0-9]+)/locations/[a-z0-9-]+/reasoningEngines/[a-zA-Z0-9_-]+", args.runtime):
        raise ValueError("Runtime must use the selected project ID or a project number; numeric ownership is verified before registration")
    url = endpoint(args.project, args.location, args.app)
    data = payload(args.runtime)
    if not args.apply:
        print("DRY RUN — no cloud calls or changes")
        print(json.dumps({"method": "POST", "url": url, "body": data}, indent=2))
        print("Requires Gemini Enterprise Admin, Discovery Engine API, an existing app, runtime, and eligible Standard/Plus or Pay-as-you-go agent-creation quota.")
        return
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    session = AuthorizedSession(credentials)
    headers = {"X-Goog-User-Project": args.project}
    project_response = session.get(f"https://cloudresourcemanager.googleapis.com/v3/projects/{args.project}", headers=headers, timeout=30)
    project_response.raise_for_status()
    project_number = project_response.json()["name"].rsplit("/", 1)[-1]
    runtime = normalize_runtime(args.runtime, args.project, project_number)
    runtime_region = runtime.split("/")[3]
    runtime_response = session.get(f"https://{runtime_region}-aiplatform.googleapis.com/v1/{runtime}", headers=headers, timeout=30)
    runtime_response.raise_for_status()
    runtime = normalize_runtime(runtime_response.json()["name"], args.project, project_number)
    data = payload(runtime)
    # First verify existing application access and avoid spending agent-creation quota twice.
    page, existing = None, None
    while True:
        response = session.get(url, headers=headers, params={"pageToken": page} if page else None, timeout=30)
        response.raise_for_status()
        content = response.json()
        for agent in content.get("agents", []):
            engine = agent.get("adkAgentDefinition", {}).get("provisionedReasoningEngine", {}).get("reasoningEngine")
            if same_runtime(engine, runtime, args.project, project_number):
                existing = agent
                break
            if agent.get("displayName") == data["displayName"]:
                raise RuntimeError("An agent named DockSuno Supervisor points to a different runtime. Review it manually; no duplicate or overwrite performed.")
        if existing or not content.get("nextPageToken"):
            break
        page = content["nextPageToken"]
    if existing:
        result = existing
    else:
        response = session.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
    name = result.get("name", "")
    if "/agents/" not in name:
        raise RuntimeError("Registration did not return an agent resource; verify dashboard before retrying")
    # Read the created resource rather than declaring success from POST alone.
    verified = session.get(f"https://{host(args.location)}/v1alpha/{name}", headers=headers, timeout=30)
    verified.raise_for_status()
    agent = verified.json()
    expected = agent.get("adkAgentDefinition", {}).get("provisionedReasoningEngine", {}).get("reasoningEngine")
    if normalize_runtime(expected, args.project, project_number) != runtime:
        raise RuntimeError("Registered runtime does not match requested runtime")
    record = {"agent": name, "runtime": expected, "app": args.app, "location": args.location, "registration_verified": True, "enterprise_user_journey_verified": False}
    target = ROOT / ".local/cloud/enterprise.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2)+"\n")
    print(json.dumps(record, indent=2))
    print("Registration resource verified. Test an actual Enterprise conversation and human approval link next.")


if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print(f"Enterprise registration stopped: {exc}", file=sys.stderr)
        sys.exit(1)
