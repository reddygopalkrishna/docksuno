#!/usr/bin/env python3
"""Exercise the real private Odoo stock API against a synthetic DockSuno receipt."""
from concurrent.futures import ThreadPoolExecutor
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time
from uuid import uuid4
import xmlrpc.client

from docksuno.config import settings
from docksuno.service import WorkflowService
from docksuno.wms import OdooWMS, receipt_payload, sync_receipt

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "infra/wms/compose.yaml")]


def main():
    os.environ["DOCKSUNO_MODE"] = "local"
    os.environ["DOCKSUNO_COLLECTION_PREFIX"] = "wms_demo_"
    service = WorkflowService(settings())
    service.seed()
    connector = OdooWMS(ROOT / ".local/wms/sync_credentials.json")
    products = connector.call("product.product", "search_read", [[["default_code", "in", ["TEA-100", "BIS-040"]]]], {"fields": ["default_code"]})
    product_map = {p["id"]: p["default_code"] for p in products}
    locations = connector.call("stock.location", "search_read", [[["usage", "=", "internal"]]], {"fields": ["name"]})
    location_map = {p["id"]: p["name"] for p in locations}

    def stock():
        quants = connector.call("stock.quant", "search_read", [[["product_id", "in", list(product_map)], ["location_id", "in", list(location_map)]]], {"fields": ["product_id", "location_id", "quantity"]})
        result = {sku + ":" + loc: 0.0 for sku in product_map.values() for loc in location_map.values()}
        for q in quants:
            result[product_map[q["product_id"][0]] + ":" + location_map[q["location_id"][0]]] += q["quantity"]
        return result

    before = stock()
    internal_before = service.inventory()
    operator = {"id": "wms-test-operator", "role": "operator"}
    supervisor = {"id": "wms-test-supervisor", "role": "supervisor"}
    receipt = service.create_receipt("4821", "WMS-SYNTH-" + uuid4().hex[:12], operator)
    rid = receipt["id"]
    receipt = service.update_lines(rid, 1, [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}], operator)
    receipt = service.update_lines(rid, 2, [{"line_id": "tea", "received": 98, "damaged": 2}], operator)
    receipt = service.prepare_readback(rid, 3, operator)
    token = receipt["readback"]["token"]
    service.complete_readback(rid, 3, token, operator)
    service.confirm(rid, 3, token, operator)
    service.approve(rid, 3, supervisor)
    receipt = service.commit(rid, 3, "wms-post-" + rid, operator)
    payload = receipt_payload(receipt)
    report = {"verified_at": datetime.now(timezone.utc).isoformat(), "kind": "real-self-hosted-odoo-community-synthetic-data",
              "receipt_id": rid, "source_key": payload["source_key"], "internal_receipt_number": receipt["result"]["receipt_number"],
              "review_mode": "simulated_explicit_operator_and_supervisor_service_actions", "provider_calls": 0,
              "wms_stock_before": before, "cross_system_atomic": False}

    subprocess.run([*COMPOSE, "stop", "odoo"], check=True, capture_output=True)
    try:
        failed = sync_receipt(service, connector, rid)
        assert failed["state"] == "retry_required"
        assert service.get_receipt(rid)["status"] == "committed"
        report["offline_failure_visible"] = {k: failed[k] for k in ("state", "attempts", "error_type")}
    finally:
        subprocess.run([*COMPOSE, "up", "-d", "odoo"], check=True, capture_output=True)
    for _ in range(30):
        try:
            connector.call("stock.warehouse", "search_count", [[]])
            break
        except Exception:
            time.sleep(1)
    posted = sync_receipt(service, connector, rid)
    assert posted["state"] == "synced", posted
    assert posted["attempts"] == 2
    report["recovered_sync"] = posted
    after = stock()
    delta = {key: after[key] - before[key] for key in before}
    assert delta["TEA-100:Stock"] == 96
    assert delta["TEA-100:DockSuno Quarantine"] == 2
    assert delta["BIS-040:Stock"] == 40
    assert delta["BIS-040:DockSuno Quarantine"] == 0
    report["wms_stock_delta_after_post"] = delta
    with ThreadPoolExecutor(max_workers=4) as pool:
        duplicates = list(pool.map(lambda _: connector.apply(payload), range(4)))
    assert all(x["picking_ids"] == posted["result"]["picking_ids"] for x in duplicates)
    assert stock() == after
    report["concurrent_duplicate_retries"] = 4
    report["duplicate_stock_unchanged"] = True
    class LostAcknowledgement:
        def apply(self, payload, reverse=False):
            connector.apply(payload, reverse=reverse)
            raise ConnectionError("Simulated lost acknowledgement after real WMS success")
    unknown = sync_receipt(service, LostAcknowledgement(), rid)
    assert unknown["state"] == "retry_required"
    acknowledged = sync_receipt(service, connector, rid)
    assert acknowledged["state"] == "synced" and acknowledged["result"]["picking_ids"] == posted["result"]["picking_ids"]
    assert stock() == after
    report["lost_acknowledgement_retry_safe"] = True
    changed = copy.deepcopy(payload)
    changed["lines"][0].update(received=99, saleable=97)
    try:
        connector.apply(changed)
    except xmlrpc.client.Fault:
        report["payload_mismatch_rejected"] = True
    else:
        raise AssertionError("Changed payload was accepted")
    assert stock() == after
    report["actual_moves"] = connector.call("stock.move", "search_read", [[["picking_id", "in", posted["result"]["picking_ids"]]]], {"fields": ["name", "state", "quantity", "location_id", "location_dest_id", "product_id"]})
    assert len(report["actual_moves"]) == 3 and all(x["state"] == "done" for x in report["actual_moves"])
    service.reverse(rid, 3, "Synthetic WMS verification cleanup", "wms-reverse-" + rid, supervisor)
    reversed_sync = sync_receipt(service, connector, rid)
    assert reversed_sync["state"] == "synced" and reversed_sync["result"]["state"] == "reversed"
    reversal_retry = sync_receipt(service, connector, rid)
    assert reversal_retry["result"]["reversal_ids"] == reversed_sync["result"]["reversal_ids"]
    assert stock() == before
    assert service.inventory() == internal_before
    # Trigger a real Odoo rollback after a valid first picking: a later mapped
    # product is deliberately made non-stockable in this private test database.
    rice_id = connector.call("product.product", "search", [[["default_code", "=", "RICE-020"]]])[0]
    rollback_payload = copy.deepcopy(payload)
    rollback_payload["receipt_id"] = uuid4().hex
    rollback_payload["source_key"] = "docksuno:" + rollback_payload["receipt_id"] + ":3"
    rollback_payload["lines"] = [{"sku": "BIS-040", "received": 40, "damaged": 0, "saleable": 40, "missing": 0},
                                 {"sku": "RICE-020", "received": 2, "damaged": 2, "saleable": 0, "missing": 18}]
    connector.call("product.product", "write", [[rice_id], {"is_storable": False}])
    try:
        try:
            connector.apply(rollback_payload)
        except xmlrpc.client.Fault:
            pass
        else:
            raise AssertionError("Missing stockable mapping was accepted")
        assert connector.call("stock.picking", "search_count", [[["origin", "=", rollback_payload["source_key"]]]]) == 0
        assert stock() == before
        report["odoo_partial_failure_rolled_back"] = True
    finally:
        connector.call("product.product", "write", [[rice_id], {"is_storable": True}])
    report.update(reversal_sync=reversal_retry, wms_stock_after_reversal=stock(), internal_stock_net_zero=True, wms_stock_net_zero=True, verified=True)
    output = ROOT / "docs/evidence/wms-integration.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"verified": True, "receipt_id": rid, "pickings": posted["result"]["picking_names"], "reversals": reversal_retry["result"]["reversal_names"], "stock_net_zero": True, "evidence": str(output.relative_to(ROOT))}, indent=2))


if __name__ == "__main__":
    main()
