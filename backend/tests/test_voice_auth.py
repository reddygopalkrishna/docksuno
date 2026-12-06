"""Native WebSocket session boundaries, with no provider or network calls."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from docksuno import voice


@pytest.mark.parametrize("status", [401, 403])
def test_auth_failure_never_constructs_provider(monkeypatch, status):
    seen = []

    def authenticate(socket, auth):
        seen.append((socket.cookies.get("docksuno_session"), socket.headers.get("origin"), auth.get("csrf_token")))
        raise HTTPException(status, "Private reason must not escape")

    monkeypatch.setattr(voice, "authenticate_websocket", authenticate)
    monkeypatch.setattr(voice, "voice_settings", lambda: pytest.fail("Provider setup reached before authentication"))
    app = FastAPI(); app.include_router(voice.router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test", headers={"cookie": "docksuno_session=opaque", "origin": "https://docksuno.example"}) as ws:
            ws.send_json({"type": "auth", "csrf_token": "csrf-value"})
            assert ws.receive_json() == {"type": "error", "code": "auth_required", "message": "Session ended. Sign in again."}
            with pytest.raises(WebSocketDisconnect) as closed:
                ws.receive_json()
            assert closed.value.code == 1008
    assert seen == [("opaque", "https://docksuno.example", "csrf-value")]


def test_audio_frame_checks_do_not_read_persisted_sessions(monkeypatch):
    calls = []
    monkeypatch.setattr(voice, "validate_actor_session", lambda actor, *, persisted=False: calls.append(persisted))

    async def run():
        guard = voice.VoiceSessionGuard({"id": "named-operator"})
        for _ in range(80):
            await guard.check()
        assert calls == [False] * 80
        await guard.check(persisted=True)
        assert calls[-3:] == [False, True, False]
    asyncio.run(run())


def test_failed_session_check_cannot_be_reused_by_model(monkeypatch):
    checks = []

    def invalid(actor, *, persisted=False):
        checks.append(persisted)
        raise HTTPException(401, "Revoked")

    monkeypatch.setattr(voice, "validate_actor_session", invalid)

    async def run():
        guard = voice.VoiceSessionGuard({"id": "named-operator"})
        for _ in range(2):
            with pytest.raises(voice.VoiceAuthenticationEnded):
                await guard.check(persisted=True)
        assert guard.ended.is_set()
        assert checks == [False]
    asyncio.run(run())


@pytest.mark.parametrize("action", ["tool", "tool_read", "tool_batch", "tool_prepare", "prepare", "complete", "interrupt", "pcm_expired", "idle_logout"])
def test_revoked_native_session_stops_actions_and_closes_provider(monkeypatch, action):
    state = {"revoked": False, "expired": False, "runner_closed": False, "client_closed": False}
    writes, checks = [], []
    actor = {"id": "worker-123", "role": "operator", "_session_id": "opaque-session"}
    receipt = {"id": "test", "revision": 1, "status": "draft", "lines": [
        {"line_id": "tea", "sku": "TEA-100", "name": "Assam Tea", "received": 98, "damaged": 2, "saleable": 96, "expected": 100, "missing": 2},
    ]}
    canonical = "Assam Tea: 98 received, 2 damaged; 96 saleable, 2 quarantined and 2 missing."
    if action == "interrupt":
        receipt.update(status="readback_ready", readback={"token": "review", "text": canonical, "completed": False})

    def validate(current, *, persisted=False):
        assert current is actor
        checks.append(persisted)
        if state["expired"] or (persisted and state["revoked"]):
            raise HTTPException(401, "Session is no longer valid")

    class Service:
        def get_receipt(self, _): return deepcopy(receipt)
        def update_lines(self, *args): writes.append("count"); return deepcopy(receipt)
        def interrupt(self, *args): writes.append("interrupt"); return deepcopy(receipt)
        def prepare_readback(self, *args):
            writes.append("prepare")
            receipt.update(status="readback_ready", readback={"token": "review", "text": canonical, "completed": False})
            return deepcopy(receipt)
        def complete_readback(self, *args): writes.append("complete"); return deepcopy(receipt)

    class Client:
        def __init__(self, **kwargs): self.aio = self
        async def aclose(self): state["client_closed"] = True

    class Runner:
        def __init__(self, **kwargs): self.agent = kwargs["agent"]
        async def close(self): state["runner_closed"] = True
        async def run_live(self, **kwargs):
            base = dict(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False, turn_complete=False)
            queue = kwargs["live_request_queue"]
            await queue.get()
            yield SimpleNamespace(**{**base, "turn_complete": True})
            if action == "idle_logout":
                state["revoked"] = True
                await asyncio.Future()
            elif action.startswith("tool"):
                await queue.get()  # A worker utterance, not model authorization.
                state["revoked"] = True
                args = {"expected_revision": 1, "line_id": "tea", "received": 98, "damaged": 2}
                tool_name = {"tool": "propose_counts", "tool_read": "get_receipt", "tool_batch": "propose_receipt_counts", "tool_prepare": "prepare_readback"}[action]
                decision = await self.agent.before_tool_callback(SimpleNamespace(name=tool_name), args, None)
                if decision is None:
                    next(t for t in self.agent.tools if t.__name__ == "propose_counts")(**args)
            elif action == "interrupt":
                await queue.get()
                state["revoked"] = True
                yield SimpleNamespace(**{**base, "interrupted": True})
            elif action == "complete":
                await queue.get()  # Readback requested with a still-valid session.
                yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text=canonical, finished=True), "content": SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=b"\x00\x00"))])})
                yield SimpleNamespace(**{**base, "turn_complete": True})
            await asyncio.Future()

    monkeypatch.setattr(voice, "authenticate_websocket", lambda socket, auth: actor)
    monkeypatch.setattr(voice, "validate_actor_session", validate)
    monkeypatch.setattr(voice, "_SESSION_RECHECK_SECONDS", 0.01 if action == "idle_logout" else 60)
    monkeypatch.setattr(voice, "get_service", Service)
    monkeypatch.setattr(voice, "voice_settings", lambda: {"configured": True, "provider": "developer", "model": "test-live"})
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(voice.router)
    messages = []
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "csrf_token": "csrf"})
            while not messages or messages[-1]["type"] != "turn_complete": messages.append(ws.receive_json())
            if action.startswith("tool") or action == "interrupt":
                ws.send_json({"type": "text", "text": "Assam Tea 98 received 2 damaged"})
            elif action == "prepare":
                state["revoked"] = True
                ws.send_json({"type": "readback", "expected_revision": 1})
            elif action == "complete":
                ws.send_json({"type": "readback", "expected_revision": 1})
                while True:
                    message = ws.receive_json()
                    if message["type"] == "readback_audio_end": break
                assert ws.receive_json()["type"] == "turn_complete"
                state["revoked"] = True
                ws.send_json({"type": "readback_played", "expected_revision": 1, "token": "review"})
            elif action == "pcm_expired":
                state["expired"] = True
                ws.send_json({"type": "audio", "data": "AAA="})
            while True:
                message = ws.receive_json()
                if message["type"] == "error": break
            assert message["code"] == "auth_required"
            with pytest.raises(WebSocketDisconnect) as closed:
                ws.receive_json()
            assert closed.value.code == 1008
    assert writes == (["prepare"] if action == "complete" else [])
    assert checks.count(True) >= (1 if action == "pcm_expired" else 2)
    assert state["runner_closed"] and state["client_closed"]
    assert "test" not in voice._ACTIVE_VOICE_RECEIPTS
