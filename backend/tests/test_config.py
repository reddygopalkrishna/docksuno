import pytest
from docksuno.config import settings


def test_local_mode_rejects_live_project(monkeypatch):
    monkeypatch.setenv("DOCKSUNO_MODE", "local")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "production-project")
    with pytest.raises(RuntimeError, match="demo-"):
        settings()


def test_cloud_mode_rejects_demo_auth_and_emulator(monkeypatch):
    monkeypatch.setenv("DOCKSUNO_MODE", "cloud")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "cloud-project")
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8085")
    with pytest.raises(RuntimeError, match="must not set"):
        settings()
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST")
    monkeypatch.setenv("DOCKSUNO_OPERATOR_TOKEN", "operator-demo")
    monkeypatch.setenv("DOCKSUNO_SUPERVISOR_TOKEN", "supervisor-demo")
    with pytest.raises(RuntimeError, match="non-demo"):
        settings()


def test_cloud_mode_requires_distinct_role_credentials(monkeypatch):
    monkeypatch.setenv("DOCKSUNO_MODE", "cloud")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "cloud-project")
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST", raising=False)
    monkeypatch.setenv("DOCKSUNO_OPERATOR_TOKEN", "x" * 32)
    monkeypatch.setenv("DOCKSUNO_SUPERVISOR_TOKEN", "x" * 32)
    with pytest.raises(RuntimeError, match="distinct"):
        settings()


def test_public_sandbox_requires_isolated_local_data(monkeypatch):
    monkeypatch.setenv('DOCKSUNO_PUBLIC_SANDBOX', '1')
    monkeypatch.setenv('DOCKSUNO_MODE', 'local')
    monkeypatch.setenv('GOOGLE_CLOUD_PROJECT', 'demo-docksuno')
    monkeypatch.setenv('DOCKSUNO_COLLECTION_PREFIX', '')
    with pytest.raises(RuntimeError, match='isolated review_'):
        settings()
    monkeypatch.setenv('DOCKSUNO_COLLECTION_PREFIX', 'review_demo_')
    assert settings().project == 'demo-docksuno'
    monkeypatch.setenv('DOCKSUNO_MODE', 'cloud')
    with pytest.raises(RuntimeError, match='isolated review_'):
        settings()
