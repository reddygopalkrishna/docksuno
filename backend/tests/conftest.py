import os
import uuid
import pytest
from docksuno.config import Settings
from docksuno.service import WorkflowService


@pytest.fixture(autouse=True)
def explicit_legacy_test_auth(monkeypatch):
    # Existing deterministic fixtures deliberately exercise the isolated harness.
    # Production defaults remain named login; auth tests explicitly turn this off.
    monkeypatch.setenv("DOCKSUNO_DEV_AUTH", "1")


@pytest.fixture
def service():
    host = os.getenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8085")
    os.environ["FIRESTORE_EMULATOR_HOST"] = host
    prefix = f"test_{uuid.uuid4().hex[:10]}_"
    config = Settings("local", "demo-docksuno", host, prefix, "operator-demo", "supervisor-demo")
    svc = WorkflowService(config)
    svc.seed()
    yield svc
    for name in ["orders", "inventory", "receipts", "deliveries", "revisions", "audit", "movements", "cases", "auth_users", "auth_sessions"]:
        for snapshot in svc.col(name).stream():
            snapshot.reference.delete()
    svc.db.close()
