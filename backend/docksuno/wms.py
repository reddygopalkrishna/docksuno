"""Optional local Odoo bridge. External synchronization is never part of stock commit."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse
import xmlrpc.client

from google.cloud import firestore
from .service import now


class TimeoutTransport(xmlrpc.client.Transport):
    def make_connection(self, host):
        conn = super().make_connection(host)
        conn.timeout = 15
        return conn


class OdooWMS:
    def __init__(self, credentials: Path, url="http://127.0.0.1:18069"):
        parsed = urlparse(url)
        private_host = parsed.hostname in {"odoo", "docksuno-wms-odoo-1"} and parsed.port == 8069
        if parsed.scheme != "http" or not (parsed.hostname in {"127.0.0.1", "localhost"} or private_host) or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in {"", "/"}:
            raise ValueError("Synthetic WMS connector requires loopback or its dedicated private Docker service")
        values = json.loads(credentials.read_text())
        self.url = url.rstrip("/")
        self.database = "docksuno_wms"
        self.login, self.password = values["login"], values["password"]

    def call(self, model, method, args, kwargs=None):
        common = xmlrpc.client.ServerProxy(self.url + "/xmlrpc/2/common", transport=TimeoutTransport(), allow_none=True)
        uid = common.authenticate(self.database, self.login, self.password, {})
        if not uid:
            raise RuntimeError("WMS authentication failed")
        api = xmlrpc.client.ServerProxy(self.url + "/xmlrpc/2/object", transport=TimeoutTransport(), allow_none=True)
        return api.execute_kw(self.database, uid, self.password, model, method, args, kwargs or {})

    def apply(self, payload, reverse=False):
        return self.call("docksuno.receipt.bridge", "reverse_receipt" if reverse else "import_receipt", [payload])


def receipt_payload(receipt):
    if receipt["status"] not in {"committed", "reversed"} or not receipt.get("result"):
        raise ValueError("Only already-posted receipts may synchronize to WMS")
    if not receipt["delivery_id"].startswith("WMS-SYNTH-"):
        raise ValueError("Only explicitly synthetic WMS deliveries may synchronize")
    if receipt["approved_revision"] != receipt["revision"] or receipt["confirmed_revision"] != receipt["revision"]:
        raise ValueError("Receipt lacks exact-revision human approval")
    return {"source_key": f'docksuno:{receipt["id"]}:{receipt["revision"]}',
            "receipt_id": receipt["id"], "revision": receipt["revision"], "delivery_id": receipt["delivery_id"],
            "lines": [{k: line[k] for k in ("sku", "received", "damaged", "saleable", "missing")} for line in receipt["lines"]]}


def sync_receipt(service, connector, receipt_id, *, expected_revision=None, expected_status=None):
    """Replay-safe catch-up; discover receipts independently of any enqueue gap.

    Odoo owns idempotency and its own atomic stock write. Firestore sync metadata
    is diagnostic only; losing an acknowledgement triggers a safe same-key retry.
    """
    if service.config.mode != "local" or not service.config.collection_prefix.startswith(("wms_", "review_")):
        raise ValueError("WMS worker requires an isolated local wms_ or review_ collection prefix")
    receipt = service.get_receipt(receipt_id)
    if (expected_revision is not None and receipt["revision"] != expected_revision) or (expected_status is not None and receipt["status"] != expected_status):
        raise ValueError("Receipt state changed before WMS sync; reload and retry")
    payload = receipt_payload(receipt)
    operation = "reverse" if receipt["status"] == "reversed" else "post"
    sync_id = hashlib.sha256((payload["source_key"] + ":" + operation).encode()).hexdigest()
    ref = service.col("wms_sync").document(sync_id)
    ref.set({"receipt_id": receipt_id, "revision": receipt["revision"], "source_key": payload["source_key"],
             "operation": operation, "state": "pending", "attempts": firestore.Increment(1), "updated_at": now()}, merge=True)
    try:
        # A reversal may be discovered before the original post reached Odoo.
        # Import with its original key, then reverse with the same checked payload.
        result = connector.apply(payload)
        if operation == "reverse":
            result = connector.apply(payload, reverse=True)
        ref.set({"state": "synced", "error_type": None, "message": None, "result": result, "updated_at": now()}, merge=True)
    except Exception as exc:
        # XML-RPC faults may contain server paths/inputs: retain type, never raw fault.
        ref.set({"state": "retry_required", "error_type": type(exc).__name__,
                 "message": "WMS synchronization failed. Internal receipt remains posted/reversed; retry the same source key or inspect WMS reconciliation.",
                 "updated_at": now()}, merge=True)
    return ref.get().to_dict()
