#!/usr/bin/env python3
"""Summarize retained synthetic reports without provider calls or private content."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import statistics


def summarize(directory: Path) -> dict:
    protocol_path = directory / "protocol.json"
    protocol = json.loads(protocol_path.read_text())
    rows = []
    for case in protocol["cases"]:
        path = directory / (case["id"] + ".json")
        report = json.loads(path.read_text())
        inputs = [x for x in report["recorded_audio"] if Path(x["path"]).name.startswith("input-")]
        seconds = sum(x["pcm_bytes"] / (2 * x["sample_rate"]) for x in inputs)
        tail = len(inputs) * report["audio_tail_ms"] / 1000
        output_seconds = report["audio_bytes"] / (2 * 24000)
        latency = next(x["value"] for x in report["metrics"] if x["name"] == "connection_to_first_audio_ms")
        elapsed = (datetime.fromisoformat(report["updated_at"]) - datetime.fromisoformat(report["verified_at"])).total_seconds()
        rows.append({
            "case": case["id"], "group": case["group"], "model": report["model"],
            "completed_and_reversed": bool(report.get("verified") and report.get("reversed")),
            "source_report_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "greeting_latency_ms": latency, "harness_elapsed_seconds": round(elapsed, 3),
            "input_utterances": len(inputs), "prepared_input_pcm_seconds": round(seconds, 4),
            "planned_input_silence_seconds": tail, "received_output_pcm_seconds": round(output_seconds, 4),
            "received_output_pcm_bytes": report["audio_bytes"],
            "clarification_attempts": report.get("clarification_attempts", 0),
            "readback_busy_retries": report.get("readback_busy_retries", 0),
            "provider_reconnect_attempts": report.get("harness_provider_reconnect_attempts", 0),
            "audio_only_list_price_estimate_usd": round((seconds + tail) / 60 * .005 + output_seconds / 60 * .018, 8),
        })
    completed = sum(x["completed_and_reversed"] for x in rows)
    return {
        "schema_version": 1, "source_protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
        "source_hashes": protocol["source_hashes"], "model_price_date": "2026-12-06",
        "price_source": "https://aistudio.google.com/docs/pricing#gemini-4-live",
        "limitations": [
            "Synthetic quiet PCM; no human warehouse handling or noise measurement.",
            "Prepared input recordings plus planned silence are not provider billable audio tokens or transport acknowledgements.",
            "Received output PCM duration includes generated audio even if playback was interrupted.",
            "No provider usage metadata, text/context token totals, bill, hosting or seat charge was retained.",
            "All attempted cases and failed-session audio are included. Earlier runs and later retests remain separate cohorts.",
        ],
        "attempted_cases": len(rows), "completed_and_reversed": completed,
        "median_greeting_latency_ms": statistics.median(x["greeting_latency_ms"] for x in rows),
        "median_harness_elapsed_seconds": round(statistics.median(x["harness_elapsed_seconds"] for x in rows), 3),
        "total_received_output_pcm_seconds": round(sum(x["received_output_pcm_seconds"] for x in rows), 4),
        "total_prepared_input_including_planned_silence_seconds": round(sum(x["prepared_input_pcm_seconds"] + x["planned_input_silence_seconds"] for x in rows), 4),
        "audio_only_list_price_estimate_usd": round(sum(x["audio_only_list_price_estimate_usd"] for x in rows), 6),
        "audio_only_estimate_per_completed_flow_usd": round(sum(x["audio_only_list_price_estimate_usd"] for x in rows) / completed, 6) if completed else None,
        "cases": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in {"cases", "source_hashes", "limitations"}}, indent=2))
