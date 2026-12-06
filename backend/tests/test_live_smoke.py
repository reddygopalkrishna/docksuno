"""Offline checks for the published native smoke harness; no provider calls."""
import asyncio
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import httpx
import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "verify_live.py"
spec = importlib.util.spec_from_file_location("docksuno_live_smoke", SCRIPT)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


@pytest.fixture
def credentials(tmp_path):
    path = tmp_path / "private.json"
    path.write_text(json.dumps({"users": [
        {"username": "worker.test", "password": "private-worker-password", "role": "operator"},
        {"username": "reviewer.test", "password": "private-reviewer-password", "role": "supervisor"},
    ]}))
    path.chmod(0o600)
    return path


def test_run_requires_explicit_auth_mode_and_check_does_not():
    assert smoke.arguments(["--check"]).credentials_file is None
    with pytest.raises(SystemExit): smoke.arguments(["--run"])
    with pytest.raises(SystemExit): smoke.arguments(["--run", "--credentials-file", "private.json", "--dev-auth"])


@pytest.mark.parametrize("base,health", [
    ("https://review.example", {"dev_auth": True}),
    ("http://127.0.0.1:8000", {"dev_auth": False}),
    ("http://localhost:8000", {"dev_auth": True, "public_sandbox": True}),
])
def test_legacy_tokens_cannot_target_public_or_unconfigured_server(base, health):
    with pytest.raises(ValueError): smoke.SmokeAuth(base, health, dev_auth=True)


def test_legacy_tokens_need_explicit_environment_values(monkeypatch):
    monkeypatch.delenv("DOCKSUNO_OPERATOR_TOKEN", raising=False)
    auth = smoke.SmokeAuth("http://localhost:8000", {"dev_auth": True}, dev_auth=True)
    with pytest.raises(ValueError): asyncio.run(auth.login(None))


def test_world_readable_credentials_rejected_without_request(credentials):
    credentials.chmod(0o644)
    auth = smoke.SmokeAuth("https://review.example", {}, credentials)
    with pytest.raises(ValueError, match="chmod 600"):
        asyncio.run(auth.login(None))


def test_malformed_or_duplicate_role_credentials_rejected(credentials):
    credentials.write_text('{"users":[{"role":"operator"},{"role":"operator"}]}')
    auth = smoke.SmokeAuth("https://review.example", {}, credentials)
    with pytest.raises(ValueError, match="exactly two named users"):
        asyncio.run(auth.login(None))


def test_login_isolated_role_cookies_csrf_and_logout(credentials):
    requests, revoked = [], set()

    def server(request):
        requests.append(request)
        if request.url.path == "/api/auth/login":
            body = json.loads(request.content)
            assert set(body) == {"username", "password"}  # No client role claim.
            assert request.headers["origin"] == "https://review.example"
            role = "operator" if body["username"] == "worker.test" else "supervisor"
            return httpx.Response(200, json={"user": {"id": body["username"], "role": role}, "csrf_token": "csrf-" + role}, headers={"Set-Cookie": f"docksuno_session=cookie-{role}; HttpOnly; Secure; SameSite=Strict; Path=/"})
        role = "operator" if "cookie-operator" in request.headers["cookie"] else "supervisor"
        assert request.headers["x-csrf-token"] == "csrf-" + role
        if request.url.path == "/api/auth/logout":
            revoked.add(role)
            return httpx.Response(204)
        return httpx.Response(401 if role in revoked else 200, json={})

    async def run():
        async with httpx.AsyncClient(base_url="https://review.example", transport=httpx.MockTransport(server)) as http:
            auth = smoke.SmokeAuth("https://review.example", {}, credentials)
            await auth.login(http)
            assert len(http.cookies) == 0
            assert auth.headers["operator"]["Cookie"] == "docksuno_session=cookie-operator"
            assert auth.headers["supervisor"]["Cookie"] == "docksuno_session=cookie-supervisor"
            assert auth.websocket_headers() == {"Cookie": "docksuno_session=cookie-operator"}
            assert auth.websocket_frame("en-IN") == {"type": "auth", "csrf_token": "csrf-operator", "locale": "en-IN"}
            assert await auth.logout_and_verify(http)
    asyncio.run(run())
    assert not any("authorization" in r.headers for r in requests)
    assert smoke.safe_error(RuntimeError("cookie-operator csrf-supervisor private-worker-password")) == "[redacted] [redacted] [redacted]"


def test_server_identity_mismatch_aborts(credentials):
    async def run():
        def server(request):
            return httpx.Response(200, json={"user": {"id": "worker.test", "role": "supervisor"}, "csrf_token": "x"}, headers={"Set-Cookie": "docksuno_session=y"})
        async with httpx.AsyncClient(base_url="https://review.example", transport=httpx.MockTransport(server)) as http:
            with pytest.raises(RuntimeError, match="unexpected session identity"):
                await smoke.SmokeAuth("https://review.example", {}, credentials).login(http)
    asyncio.run(run())


def test_existing_report_is_never_overwritten(tmp_path):
    report = tmp_path / "retained.json"; report.write_text('{"verified":false,"reason":"original failure"}')
    before = report.read_bytes()
    result = subprocess.run([sys.executable, str(SCRIPT), "--check", "--report", str(report)], capture_output=True, text=True)
    assert result.returncode == 2 and "Existing report retained" in result.stderr
    assert report.read_bytes() == before


def test_check_only_performs_two_public_reads(tmp_path, monkeypatch):
    requests = []
    def server(request):
        requests.append((request.method, request.url.path))
        return httpx.Response(200, json={"database": "firestore-emulator"} if request.url.path.endswith("health") else {"configured": True})
    client = httpx.AsyncClient
    monkeypatch.setattr(smoke.httpx, "AsyncClient", lambda **kwargs: client(**kwargs, transport=httpx.MockTransport(server)))
    monkeypatch.setattr(smoke, "connect", lambda *a, **k: pytest.fail("Check mode opened a provider connection"))
    monkeypatch.setattr(smoke, "REPORT_PATH", tmp_path / "check.json")
    monkeypatch.setattr(smoke, "REPORT", {})
    assert asyncio.run(smoke.main(smoke.arguments(["--check"]))) == 0
    assert requests == [("GET", "/api/health"), ("GET", "/api/voice/status")]


@pytest.mark.parametrize("wms,fail_wms", [(False, False), (True, False), (True, True)])
def test_mock_full_cookie_flow_one_websocket_and_optional_wms(credentials, tmp_path, monkeypatch, wms, fail_wms):
    state = {"receipt": None, "connections": 0, "wms": [], "revoked": set(), "posts": 0}
    frames, http_requests = [], []
    def server(request):
        path = request.url.path
        http_requests.append(path)
        if path.endswith("health"):
            return httpx.Response(200, json={"database": "firestore-emulator", "wms_enabled": wms})
        if path.endswith("voice/status"):
            return httpx.Response(200, json={"configured": True, "provider": "mock", "model": "mock-live"})
        if path.endswith("auth/login"):
            username = json.loads(request.content)["username"]
            role = "operator" if username == "worker.test" else "supervisor"
            return httpx.Response(200, json={"user": {"id": username, "role": role}, "csrf_token": "csrf-" + role}, headers={"Set-Cookie": f"docksuno_session={role}; Path=/"})
        role = request.headers["cookie"].split("=", 1)[1]
        assert request.headers["x-csrf-token"] == "csrf-" + role
        assert request.headers["origin"] == "https://review.example"
        assert "authorization" not in request.headers
        if path.endswith("auth/logout"):
            state["revoked"].add(role); return httpx.Response(204)
        if path.endswith("auth/me"):
            return httpx.Response(401 if role in state["revoked"] else 200, json={})
        if path == "/api/receipts" and request.method == "POST":
            body = json.loads(request.content)
            assert body["delivery_id"].startswith("WMS-SYNTH-VOICE-" if wms else "LIVE-SMOKE-")
            state["receipt"] = {"id": "a" * 32, "delivery_id": body["delivery_id"], "revision": 1, "status": "draft", "lines": []}
        elif path.endswith("approve"):
            if role != "supervisor": return httpx.Response(403, json={"detail": "Forbidden"})
            state["receipt"]["status"] = "approved"
        elif path.endswith("confirm"):
            assert role == "operator"; state["receipt"]["status"] = "awaiting_approval"
        elif path.endswith("commit"):
            assert state["receipt"]["status"] in {"approved", "committed"}
            if state["receipt"]["status"] != "committed": state["posts"] += 1
            state["receipt"].update(status="committed", result={"receipt_number": "TEST-1", "case_id": "CASE-1"})
        elif path.endswith("reverse"):
            assert role == "supervisor"; state["receipt"]["status"] = "reversed"
        elif path.endswith("wms-sync"):
            operation = "reversed" if state["receipt"]["status"] == "reversed" else "posted"
            state["wms"].append(operation)
            return httpx.Response(200, json={"state": "retry_required" if fail_wms and operation == "posted" else "synced", "result": {"state": operation}})
        return httpx.Response(200, json=deepcopy(state["receipt"]))

    class Socket:
        def __init__(self): self.queue = asyncio.Queue()
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def send(self, raw):
            msg = json.loads(raw); frames.append(msg)
            events = []
            if msg["type"] == "auth":
                assert msg == {"type": "auth", "csrf_token": "csrf-operator", "locale": "en-IN"}
            elif msg["type"] == "text":
                damaged = 2 if "correction" in msg["text"] else 5
                state["receipt"]["revision"] += 1
                state["receipt"]["lines"] = [{"line_id": "tea", "received": 98, "damaged": damaged, "saleable": 98-damaged, "missing": 2}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
                events.append({"type": "receipt", "receipt": deepcopy(state["receipt"])})
            elif msg["type"] == "readback":
                state["receipt"]["readback"] = {"token": "readback-token", "completed": False}
                events.extend([{"type": "receipt", "receipt": deepcopy(state["receipt"])}, {"type": "audio", "data": "AAA="}, {"type": "readback_audio_end"}])
            elif msg["type"] == "readback_played":
                state["receipt"]["readback"]["completed"] = True
                events.extend([{"type": "receipt", "receipt": deepcopy(state["receipt"])}, {"type": "readback_complete"}])
            if msg["type"] in {"auth", "text"}:
                events.extend([{"type": "audio", "data": "AAA="}, {"type": "turn_complete"}])
            for event in events: await self.queue.put(json.dumps(event))
        async def recv(self): return await self.queue.get()

    def connection(url, **kwargs):
        state["connections"] += 1
        assert url.startswith("wss://review.example/api/voice/live/")
        assert kwargs["origin"] == "https://review.example"
        assert kwargs["additional_headers"] == {"Cookie": "docksuno_session=operator"}
        return Socket()
    client = httpx.AsyncClient
    monkeypatch.setattr(smoke.httpx, "AsyncClient", lambda **kwargs: client(**kwargs, transport=httpx.MockTransport(server)))
    monkeypatch.setattr(smoke, "connect", connection)
    monkeypatch.setattr(smoke, "REPORT", {})
    monkeypatch.setattr(smoke, "REPORT_PATH", tmp_path / "run.json")
    monkeypatch.setenv("DOCKSUNO_BASE_URL", "https://review.example")
    args = smoke.arguments(["--run", "--credentials-file", str(credentials)] + (["--wms"] if wms else []))
    if fail_wms:
        with pytest.raises(RuntimeError, match="WMS posting did not complete"):
            asyncio.run(smoke.main(args))
    else:
        assert asyncio.run(smoke.main(args)) == 0
    assert state["connections"] == state["posts"] == 1
    assert state["receipt"]["status"] == "reversed"
    assert state["revoked"] == {"operator", "supervisor"}
    assert state["wms"] == (["posted", "reversed"] if fail_wms else (["posted", "posted", "reversed"] if wms else []))
    report = json.loads(smoke.REPORT_PATH.read_text())
    assert report["review_mode"] == "api_simulated_human_actions"
    assert report["auth_mode"] == "named_cookie_sessions" and report["provider_attempts"] == 1
    if fail_wms:
        assert report["wms_error"] and report["reversed"] and report["wms_cleanup_verified"]
        assert not report.get("verified")
    else:
        assert report["verified"] and report["logout_revocation_verified"]
    assert all(secret not in smoke.REPORT_PATH.read_text() for secret in ["private-worker-password", "private-reviewer-password", "csrf-operator", "csrf-supervisor"])
