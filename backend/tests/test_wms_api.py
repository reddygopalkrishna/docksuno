from dataclasses import replace
import pytest
from fastapi.testclient import TestClient

from docksuno.dependencies import get_service
from docksuno.main import app
from docksuno.wms_api import get_wms_connector

OP = {"Authorization": "Bearer operator-demo"}
SUP = {"Authorization": "Bearer supervisor-demo"}


@pytest.fixture
def wms_client(service):
    original_config = service.config
    service.config = replace(service.config, collection_prefix="wms_" + original_config.collection_prefix)
    service.seed()
    app.dependency_overrides[get_service] = lambda: service
    app.dependency_overrides[get_wms_connector] = lambda: None
    with TestClient(app) as client:
        yield client, service
    app.dependency_overrides.clear()
    for name in ["wms_sync", "orders", "inventory", "receipts", "deliveries", "revisions", "audit", "movements", "cases"]:
        for doc in service.col(name).stream():
            doc.reference.delete()
    service.config = original_config


def draft(client):
    return client.post("/api/receipts", json={"po_id": "4822", "delivery_id": "WMS-SYNTH-api"}, headers=OP).json()


def committed(client):
    receipt = draft(client)
    url = "/api/receipts/" + receipt["id"]
    client.patch(url + "/lines", json={"expected_revision": 1, "lines": [{"line_id": "rice", "received": 19, "damaged": 1}]}, headers=OP)
    readback = client.post(url + "/readback", json={"expected_revision": 2}, headers=OP).json()
    token = {"expected_revision": 2, "token": readback["readback"]["token"]}
    client.post(url + "/readback-complete", json=token, headers=OP)
    client.post(url + "/confirm", json=token, headers=OP)
    client.post(url + "/approve", json={"expected_revision": 2}, headers=SUP)
    assert client.post(url + "/commit", json={"expected_revision": 2, "idempotency_key": "post"}, headers=OP).status_code == 200
    return url


def test_wms_api_auth_disabled_and_draft_guard(wms_client):
    client, _ = wms_client
    r = draft(client)
    url = "/api/receipts/" + r["id"]
    assert client.get(url + "/wms").status_code == 401
    assert client.post(url + "/wms-sync", json={"expected_revision": 1}).status_code == 401
    assert client.get(url + "/wms", headers=OP).json()["state"] == "disabled"
    assert client.post(url + "/wms-sync", json={"expected_revision": 1}, headers=OP).status_code == 409
    app.dependency_overrides[get_wms_connector] = lambda: object()
    assert client.get(url + "/wms", headers=OP).json()["state"] == "ineligible"
    assert client.post(url + "/wms-sync", json={"expected_revision": 1}, headers=OP).status_code == 409


def test_wms_api_revision_roles_and_safe_failure_retry(wms_client):
    client, service = wms_client
    url = committed(client)
    calls = []
    class Connector:
        broken = True
        def apply(self, payload, reverse=False):
            calls.append(reverse)
            if self.broken:
                raise RuntimeError("secret-provider-trace")
            return {"state": "reversed" if reverse else "posted", "picking_names": ["WH/IN/TEST"], "reversal_names": ["WH/OUT/TEST"] if reverse else [], "private_field": "must-not-leak"}
    connector = Connector()
    app.dependency_overrides[get_wms_connector] = lambda: connector
    assert client.get(url + "/wms", headers=OP).json()["state"] == "not_synced"
    assert client.post(url + "/wms-sync", json={"expected_revision": 1}, headers=OP).status_code == 409
    assert calls == []
    failed = client.post(url + "/wms-sync", json={"expected_revision": 2}, headers=OP)
    assert failed.json()["state"] == "retry_required" and "secret-provider-trace" not in failed.text
    connector.broken = False
    synced = client.post(url + "/wms-sync", json={"expected_revision": 2}, headers=OP)
    assert synced.json()["state"] == "synced" and synced.json()["attempts"] == 2
    assert "must-not-leak" not in synced.text
    assert client.post(url + "/reverse", json={"expected_revision": 2, "reason": "Synthetic API cleanup", "idempotency_key": "reverse"}, headers=SUP).status_code == 200
    before = len(calls)
    assert client.post(url + "/wms-sync", json={"expected_revision": 2}, headers=OP).status_code == 403
    assert len(calls) == before
    result = client.post(url + "/wms-sync", json={"expected_revision": 2}, headers=SUP)
    assert result.json()["operation"] == "reverse" and result.json()["result"]["state"] == "reversed"


def test_operator_cannot_reverse_racing_state_change(wms_client, monkeypatch):
    client, service = wms_client
    url = committed(client)
    class Connector:
        def apply(self, *args, **kwargs):
            raise AssertionError("WMS must not be reached")
    app.dependency_overrides[get_wms_connector] = lambda: Connector()
    original = service.get_receipt
    count = 0
    def racing(receipt_id):
        nonlocal count
        count += 1
        value = original(receipt_id)
        if count >= 3:
            value["status"] = "reversed"
        return value
    monkeypatch.setattr(service, "get_receipt", racing)
    result = client.post(url + "/wms-sync", json={"expected_revision": 2}, headers=OP)
    assert result.status_code == 409


def test_health_exposes_only_wms_capability_flag(wms_client, monkeypatch):
    client, _ = wms_client
    monkeypatch.setenv("DOCKSUNO_WMS_ENABLED", "1")
    monkeypatch.setenv("DOCKSUNO_WMS_CREDENTIALS_FILE", "/private/secret-wms-file")
    enabled = client.get("/api/health")
    assert enabled.status_code == 200 and enabled.json()["wms_enabled"] is True
    assert "secret-wms-file" not in enabled.text
    monkeypatch.setenv("DOCKSUNO_WMS_ENABLED", "0")
    assert client.get("/api/health").json()["wms_enabled"] is False
