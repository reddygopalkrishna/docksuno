import pytest
from fastapi.testclient import TestClient
from docksuno.dependencies import get_service
from docksuno.main import app

OP = {"Authorization": "Bearer operator-demo"}
SUP = {"Authorization": "Bearer supervisor-demo"}


@pytest.fixture
def client(service):
    app.dependency_overrides[get_service] = lambda: service
    # Lifespan has a direct get_service call for the real app; tests seed their own namespace.
    with TestClient(app, raise_server_exceptions=True) as client:
        yield client
    app.dependency_overrides.clear()


def test_api_requires_auth_and_strict_integer_counts(client):
    assert client.get("/api/orders").status_code == 401
    assert client.get("/api/orders", headers={"Authorization": "Bearer nope"}).status_code == 401
    orders = client.get("/api/orders", headers=OP)
    assert orders.status_code == 200 and len(orders.json()) == 2
    r = client.post("/api/receipts", json={"po_id": "4821", "delivery_id": "api-delivery"}, headers=OP).json()
    bad = client.patch(f'/api/receipts/{r["id"]}/lines', json={"expected_revision": 1, "lines": [{"line_id": "tea", "received": "98", "damaged": 2}]}, headers=OP)
    assert bad.status_code == 422
    forbidden = client.post(f'/api/receipts/{r["id"]}/approve', json={"expected_revision": 1}, headers=OP)
    assert forbidden.status_code == 403


def test_api_full_clean_journey(client):
    r = client.post("/api/receipts", json={"po_id": "4822", "delivery_id": "API-CLEAN"}, headers=OP).json()
    url = f'/api/receipts/{r["id"]}'
    r = client.patch(url+"/lines", json={"expected_revision": r["revision"], "lines": [{"line_id": "rice", "received": 20, "damaged": 0}]}, headers=OP).json()
    r = client.post(url+"/readback", json={"expected_revision": r["revision"]}, headers=OP).json()
    token = r["readback"]["token"]
    body = {"expected_revision": r["revision"], "token": token}
    assert client.post(url+"/confirm", json=body, headers=OP).status_code == 409
    assert client.post(url+"/readback-complete", json=body, headers=OP).status_code == 200
    assert client.post(url+"/confirm", json=body, headers=OP).json()["status"] == "confirmed"
    result = client.post(url+"/commit", json={"expected_revision": r["revision"], "idempotency_key": "api-post"}, headers=OP)
    assert result.status_code == 200 and result.json()["status"] == "committed"
    assert "api;dur=" in result.headers["server-timing"]
