"""Optional authenticated WMS controls; no public Odoo endpoint or credential."""
import hashlib
import os
from pathlib import Path
import threading

from fastapi import APIRouter, Depends, HTTPException
from .dependencies import get_actor, get_service
from .models import Revision
from .service import require_role
from .wms import OdooWMS, receipt_payload, sync_receipt

router = APIRouter(prefix="/api")
_active_sync = threading.BoundedSemaphore(1)


def get_wms_connector():
    if os.getenv("DOCKSUNO_WMS_ENABLED", "0") != "1":
        return None
    path = Path(os.getenv("DOCKSUNO_WMS_CREDENTIALS_FILE", str(Path(__file__).resolve().parents[2] / ".local/wms/sync_credentials.json")))
    try:
        return OdooWMS(path, os.getenv("DOCKSUNO_WMS_URL", "http://127.0.0.1:18069"))
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "Optional WMS configuration is unavailable; contact the demo operator")


def _status(service, receipt, connector):
    base = {"enabled": connector is not None, "source_revision": receipt["revision"],
            "operation": "reverse" if receipt["status"] == "reversed" else "post", "attempts": 0}
    if connector is None:
        return {**base, "state": "disabled", "message": "Optional Odoo WMS sync is not configured"}
    try:
        if service.config.mode != "local" or not service.config.collection_prefix.startswith(("wms_", "review_")):
            raise ValueError("WMS sync requires an isolated synthetic sandbox")
        payload = receipt_payload(receipt)
    except ValueError as exc:
        return {**base, "state": "ineligible", "message": str(exc)}
    key = hashlib.sha256((payload["source_key"] + ":" + base["operation"]).encode()).hexdigest()
    doc = service.col("wms_sync").document(key).get()
    if not doc.exists:
        return {**base, "state": "not_synced", "message": "Internal receipt is recorded; external WMS sync is separate and has not run"}
    record = doc.to_dict()
    result = record.get("result", {})
    return {**base, "state": record["state"], "attempts": record["attempts"],
            "updated_at": record.get("updated_at"), "message": record.get("message"),
            "result": {k: result[k] for k in ("state", "picking_names", "reversal_names") if k in result}}


@router.get("/receipts/{receipt_id}/wms")
def wms_status(receipt_id: str, actor=Depends(get_actor), service=Depends(get_service), connector=Depends(get_wms_connector)):
    require_role(actor, "operator", "supervisor")
    return _status(service, service.get_receipt(receipt_id), connector)


@router.post("/receipts/{receipt_id}/wms-sync")
def wms_sync(receipt_id: str, body: Revision, actor=Depends(get_actor), service=Depends(get_service), connector=Depends(get_wms_connector)):
    receipt = service.get_receipt(receipt_id)
    require_role(actor, "supervisor" if receipt["status"] == "reversed" else "operator", "supervisor")
    if receipt["revision"] != body.expected_revision:
        raise HTTPException(409, "Receipt changed. Reload before WMS synchronization.")
    status = _status(service, receipt, connector)
    if status["state"] == "disabled":
        raise HTTPException(409, status["message"])
    if status["state"] == "ineligible":
        raise HTTPException(422 if not receipt["delivery_id"].startswith("WMS-SYNTH-") else 409, status["message"])
    if not _active_sync.acquire(blocking=False):
        raise HTTPException(409, "A WMS sync is already running. Check status before retrying.")
    try:
        # Refetch immediately before side effects. Core revisions are immutable
        # after posting; reversals remain a separate explicitly authorized action.
        latest = service.get_receipt(receipt_id)
        if latest["revision"] != body.expected_revision or latest["status"] != receipt["status"]:
            raise HTTPException(409, "Receipt state changed. Reload before WMS synchronization.")
        try:
            sync_receipt(service, connector, receipt_id, expected_revision=body.expected_revision, expected_status=receipt["status"])
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        return _status(service, service.get_receipt(receipt_id), connector)
    finally:
        _active_sync.release()
