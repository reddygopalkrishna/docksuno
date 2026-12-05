import hmac
from functools import lru_cache

from fastapi import Header, HTTPException
from .config import settings
from .service import WorkflowService


@lru_cache
def get_service() -> WorkflowService:
    return WorkflowService(settings())


def actor_for_token(token: str) -> dict:
    config = settings()
    if hmac.compare_digest(token, config.operator_token):
        return {"id": "operator", "role": "operator"}
    if hmac.compare_digest(token, config.supervisor_token):
        return {"id": "supervisor", "role": "supervisor"}
    raise HTTPException(401, "Invalid session credential")


def get_actor(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "A Bearer session credential is required")
    return actor_for_token(authorization.removeprefix("Bearer "))
