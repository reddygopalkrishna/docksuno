#!/usr/bin/env python3
"""Explicit native correction of one failed synthetic draft, then normal smoke review.

No implicit retries or re-interpretation of the original failed utterance. The
new spoken fixture and both provider sessions are recorded separately.
"""
import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlparse, urlunparse
import wave

import httpx
from websockets.asyncio.client import connect

from verify_live import load_audio, safe_error


async def recover(args, report, save):
    base = os.getenv("DOCKSUNO_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    url = urlparse(base)
    if url.hostname not in {"127.0.0.1", "localhost", "::1"} or url.scheme != "http" or url.username or url.password or url.query or url.fragment:
        raise ValueError("This recovery test is limited to a local emulator API")
    if not re.fullmatch(r"[a-f0-9]{32}", args.receipt):
        raise ValueError("Invalid synthetic receipt ID")
    audio = load_audio(args.correction_audio)
    report.update(receipt_id=args.receipt, locale=args.locale, fixture={"path": str(args.correction_audio), "sha256": hashlib.sha256(args.correction_audio.read_bytes()).hexdigest()}, scope="New explicit synthetic correction after a retained failed attempt; no human microphone/noise claim", transcripts=[], event_counts={}, audio_bytes=0)
    save("preflight")
    async with httpx.AsyncClient(base_url=base, timeout=20) as http:
        health = (await http.get("/api/health")).json()
        if health.get("database") != "firestore-emulator":
            raise ValueError("Recovery is limited to the Firestore emulator")
        token = os.getenv("DOCKSUNO_OPERATOR_TOKEN", "operator-demo" if health.get("demo_auth") else "")
        if not token:
            raise ValueError("Operator test credential is missing")
        response = await http.get("/api/receipts/" + args.receipt, headers={"Authorization": "Bearer " + token})
        response.raise_for_status()
        receipt = response.json()
        def counts():
            return {line["line_id"]: (line["received"], line["damaged"]) for line in receipt["lines"]}
        if not receipt["delivery_id"].startswith("LIVE-SMOKE-") or receipt["status"] not in {"draft", "readback_ready"} or receipt.get("confirmed_revision") is not None or receipt.get("approved_revision") is not None:
            raise ValueError("Only an unconfirmed, unapproved LIVE-SMOKE draft may be recovered")
        if counts() != {"tea": (98, 5), "biscuits": (40, 0)}:
            raise ValueError("Saved draft must contain exact original98/5 and40/0 counts")
        report["before"] = receipt
        ws_url = url._replace(scheme="ws", path="/api/voice/live/" + args.receipt)
        pcm_by_stage = {}
        args.audio_record_dir.mkdir(parents=True, exist_ok=True)
        async with connect(urlunparse(ws_url), origin=base, max_size=2**20, open_timeout=15) as ws:
            await ws.send(json.dumps({"type": "auth", "token": token, "locale": args.locale}))
            async def consume(predicate):
                nonlocal receipt
                deadline = time.monotonic() + 65
                while time.monotonic() < deadline:
                    message = json.loads(await asyncio.wait_for(ws.recv(), max(.01, deadline - time.monotonic())))
                    kind = message.get("type")
                    report["event_counts"][kind] = report["event_counts"].get(kind, 0) + 1
                    if kind == "audio":
                        pcm = base64.b64decode(message["data"], validate=True)
                        report["audio_bytes"] += len(pcm)
                        pcm_by_stage.setdefault(report["stage"], bytearray()).extend(pcm)
                        # Persist partial native audio even if this turn later fails.
                        with wave.open(str(args.audio_record_dir / (report["stage"] + ".wav")), "wb") as f:
                            f.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                            f.writeframes(pcm_by_stage[report["stage"]])
                    elif kind == "transcript":
                        report["transcripts"].append({k: message.get(k) for k in ("speaker", "text", "finished")})
                    elif kind == "receipt":
                        receipt = message["receipt"]
                        report["after"] = receipt
                    elif kind == "error":
                        raise RuntimeError(message.get("message", "Native correction failed"))
                    save()
                    if predicate(message):
                        return
                raise TimeoutError("No verified correction arrived within the bounded turn")
            save("greeting")
            await consume(lambda m: m.get("type") == "turn_complete" and report["audio_bytes"] > 0)
            save("explicit_spoken_correction")
            payload = audio + bytes(96000)  #3s continuous idle-mic PCM for VAD.
            for offset in range(0, len(payload), 1280):
                await ws.send(json.dumps({"type": "audio", "data": base64.b64encode(payload[offset:offset+1280]).decode()}))
                await asyncio.sleep(.04)
            await consume(lambda m: m.get("type") == "turn_complete" and counts() == {"tea": (98, 2), "biscuits": (40, 0)})
            if receipt.get("confirmed_revision") is not None or receipt.get("approved_revision") is not None:
                raise AssertionError("Native correction must not confer human approval")
            await ws.send(json.dumps({"type": "end"}))
        args.audio_record_dir.mkdir(parents=True, exist_ok=True)
        for stage, pcm in pcm_by_stage.items():
            with wave.open(str(args.audio_record_dir / (stage + ".wav")), "wb") as f:
                f.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                f.writeframes(pcm)
        save("correction_verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--locale", choices=["te-IN", "hi-IN", "kn-IN"], required=True)
    parser.add_argument("--correction-audio", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--audio-record-dir", required=True, type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise SystemExit("Preserving existing recovery report; use a new report path")
    report = {"verified": False}
    def save(stage=None):
        if stage:
            report["stage"] = stage
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2))
    try:
        asyncio.run(recover(args, report, save))
        workflow = args.report.with_name(args.report.stem + "-workflow.json")
        command = [sys.executable, str(Path(__file__).with_name("verify_live.py")), "--run", "--locale", args.locale, "--resume-receipt", args.receipt, "--report", str(workflow), "--audio-record-dir", str(args.audio_record_dir / "workflow")]
        save("native_readback_and_workflow")
        with workflow.with_suffix(".log").open("w") as log:
            completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=240)
        result = json.loads(workflow.read_text())
        report.update(workflow_report=str(workflow), verified=completed.returncode == 0 and result.get("verified") is True, workflow=result)
        save("complete" if report["verified"] else "workflow_failed")
        print(json.dumps({k: report.get(k) for k in ("verified", "stage", "receipt_id", "workflow_report")}))
        raise SystemExit(0 if report["verified"] else 1)
    except Exception as error:
        report.update(verified=False, error_type=type(error).__name__, message=safe_error(error))
        save()
        print(json.dumps({k: report.get(k) for k in ("verified", "stage", "receipt_id", "error_type", "message")}))
        raise SystemExit(1)
