"""Deterministic workflow. Every consequential mutation is one Firestore transaction."""
from __future__ import annotations

import copy
import hashlib
import json
import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore
from .config import Settings

logger = logging.getLogger("docksuno.workflow")

ORDERS = [
    {"id": "4821", "supplier": "Deccan Distribution", "lines": [
        {"id": "tea", "sku": "TEA-100", "name": "Assam Tea", "expected": 100, "unit": "cartons"},
        {"id": "biscuits", "sku": "BIS-040", "name": "Butter Biscuits", "expected": 40, "unit": "cartons"},
    ]},
    {"id": "4822", "supplier": "Deccan Distribution", "lines": [
        {"id": "rice", "sku": "RICE-020", "name": "Sona Rice", "expected": 20, "unit": "cartons"},
    ]},
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require_role(actor: dict, *roles: str):
    if not isinstance(actor, dict) or actor.get("role") not in roles:
        raise HTTPException(403, "This action is not permitted for your role")


def digest(*values: str) -> str:
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


class WorkflowService:
    def __init__(self, config: Settings, db=None):
        self.config = config
        self.db = db or firestore.Client(project=config.project,
            credentials=AnonymousCredentials() if config.emulator_host else None)
        self.before_commit = None  # Test fault-injection hook; never configured via public API.

    def col(self, name):
        return self.db.collection(self.config.collection_prefix + name)

    def _run(self, operation):
        @firestore.transactional
        def execute(transaction):
            return operation(transaction)
        result = execute(self.db.transaction(max_attempts=8))
        if isinstance(result, dict) and result.get("audit"):
            event = result["audit"][-1]
            logger.info(json.dumps({"severity": "INFO", "event": "workflow_result", "receipt_id": result["id"], "revision": result["revision"], "status": result["status"], "action": event["action"], "actor": event["actor"]}))
        return result

    def seed(self):
        for order in ORDERS:
            def operation(tx, order=order):
                ref = self.col("orders").document(order["id"])
                snap = ref.get(transaction=tx)
                refs = [(self.col("inventory").document(line["sku"]), line) for line in order["lines"]]
                snapshots = [(ref, ref.get(transaction=tx), line) for ref, line in refs]
                if not snap.exists:
                    tx.create(ref, order)
                for stock_ref, stock, line in snapshots:
                    if not stock.exists:
                        tx.create(stock_ref, {"sku": line["sku"], "name": line["name"], "saleable": 0, "quarantined": 0})
            self._run(operation)

    def list_orders(self):
        return sorted([s.to_dict() for s in self.col("orders").stream()], key=lambda r: r["id"])

    def get_order(self, po_id):
        self._safe_id(po_id)
        snap = self.col("orders").document(po_id).get()
        if not snap.exists:
            raise HTTPException(404, "Purchase order not found")
        return snap.to_dict()

    def list_receipts(self):
        return sorted([s.to_dict() for s in self.col("receipts").stream()], key=lambda r: r["created_at"], reverse=True)

    def get_receipt(self, receipt_id):
        self._safe_id(receipt_id)
        snap = self.col("receipts").document(receipt_id).get()
        if not snap.exists:
            raise HTTPException(404, "Receipt not found")
        return snap.to_dict()

    def inventory(self):
        return sorted([s.to_dict() for s in self.col("inventory").stream()], key=lambda r: r["sku"])

    def cases(self):
        return sorted([s.to_dict() for s in self.col("cases").stream()], key=lambda r: r["created_at"], reverse=True)

    @staticmethod
    def _safe_id(value):
        if not isinstance(value, str) or not value or "/" in value or len(value) > 200:
            raise HTTPException(422, "Invalid record identifier")

    def _load(self, tx, receipt_id, expected_revision=None):
        self._safe_id(receipt_id)
        ref = self.col("receipts").document(receipt_id)
        snap = ref.get(transaction=tx)
        if not snap.exists:
            raise HTTPException(404, "Receipt not found")
        receipt = snap.to_dict()
        if expected_revision is not None and (type(expected_revision) is not int or receipt["revision"] != expected_revision):
            raise HTTPException(409, "Receipt changed. Reload the current revision before continuing.")
        return ref, receipt

    @staticmethod
    def _editable(receipt):
        if receipt["status"] in {"committed", "reversed"}:
            raise HTTPException(409, "Posted history cannot be edited. A supervisor must reverse it and start a replacement receipt.")

    @staticmethod
    def _complete(receipt):
        if any(l["received"] is None or l["damaged"] is None for l in receipt["lines"]):
            raise HTTPException(422, "Count every PO line before preparing the readback")

    @staticmethod
    def _reset(receipt):
        receipt.update(status="draft", readback=None, confirmed_revision=None, approved_revision=None, approved_by=None, confirmed_by=None)

    def _save(self, tx, ref, receipt, actor, action, detail, *, snapshot=False):
        stamp = now()
        event = {"id": uuid4().hex, "action": action, "detail": detail, "actor": actor["id"], "role": actor["role"], "revision": receipt["revision"], "at": stamp}
        receipt["updated_at"] = stamp
        receipt["audit"] = [*receipt.get("audit", []), event]
        tx.set(ref, receipt)
        tx.create(self.col("audit").document(event["id"]), {**event, "receipt_id": receipt["id"]})
        if snapshot:
            tx.create(self.col("revisions").document(f'{receipt["id"]}-{receipt["revision"]}'), {
                "receipt_id": receipt["id"], "revision": receipt["revision"], "lines": copy.deepcopy(receipt["lines"]), "at": stamp, "actor": actor["id"]})
        return receipt

    def create_receipt(self, po_id, delivery_id, actor):
        require_role(actor, "operator")
        self._safe_id(po_id)
        if not isinstance(delivery_id, str) or not delivery_id.strip() or len(delivery_id) > 100:
            raise HTTPException(422, "Provide a delivery reference of 1–100 characters")
        delivery_id = delivery_id.strip()
        identity = digest("WH-HYD-01", po_id, delivery_id.casefold())
        rid = uuid4().hex
        def operation(tx):
            order_snap = self.col("orders").document(po_id).get(transaction=tx)
            if not order_snap.exists:
                raise HTTPException(404, "Purchase order not found")
            guard_ref = self.col("deliveries").document(identity)
            guard = guard_ref.get(transaction=tx)
            if guard.exists:
                previous = self.col("receipts").document(guard.to_dict()["receipt_id"]).get(transaction=tx)
                if previous.exists and previous.to_dict()["status"] != "reversed":
                    return previous.to_dict()
            order = order_snap.to_dict()
            receipt = {"id": rid, "po_id": po_id, "supplier": order["supplier"], "delivery_id": delivery_id,
                "delivery_identity": identity, "warehouse_id": "WH-HYD-01", "revision": 1, "status": "draft",
                "lines": [{"line_id": l["id"], **{k:v for k,v in l.items() if k != "id"}, "received": None, "damaged": None, "saleable": None, "missing": None} for l in order["lines"]],
                "readback": None, "confirmed_revision": None, "approved_revision": None, "approved_by": None, "confirmed_by": None,
                "result": None, "created_at": now(), "audit": []}
            tx.set(guard_ref, {"receipt_id": rid, "po_id": po_id, "delivery_id": delivery_id, "posted_receipt_id": None})
            return self._save(tx, self.col("receipts").document(rid), receipt, actor, "created", "Delivery draft opened", snapshot=True)
        return self._run(operation)

    def update_lines(self, receipt_id, expected_revision, lines, actor):
        require_role(actor, "operator")
        if not isinstance(lines, list) or not 1 <= len(lines) <= 50:
            raise HTTPException(422, "Provide at least one line")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            self._editable(r)
            by_id = {l["line_id"]: l for l in r["lines"]}
            seen = set()
            for patch in lines:
                if hasattr(patch, "model_dump"):
                    patch = patch.model_dump()
                if not isinstance(patch, dict) or set(patch) != {"line_id", "received", "damaged"}:
                    raise HTTPException(422, "Line updates require line_id, received and damaged")
                lid = patch["line_id"]
                if not isinstance(lid, str) or lid not in by_id or lid in seen:
                    raise HTTPException(422, "Unknown or duplicate PO line")
                seen.add(lid)
                line = by_id[lid]
                received, damaged = patch["received"], patch["damaged"]
                if type(received) is not int or type(damaged) is not int or not 0 <= damaged <= received <= line["expected"]:
                    raise HTTPException(422, f'{line["name"]}: require whole counts with 0 ≤ damaged ≤ received ≤ {line["expected"]}')
                line.update(received=received, damaged=damaged, saleable=received-damaged, missing=line["expected"]-received)
            r["revision"] += 1
            self._reset(r)
            return self._save(tx, ref, r, actor, "corrected", "Counts updated; prior confirmation and approval invalidated", snapshot=True)
        return self._run(operation)

    def prepare_readback(self, receipt_id, expected_revision, actor):
        require_role(actor, "operator")
        token = uuid4().hex
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            self._editable(r)
            self._complete(r)
            self._reset(r)
            parts = [f'PO {r["po_id"]}, delivery {r["delivery_id"]}, revision {r["revision"]}.']
            for l in r["lines"]:
                parts.append(f'{l["name"]}: {l["received"]} received, {l["damaged"]} damaged; {l["saleable"]} saleable, {l["damaged"]} quarantined and {l["missing"]} missing.')
            parts.append("Check these counts, then tap Confirm. Inventory has not been changed.")
            r.update(status="readback_ready", readback={"token": token, "text": " ".join(parts), "completed": False, "revision": r["revision"]})
            return self._save(tx, ref, r, actor, "readback_prepared", "Readback prepared for current revision")
        return self._run(operation)

    def complete_readback(self, receipt_id, expected_revision, token, actor):
        require_role(actor, "operator")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] != "readback_ready" or not r["readback"] or r["readback"]["token"] != token:
                raise HTTPException(409, "Readback was interrupted or replaced; prepare a new readback")
            if r["readback"]["completed"]:
                return r
            r["readback"]["completed"] = True
            return self._save(tx, ref, r, actor, "readback_completed", "Current readback completed")
        return self._run(operation)

    def interrupt(self, receipt_id, expected_revision, actor):
        require_role(actor, "operator")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            self._editable(r)
            r["revision"] += 1
            self._reset(r)
            return self._save(tx, ref, r, actor, "interrupted", "Readback stopped; confirmation and approval invalidated", snapshot=True)
        return self._run(operation)

    def confirm(self, receipt_id, expected_revision, token, actor):
        require_role(actor, "operator")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] != "readback_ready" or not r["readback"] or r["readback"]["token"] != token or not r["readback"]["completed"]:
                raise HTTPException(409, "Complete the current readback before tap confirmation")
            self._complete(r)
            discrepancy = any(l["missing"] or l["damaged"] for l in r["lines"])
            r.update(status="awaiting_approval" if discrepancy else "confirmed", confirmed_revision=r["revision"], confirmed_by=actor["id"])
            return self._save(tx, ref, r, actor, "confirmed", "Operator tap confirmed the exact receipt revision")
        return self._run(operation)

    def approve(self, receipt_id, expected_revision, actor):
        require_role(actor, "supervisor")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] != "awaiting_approval" or r["confirmed_revision"] != r["revision"]:
                raise HTTPException(409, "Only a confirmed discrepancy can be approved")
            r.update(status="approved", approved_revision=r["revision"], approved_by=actor["id"])
            return self._save(tx, ref, r, actor, "approved", "Supervisor approved the confirmed revision")
        return self._run(operation)

    def return_for_recount(self, receipt_id, expected_revision, reason, actor):
        require_role(actor, "supervisor")
        if not isinstance(reason, str) or not reason.strip():
            raise HTTPException(422, "A recount reason is required")
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] not in {"awaiting_approval", "approved"}:
                raise HTTPException(409, "Only a pending or approved discrepancy can be returned")
            r["revision"] += 1
            self._reset(r)
            return self._save(tx, ref, r, actor, "returned", reason.strip(), snapshot=True)
        return self._run(operation)

    def commit(self, receipt_id, expected_revision, idempotency_key, actor):
        require_role(actor, "operator", "supervisor")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise HTTPException(422, "An idempotency key is required")
        key_hash = digest(receipt_id, idempotency_key)
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] == "committed":
                if r.get("commit_key") == key_hash:
                    return r
                raise HTTPException(409, "This delivery is already posted. Use its original receipt instead of posting again.")
            if r["status"] not in {"confirmed", "approved"} or r["confirmed_revision"] != r["revision"]:
                raise HTTPException(409, "The current receipt revision must be confirmed before posting")
            self._complete(r)
            discrepancy = any(l["missing"] or l["damaged"] for l in r["lines"])
            if discrepancy and r["approved_revision"] != r["revision"]:
                raise HTTPException(409, "Supervisor approval of this revision is required")
            guard_ref = self.col("deliveries").document(r["delivery_identity"])
            guard = guard_ref.get(transaction=tx).to_dict()
            if not guard or guard["receipt_id"] != receipt_id or guard.get("posted_receipt_id"):
                raise HTTPException(409, "Delivery identity is already posted or has changed")
            stocks = []
            for line in r["lines"]:
                stock_ref = self.col("inventory").document(line["sku"])
                stock = stock_ref.get(transaction=tx).to_dict()
                if not stock:
                    raise HTTPException(409, "Inventory SKU is unavailable")
                stocks.append((line, stock_ref, stock))
            movement_ids = []
            for line, stock_ref, stock in stocks:
                stock["saleable"] += line["saleable"]
                stock["quarantined"] += line["damaged"]
                tx.set(stock_ref, stock)
                mid = f'{receipt_id}-{line["line_id"]}'
                movement_ids.append(mid)
                tx.create(self.col("movements").document(mid), {"id": mid, "receipt_id": receipt_id, "sku": line["sku"], "saleable": line["saleable"], "quarantined": line["damaged"], "kind": "receipt", "at": now()})
            case_id = f"CASE-{receipt_id[:10].upper()}" if discrepancy else None
            if case_id:
                tx.create(self.col("cases").document(case_id), {"id": case_id, "receipt_id": receipt_id, "po_id": r["po_id"], "supplier": r["supplier"], "status": "open", "lines": [l for l in r["lines"] if l["missing"] or l["damaged"]], "created_at": now()})
            guard["posted_receipt_id"] = receipt_id
            tx.set(guard_ref, guard)
            r.update(status="committed", commit_key=key_hash, result={"receipt_number": f'RCV-{receipt_id[:10].upper()}', "case_id": case_id, "movement_ids": movement_ids}, committed_at=now())
            result = self._save(tx, ref, r, actor, "committed", "Receipt, inventory movements and supplier case posted atomically")
            if self.before_commit:
                self.before_commit()
            return result
        result = self._run(operation)
        logger.info(json.dumps({"event": "receipt_committed", "receipt_id": receipt_id, "revision": result["revision"], "actor": actor["id"]}))
        return result

    def reverse(self, receipt_id, expected_revision, reason, idempotency_key, actor):
        require_role(actor, "supervisor")
        if not isinstance(reason, str) or not reason.strip() or not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise HTTPException(422, "A reversal reason and idempotency key are required")
        key_hash = digest(receipt_id, "reverse", idempotency_key)
        def operation(tx):
            ref, r = self._load(tx, receipt_id, expected_revision)
            if r["status"] == "reversed":
                if r.get("reversal_key") == key_hash:
                    return r
                raise HTTPException(409, "This receipt has already been reversed")
            if r["status"] != "committed":
                raise HTTPException(409, "Only a committed receipt can be reversed")
            stocks = []
            for line in r["lines"]:
                stock_ref = self.col("inventory").document(line["sku"])
                stock = stock_ref.get(transaction=tx).to_dict()
                if not stock or stock["saleable"] < line["saleable"] or stock["quarantined"] < line["damaged"]:
                    raise HTTPException(409, "Stock has moved; automatic reversal needs manual reconciliation")
                stocks.append((line, stock_ref, stock))
            for line, stock_ref, stock in stocks:
                stock["saleable"] -= line["saleable"]
                stock["quarantined"] -= line["damaged"]
                tx.set(stock_ref, stock)
                mid = f'{receipt_id}-{line["line_id"]}-reversal'
                tx.create(self.col("movements").document(mid), {"id": mid, "receipt_id": receipt_id, "sku": line["sku"], "saleable": -line["saleable"], "quarantined": -line["damaged"], "kind": "reversal", "at": now()})
            if r["result"]["case_id"]:
                tx.update(self.col("cases").document(r["result"]["case_id"]), {"status": "reversed", "reversal_reason": reason.strip()})
            r.update(status="reversed", reversal_key=key_hash, reversal_reason=reason.strip(), reversed_at=now())
            return self._save(tx, ref, r, actor, "reversed", reason.strip())
        return self._run(operation)
