import os
import uuid
import pytest
from docksuno.config import Settings
from docksuno.service import WorkflowService


@pytest.fixture
def service():
    host = os.getenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8085")
    os.environ["FIRESTORE_EMULATOR_HOST"] = host
    prefix = f"test_{uuid.uuid4().hex[:10]}_"
    config = Settings("local", "demo-docksuno", host, prefix, "operator-demo", "supervisor-demo")
    svc = WorkflowService(config)
    svc.seed()
    yield svc
    for name in ["orders", "inventory", "receipts", "deliveries", "revisions", "audit", "movements", "cases"]:
        for snapshot in svc.col(name).stream():
            snapshot.reference.delete()
    svc.db.close()
