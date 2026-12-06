from dataclasses import replace
import json
import pytest

from docksuno.wms import OdooWMS, receipt_payload, sync_receipt


@pytest.mark.parametrize("url", ["https://public.example", "http://127.0.0.1@public.example", "http://127.0.0.1/private", "http://127.0.0.1/?token=x"])
def test_wms_rejects_nonlocal_or_nonorigin_target(tmp_path, url):
    with pytest.raises(ValueError, match="loopback"):
        OdooWMS(tmp_path / "nonexistent-secret", url)


def test_wms_refuses_unposted_unapproved_and_nonsynthetic_receipts():
    base = {"status": "draft", "result": None}
    with pytest.raises(ValueError, match="already-posted"):
        receipt_payload(base)
    base.update(status="committed", result={"receipt_number": "R"}, delivery_id="CUSTOMER-1")
    with pytest.raises(ValueError, match="synthetic"):
        receipt_payload(base)
    base.update(delivery_id="WMS-SYNTH-1", approved_revision=2, confirmed_revision=3, revision=3)
    with pytest.raises(ValueError, match="exact-revision"):
        receipt_payload(base)


def test_wms_isolated_prefix_required_even_before_receipt_lookup(service):
    with pytest.raises(ValueError, match="isolated"):
        sync_receipt(service, None, "not-read")


def test_wms_preserves_internal_commit_and_redacts_remote_error(service):
    original_config = service.config
    service.config = replace(service.config, collection_prefix="wms_" + original_config.collection_prefix)
    service.seed()
    operator, supervisor = {"id": "operator", "role": "operator"}, {"id": "supervisor", "role": "supervisor"}
    receipt = service.create_receipt("4822", "WMS-SYNTH-test", operator)
    rid = receipt["id"]
    service.update_lines(rid, 1, [{"line_id": "rice", "received": 19, "damaged": 1}], operator)
    receipt = service.prepare_readback(rid, 2, operator)
    token = receipt["readback"]["token"]
    service.complete_readback(rid, 2, token, operator)
    service.confirm(rid, 2, token, operator)
    service.approve(rid, 2, supervisor)
    service.commit(rid, 2, "post", operator)
    class Broken:
        def apply(self, *args, **kwargs):
            raise RuntimeError("private-credential-do-not-log")
    status = sync_receipt(service, Broken(), rid)
    assert status["state"] == "retry_required" and status["attempts"] == 1
    assert "private-credential" not in json.dumps(status)
    assert service.get_receipt(rid)["status"] == "committed"
    for name in ["wms_sync", "orders", "inventory", "receipts", "deliveries", "revisions", "audit", "movements", "cases"]:
        for doc in service.col(name).stream():
            doc.reference.delete()
    service.config = original_config
