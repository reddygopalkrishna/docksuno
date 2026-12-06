#!/usr/bin/env python3
"""Verify the real DockSuno ADK/Gemini connection with a synthetic receipt.

Run with the backend venv. Default/--check only inspects the running local API.
--run intentionally contacts the configured Gemini provider through the backend.
Credentials and app tokens are read from environment, never command-line flags.
Optional --initial-audio and --correction-audio accept 16kHz mono PCM16 WAVs.
The harness keeps streaming silence after each fixture so native VAD can end
the turn, matching an idle microphone. Override --audio-tail-ms to reproduce
the older 1000ms behavior; reports record the exact padding used.
Text mode proves native output/tool execution, not microphone recognition.
The test posts and reverses its own synthetic receipt, keeping net stock unchanged.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import contextlib
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import sys
import time
from urllib.parse import urlparse, urlunparse
from uuid import uuid4
import wave

import httpx
from websockets.asyncio.client import connect


REPORT: dict = {}
REPORT_PATH = Path(__file__).resolve().parent.parent / ".local" / "live-smoke-last.json"
RECORDED_AUDIO: dict[str, bytearray] = {}


def export_recorded_audio(directory):
    if not directory:
        return
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    for name, pcm in RECORDED_AUDIO.items():
        path = directory / (name + ".wav")
        with wave.open(str(path), "wb") as target:
            target.setnchannels(1)
            target.setsampwidth(2)
            target.setframerate(16000 if name.startswith("input-") else 24000)
            target.writeframes(pcm)
        files.append({"path": str(path), "pcm_bytes": len(pcm), "sample_rate": 16000 if name.startswith("input-") else 24000})
    checkpoint(recorded_audio=files)


def checkpoint(stage: str | None = None, **values):
    if stage is not None:
        REPORT["stage"] = stage
    REPORT.update(values)
    REPORT["updated_at"] = datetime.now(timezone.utc).isoformat()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = REPORT_PATH.with_suffix(REPORT_PATH.suffix + ".tmp")
    temporary.write_text(json.dumps(REPORT, indent=2), encoding="utf-8")
    temporary.replace(REPORT_PATH)


def safe_error(error: Exception) -> str:
    text = str(error) or type(error).__name__
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "DOCKSUNO_OPERATOR_TOKEN", "DOCKSUNO_SUPERVISOR_TOKEN"):
        value = os.getenv(key)
        if value:
            text = text.replace(value, "[redacted]")
    text = re.sub(r"AIza[0-9A-Za-z_-]+", "[redacted]", text)
    return text[:1500]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Read status without opening a Gemini session (default)")
    mode.add_argument("--run", action="store_true", help="Run a real Gemini session and a synthetic receipt workflow")
    parser.add_argument("--report", type=Path, help="Checkpoint report path; default .local/live-smoke-last.json. Contains only synthetic test data, no credentials.")
    parser.add_argument("--barge-in", action="store_true", help="Send correction while the initial response is still speaking and require a provider interruption event")
    parser.add_argument("--initial-audio", type=Path, help="Optional 16kHz mono PCM16 WAV stating tea 98/5 and biscuits 40/0")
    parser.add_argument("--correction-audio", type=Path, help="Optional WAV correcting tea damage to 2")
    parser.add_argument("--clarification-audio", type=Path, help="One explicit-name clarification WAV after an ambiguous initial turn; never silently retries")
    parser.add_argument("--resume-receipt", help="Resume native readback of an unconfirmed LIVE-SMOKE synthetic receipt whose corrected counts are already saved")
    parser.add_argument("--audio-tail-ms", type=int, default=3000, help="Continue PCM silence after each WAV for native VAD (default 3000ms; 1000 reproduces the previous harness)")
    parser.add_argument("--locale", choices=["en-IN", "te-IN", "hi-IN", "kn-IN"], default="en-IN", help="Selected native locale; records the actual requested language")
    parser.add_argument("--repeat-initial", type=int, choices=[0, 1, 2], default=0, help="Maximum explicit spoken initial-count repeats after clarification (recorded, never hidden)")
    parser.add_argument("--audio-record-dir", type=Path, help="Save synthetic input and native PCM output by test stage for demo evidence")
    parser.add_argument("--capture-dir", type=Path, help="Pause at named synthetic-demo checkpoints until NAME.continue exists for real UI capture")
    parser.add_argument("--browser-approval", action="store_true", help="Wait for actual browser confirmation/approval/posting instead of simulating those actions over HTTP")
    return parser.parse_args()


def load_audio(path: Path | None) -> bytes | None:
    if not path:
        return None
    with wave.open(str(path), "rb") as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, 16000):
            raise ValueError("Audio fixtures must be mono 16-bit PCM WAV at 16000 Hz")
        if source.getnframes() > 16000 * 45:
            raise ValueError("Keep each synthetic audio fixture below 45 seconds")
        return source.readframes(source.getnframes())


async def main(args) -> int:
    if not 0 <= args.audio_tail_ms <= 5000:
        raise ValueError("--audio-tail-ms must be between 0 and 5000")
    base = os.getenv("DOCKSUNO_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    parsed = urlparse(base)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Base URL must not contain credentials, query parameters or fragments")
    if parsed.scheme not in {"http", "https"} or (parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}):
        raise ValueError("Use HTTPS for a remote DockSuno endpoint")
    report = REPORT
    report["locale"] = args.locale
    report.update({"verified_at": datetime.now(timezone.utc).isoformat(), "provider_verified": False, "native_microphone_verified": False, "input_mode": "audio_fixtures" if args.initial_audio and args.correction_audio else "text_or_mixed", "audio_tail_ms": args.audio_tail_ms, "metrics": [], "audio_bytes": 0, "interruptions": 0, "workflow_verified": False, "transcripts": [], "event_counts": {}})
    checkpoint("preflight")
    async with httpx.AsyncClient(base_url=base, timeout=20) as http:
        health_response = await http.get("/api/health")
        health_response.raise_for_status()
        health = health_response.json()
        status_response = await http.get("/api/voice/status")
        status_response.raise_for_status()
        status = status_response.json()
        checkpoint(provider=status.get("provider"), model=status.get("model"), configured=status.get("configured"), database=health.get("database"))
        if not args.run:
            report["mode"] = "preflight_only"
            report["reason"] = status.get("reason")
            checkpoint("preflight_complete")
            print(json.dumps(report, indent=2))
            return 0 if status.get("configured") else 2
        if not status.get("configured"):
            raise RuntimeError("Native provider is not configured; no real session or receipt was created")
        if health.get("database") != "firestore-emulator" and os.getenv("DOCKSUNO_SMOKE_ALLOW_CLOUD") != "1":
            raise RuntimeError("Cloud receipt writes require DOCKSUNO_SMOKE_ALLOW_CLOUD=1; emulator is the default smoke target")
        initial_audio, correction_audio = load_audio(args.initial_audio), load_audio(args.correction_audio)
        clarification_audio = load_audio(args.clarification_audio)
        checkpoint(fixtures={name: {"path": str(path), "sha256": __import__('hashlib').sha256(path.read_bytes()).hexdigest()} for name, path in (("initial", args.initial_audio), ("correction", args.correction_audio), ("clarification", args.clarification_audio)) if path}, clarification_used=False)
        operator = os.getenv("DOCKSUNO_OPERATOR_TOKEN", "operator-demo" if health.get("demo_auth") else "")
        supervisor = os.getenv("DOCKSUNO_SUPERVISOR_TOKEN", "supervisor-demo" if health.get("demo_auth") else "")
        if not operator or not supervisor:
            raise RuntimeError("Set operator and supervisor test credentials in the environment")

        async def api(path, body=None, role="operator"):
            response = await http.request("GET" if body is None else "POST", "/api" + path, json=body, headers={"Authorization": "Bearer " + (operator if role == "operator" else supervisor)})
            if not response.is_success:
                # Report only the validated application message; never request headers.
                detail = response.json().get("detail", "Application request failed")
                raise RuntimeError(f"Workflow HTTP {response.status_code}: {detail}")
            return response.json()

        checkpoint("creating_synthetic_receipt")
        if args.resume_receipt:
            if not re.fullmatch(r"[a-f0-9]{32}", args.resume_receipt):
                raise ValueError("Invalid synthetic receipt ID")
            receipt = await api("/receipts/" + args.resume_receipt)
            if not receipt["delivery_id"].startswith("LIVE-SMOKE-") or receipt["status"] not in {"draft", "readback_ready"}:
                raise ValueError("Resume is limited to unconfirmed LIVE-SMOKE receipts")
            if {line['line_id']: (line['received'], line['damaged']) for line in receipt['lines']} != {'tea': (98, 2), 'biscuits': (40, 0)}:
                raise ValueError("Saved synthetic counts do not match the corrected test scenario")
            checkpoint(resumed=True)
        else:
            receipt = await api("/receipts", {"po_id": "4821", "delivery_id": "LIVE-SMOKE-" + uuid4().hex[:12]})
        report["receipt_id"] = receipt["id"]
        report["delivery_id"] = receipt["delivery_id"]
        root = "/receipts/" + receipt["id"]
        async def capture_gate(name):
            if not args.capture_dir:
                return
            args.capture_dir.mkdir(parents=True, exist_ok=True)
            (args.capture_dir / (name + ".json")).write_text(json.dumps({"receipt_id": receipt["id"], "delivery_id": receipt["delivery_id"], "receipt": receipt}, indent=2))
            checkpoint("capture_" + name)
            deadline = time.monotonic() + 120
            while not (args.capture_dir / (name + ".continue")).exists():
                if time.monotonic() > deadline:
                    raise TimeoutError("Demo capture checkpoint timed out: " + name)
                await asyncio.sleep(0.25)
        ws_parts = parsed._replace(scheme="wss" if parsed.scheme == "https" else "ws", path=parsed.path + "/api/voice/live/" + receipt["id"])
        checkpoint("connecting", receipt_id=receipt["id"], delivery_id=receipt["delivery_id"])
        stage_audio = 0
        readback_busy = False
        async with connect(urlunparse(ws_parts), origin=f"{parsed.scheme}://{parsed.netloc}", max_size=2**20, open_timeout=15) as ws:
            await ws.send(json.dumps({"type": "auth", "token": operator, "locale": args.locale}))

            async def consume_until(predicate, timeout=60):
                nonlocal receipt, stage_audio, readback_busy
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    try:
                        message = json.loads(await asyncio.wait_for(ws.recv(), max(0.01, deadline - time.monotonic())))
                    except TimeoutError:
                        raise TimeoutError(f"Timed out during {report.get('stage')}; see the partial report for received audio, transcripts and latest receipt") from None
                    kind = message.get("type")
                    report["event_counts"][kind] = report["event_counts"].get(kind, 0) + 1
                    report["last_event"] = kind
                    if kind == "transcript":
                        report["transcripts"].append({"stage": report.get("stage"), "speaker": message.get("speaker"), "finished": message.get("finished"), "text": str(message.get("text", ""))[:1000]})
                        report["transcripts"] = report["transcripts"][-100:]
                        checkpoint()
                    elif kind in {"warning", "status"}:
                        checkpoint(last_status=message.get("message"))
                        if kind == "warning" and message.get("code") == "readback_busy":
                            readback_busy = True
                    if kind in {"error", "readback_unverified"}:
                        raise RuntimeError(message.get("message", "Native voice failed"))
                    if kind == "interrupted":
                        report["interruptions"] += 1
                    if kind == "receipt":
                        receipt = message["receipt"]
                        checkpoint(latest_receipt={"revision": receipt["revision"], "status": receipt["status"], "lines": [{k: line.get(k) for k in ("line_id", "received", "damaged", "saleable", "missing")} for line in receipt["lines"]]})
                    if kind == "audio":
                        pcm = base64.b64decode(message["data"], validate=True)
                        count = len(pcm)
                        if args.audio_record_dir:
                            name = "native-" + re.sub(r"[^a-z0-9_-]", "-", report.get("stage", "unknown"))
                            RECORDED_AUDIO.setdefault(name, bytearray()).extend(pcm)
                        report["audio_bytes"] += count
                        stage_audio += count
                    if kind == "metrics":
                        report["metrics"].append({k: message[k] for k in ("name", "value", "scope") if k in message})
                        checkpoint()
                    if readback_busy and kind == "turn_complete":
                        attempts = report.get("readback_busy_retries", 0)
                        if attempts >= 2:
                            raise RuntimeError("Provider remained busy after two readback retries")
                        readback_busy = False
                        checkpoint(readback_busy_retries=attempts + 1)
                        await ws.send(json.dumps({"type": "readback", "expected_revision": receipt["revision"]}))
                    if predicate(message):
                        checkpoint()
                        return
                raise TimeoutError("Native voice did not produce the expected tool result in time")

            async def send_input(text, audio):
                nonlocal stage_audio
                stage_audio = 0
                if audio is None:
                    checkpoint(last_input_mode="text")
                    await ws.send(json.dumps({"type": "text", "text": text}))
                    return
                # Stream fixture at realtime pace and append silence so VAD can finish.
                if args.audio_record_dir:
                    number = 1 + sum(name.startswith("input-") for name in RECORDED_AUDIO)
                    RECORDED_AUDIO[f"input-{number:02d}"] = bytearray(audio)
                checkpoint(last_input_mode="audio_fixture", last_input_bytes=len(audio), last_input_duration_seconds=round(len(audio)/32000, 2))
                payload = audio + b"\0" * (32 * args.audio_tail_ms)
                for offset in range(0, len(payload), 1280):
                    await ws.send(json.dumps({"type": "audio", "data": base64.b64encode(payload[offset:offset+1280]).decode()}))
                    await asyncio.sleep(0.04)

            def counts_are(damaged):
                values = {line["line_id"]: (line["received"], line["damaged"]) for line in receipt["lines"]}
                return values == {"tea": (98, damaged), "biscuits": (40, 0)}

            checkpoint("waiting_for_greeting")
            await consume_until(lambda m: m.get("type") == "turn_complete" and stage_audio > 0)
            if not args.resume_receipt:
                checkpoint("sending_initial_counts")
                initial_task = None
                initial_text = "For this receipt, tea: 98 received, five damaged. Biscuits: 40 received, zero damaged. Save both line counts using your tools. Do not confirm or approve."
                if args.barge_in:
                    # Read provider events while streaming: queued audio after an
                    # entire silence tail does not prove the assistant is speaking.
                    initial_task = asyncio.create_task(send_input(initial_text, initial_audio))
                else:
                    await send_input(initial_text, initial_audio)
                checkpoint("waiting_for_initial_counts")
                if clarification_audio or args.repeat_initial:
                    await consume_until(lambda m: m.get("type") == "turn_complete" and stage_audio > 0)
                    checkpoint(first_turn_counts_correct=counts_are(5))
                    attempts = max(args.repeat_initial, 1 if clarification_audio else 0)
                    for attempt in range(attempts):
                        if counts_are(5):
                            break
                        checkpoint("sending_explicit_clarification", clarification_used=True, clarification_attempts=attempt + 1)
                        await send_input("For Assam Tea: 98 received, five damaged. For Butter Biscuits: 40 received, zero damaged.", clarification_audio or initial_audio)
                        checkpoint("waiting_for_clarified_counts")
                        await consume_until(lambda m: m.get("type") == "turn_complete" and stage_audio > 0)
                    if not counts_are(5):
                        raise RuntimeError("Initial counts did not match after bounded explicit spoken clarification; no confirmation or posting")
                else:
                    try:
                        await consume_until(lambda m: counts_are(5) and stage_audio > 0 and (m.get("type") == "audio" if args.barge_in else m.get("type") == "turn_complete"))
                    finally:
                        if initial_task is not None:
                            initial_task.cancel()
                            with contextlib.suppress(asyncio.CancelledError):
                                await initial_task
                await capture_gate("initial_counts")
                checkpoint("sending_correction")
                await send_input("Wait, correction: tea has TWO damaged cartons, not five. Received remains 98. Biscuits remain 40 received and zero damaged. Save the correction using your tool. Do not confirm or approve.", correction_audio)
                checkpoint("waiting_for_corrected_counts")
                await consume_until(lambda m: m.get("type") == "turn_complete" and counts_are(2) and stage_audio > 0)
                if args.barge_in and report["interruptions"] == 0:
                    raise RuntimeError("Correction succeeded but no provider interruption event was observed; barge-in is not verified")
                await capture_gate("corrected_counts")
            checkpoint("waiting_for_native_readback")
            stage_audio = 0
            await ws.send(json.dumps({"type": "readback", "expected_revision": receipt["revision"]}))
            await consume_until(lambda m: m.get("type") == "readback_audio_end" and stage_audio > 0)
            # The server-side harness checks native bytes + exact output transcript.
            # Browser/device testing separately verifies actual speaker playback.
            checkpoint("acknowledging_readback")
            await ws.send(json.dumps({"type": "readback_played", "expected_revision": receipt["revision"], "token": receipt["readback"]["token"]}))
            await consume_until(lambda m: m.get("type") == "readback_complete")
            report["native_readback_verified"] = True
            await capture_gate("readback_reviewed")
            await ws.send(json.dumps({"type": "end"}))
        checkpoint("confirming_and_approving", provider_verified=True)
        # This is an automated synthetic review, not evidence of human microphone use.
        receipt = await api(root)
        assert receipt["status"] not in {"committed", "approved", "awaiting_approval"}, "Voice must not authorize posting"
        tea = next(line for line in receipt["lines"] if line["line_id"] == "tea")
        assert (tea["saleable"], tea["damaged"], tea["missing"]) == (96, 2, 2)
        assert receipt.get("readback", {}).get("completed"), "Native readback did not complete"
        if args.browser_approval:
            checkpoint("awaiting_browser_posting")
            deadline = time.monotonic() + 300
            while receipt["status"] != "committed":
                if time.monotonic() > deadline:
                    raise TimeoutError("Actual browser approval/posting did not finish")
                await asyncio.sleep(0.5)
                receipt = await api(root)
            assert receipt["confirmed_revision"] == receipt["revision"] == receipt["approved_revision"]
            report["review_mode"] = "actual_browser_demo_role_sessions"
            await capture_gate("posted")
        else:
            review = {"expected_revision": receipt["revision"], "token": receipt["readback"]["token"]}
            receipt = await api(root + "/confirm", review)
            receipt = await api(root + "/approve", {"expected_revision": receipt["revision"]}, role="supervisor")
            posting = {"expected_revision": receipt["revision"], "idempotency_key": "live-smoke-post"}
            checkpoint("posting_and_retrying")
            receipt = await api(root + "/commit", posting)
            repeated = await api(root + "/commit", posting)
            assert repeated["result"] == receipt["result"], "Duplicate post changed result"
        report["receipt_number"] = receipt["result"]["receipt_number"]
        report["case_id"] = receipt["result"]["case_id"]
        report["workflow_verified"] = True
        checkpoint("reversing_synthetic_stock")
        reversed_receipt = await api(root + "/reverse", {"expected_revision": receipt["revision"], "reason": "Automated synthetic Live smoke test completed; reverse its stock movements", "idempotency_key": "live-smoke-reverse"}, role="supervisor")
        report["reversed"] = reversed_receipt["status"] == "reversed"
        review_limit = "Browser review uses separate demo operator and supervisor sessions" if args.browser_approval else "Automated API review simulates human actions"
        report["limitations"] = ["Actual microphone capture and acoustic noise performance require a separate device test", review_limit, "Synthetic test receipt and audit records remain visible"]
        checkpoint("complete", verified=True, final_receipt={"id": reversed_receipt["id"], "revision": reversed_receipt["revision"], "status": reversed_receipt["status"]})
        export_recorded_audio(args.audio_record_dir)
        print(json.dumps(report, indent=2))
        return 0


if __name__ == "__main__":
    try:
        args = arguments()
        if args.report:
            REPORT_PATH = args.report.resolve()
        raise SystemExit(asyncio.run(main(args)))
    except (Exception, AssertionError) as error:
        checkpoint(verified=False, error_type=type(error).__name__, message=safe_error(error))
        export_recorded_audio(getattr(args, "audio_record_dir", None))
        print(json.dumps(REPORT, indent=2))
        print(f"Live smoke failed during {REPORT.get('stage', 'startup')}; partial report saved to {REPORT_PATH}", file=sys.stderr)
        raise SystemExit(1)
