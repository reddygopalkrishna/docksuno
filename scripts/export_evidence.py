"""Export allowlisted synthetic voice evidence; never copy private report blobs."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/evidence"
REPORTS = {
    "browser-demo": ".local/demo-video/capture-v2-report.json",
    "english-locale": ".local/locale-matrix/english.json",
    "hindi-original": ".local/locale-matrix/hindi.json",
    "kannada-locale": ".local/locale-matrix/kannada.json",
    "telugu-original": ".local/locale-matrix/telugu.json",
    "hindi-command-fix-retest": ".local/locale-matrix/hindi-command-fix-retest.json",
    "telugu-short-correction-recovery": ".local/locale-matrix/telugu-short-correction-recovery.json",
    "telugu-short-alias-fix-recovery": ".local/locale-matrix/telugu-short-alias-fix-recovery.json",
    "telugu-short-native-instruction-recovery": ".local/locale-matrix/telugu-short-native-instruction-recovery.json",
    "telugu-short-recovery-workflow": ".local/locale-matrix/telugu-short-native-instruction-recovery-workflow.json",
    "barge-in-retest": ".local/voice-reliability/barge-in-retest.json",
    "barge-in-final": ".local/voice-reliability/barge-in-final.json",
    "saved-draft-recovery": ".local/voice-reliability/resume-short-name.json",
}
FIELDS = (
    "locale", "verified_at", "updated_at", "provider", "model", "database",
    "verified", "stage", "provider_verified", "workflow_verified",
    "native_microphone_verified", "input_mode", "native_readback_verified",
    "receipt_id", "delivery_id", "receipt_number", "case_id", "review_mode",
    "reversed", "first_turn_counts_correct", "clarification_used",
    "clarification_attempts", "interruptions", "readback_busy_retries",
    "metrics", "audio_bytes", "audio_tail_ms", "event_counts",
    "latest_receipt", "final_receipt", "limitations", "error_type", "message",
)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 1, "input_type": "generated synthetic speech",
                "physical_microphone_or_noise_accuracy_verified": False,
                "reports": [], "missing_sources": []}
    for name, relative in REPORTS.items():
        path = ROOT / relative
        if not path.exists():
            manifest["missing_sources"].append(name)
            continue
        raw = path.read_bytes()
        source = json.loads(raw)
        result = {key: source[key] for key in FIELDS if key in source}
        result["source_report_sha256"] = sha256(raw).hexdigest()
        result["fixtures"] = {key: {"filename": Path(value["path"]).name,
                                    "sha256": value["sha256"]}
                              for key, value in source.get("fixtures", {}).items()}
        result["completed_transcripts"] = [
            {key: line[key] for key in ("stage", "speaker", "text") if key in line}
            for line in source.get("transcripts", []) if line.get("finished")
        ]
        target = OUTPUT / (name + ".json")
        target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        manifest["reports"].append({"file": target.name, "verified": source.get("verified", False),
                                    "stage": source.get("stage"),
                                    "source_report_sha256": result["source_report_sha256"]})
    # Preserve the originally fixed denominators independently of any recovery runs.
    for name, relative in {
        "original-five-case-summary": ".local/voice-reliability/summary.json",
        "original-four-locale-summary": ".local/locale-matrix/summary.json",
    }.items():
        path = ROOT / relative
        if path.exists():
            rows = json.loads(path.read_text())
            safe = [{key: row[key] for key in (*FIELDS, "case", "exit_code") if key in row} for row in rows]
            (OUTPUT / (name + ".json")).write_text(json.dumps(safe, indent=2, ensure_ascii=False) + "\n")
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {len(manifest['reports'])} allowlisted synthetic reports; "
          f"{len(manifest['missing_sources'])} source reports absent")


if __name__ == "__main__":
    main()
