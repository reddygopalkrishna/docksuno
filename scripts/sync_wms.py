#!/usr/bin/env python3
"""Sync committed synthetic DockSuno receipts to the private Odoo warehouse."""
import argparse
import json
import os
from pathlib import Path

from docksuno.config import settings
from docksuno.service import WorkflowService
from docksuno.wms import OdooWMS, sync_receipt

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt")
    parser.add_argument("--status", action="store_true", help="Read persistent sync attempts, errors and WMS picking IDs")
    args = parser.parse_args()
    os.environ["DOCKSUNO_MODE"] = "local"
    os.environ["DOCKSUNO_COLLECTION_PREFIX"] = "wms_demo_"
    service = WorkflowService(settings())
    if args.status:
        results = [doc.to_dict() for doc in service.col("wms_sync").stream()]
    else:
        connector = OdooWMS(ROOT / ".local/wms/sync_credentials.json")
        ids = [args.receipt] if args.receipt else [r["id"] for r in service.list_receipts() if r["status"] in {"committed", "reversed"} and r["delivery_id"].startswith("WMS-SYNTH-")]
        results = [sync_receipt(service, connector, rid) for rid in ids]
    print(json.dumps(results, indent=2))
