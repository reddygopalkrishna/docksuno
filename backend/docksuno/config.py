"""Configuration keeps emulator development separate from cloud execution."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mode: str
    project: str
    emulator_host: str | None
    collection_prefix: str
    operator_token: str
    supervisor_token: str

    @property
    def demo_auth(self) -> bool:
        return self.operator_token == "operator-demo" or self.supervisor_token == "supervisor-demo"


def settings() -> Settings:
    mode = os.getenv("DOCKSUNO_MODE", "local")
    if mode not in {"local", "cloud"}:
        raise RuntimeError("DOCKSUNO_MODE must be local or cloud")
    local = mode == "local"
    if os.getenv("DOCKSUNO_PUBLIC_SANDBOX") == "1":
        if not local or not os.getenv("DOCKSUNO_COLLECTION_PREFIX", "").startswith("review_"):
            raise RuntimeError("Public sandbox requires local mode and an isolated review_ collection prefix")
    emulator = os.getenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8085") if local else None
    project = os.getenv("GOOGLE_CLOUD_PROJECT", "demo-docksuno" if local else "")
    operator = os.getenv("DOCKSUNO_OPERATOR_TOKEN", "operator-demo" if local else "")
    supervisor = os.getenv("DOCKSUNO_SUPERVISOR_TOKEN", "supervisor-demo" if local else "")
    if not local:
        if os.getenv("FIRESTORE_EMULATOR_HOST"):
            raise RuntimeError("Cloud mode must not set FIRESTORE_EMULATOR_HOST")
        if not project or project.startswith("demo-"):
            raise RuntimeError("Cloud mode requires a real GOOGLE_CLOUD_PROJECT")
        if any(len(token) < 24 or token.endswith("-demo") for token in (operator, supervisor)):
            raise RuntimeError("Cloud mode requires distinct non-demo operator and supervisor tokens of at least 24 characters")
    if not operator or not supervisor or operator == supervisor:
        raise RuntimeError("Operator and supervisor credentials must be distinct and nonempty")
    if local:
        if not project.startswith("demo-"):
            raise RuntimeError("Local mode requires a demo- project ID to prevent accidental live writes")
        os.environ["FIRESTORE_EMULATOR_HOST"] = emulator
    return Settings(mode, project, emulator, os.getenv("DOCKSUNO_COLLECTION_PREFIX", ""), operator, supervisor)
