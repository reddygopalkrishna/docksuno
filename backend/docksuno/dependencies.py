import hmac
import time
from functools import lru_cache

from fastapi import Depends, HTTPException, Request
from .auth import AuthStore, COOKIE_NAME, dev_auth_enabled, require_origin
from .config import settings
from .service import WorkflowService


@lru_cache
def get_service() -> WorkflowService:
    return WorkflowService(settings())


def actor_for_token(token: str) -> dict:
    if not dev_auth_enabled() or not isinstance(token, str):
        raise HTTPException(401, "Sign in with a named account")
    config = settings()
    if hmac.compare_digest(token, config.operator_token):
        return {"id": "development-operator", "role": "operator", "_dev_auth": True}
    if hmac.compare_digest(token, config.supervisor_token):
        return {"id": "development-supervisor", "role": "supervisor", "_dev_auth": True}
    raise HTTPException(401, "Invalid session credential")


def get_actor(request: Request, service=Depends(get_service)) -> dict:
    authorization = request.headers.get("authorization", "")
    if authorization.startswith("Bearer ") and dev_auth_enabled():
        return actor_for_token(authorization.removeprefix("Bearer "))
    store = AuthStore(service)
    session_id, user, session = store.session(request.cookies.get(COOKIE_NAME))
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_origin(request)
        store.check_csrf(session, request.headers.get("x-csrf-token"))
    return store.actor(session_id, user, session)


def authenticate_websocket(websocket, auth: dict) -> dict:
    if dev_auth_enabled() and auth.get("token"):
        return actor_for_token(auth["token"])
    require_origin(websocket)
    store = AuthStore(get_service())
    session_id, user, session = store.session(websocket.cookies.get(COOKIE_NAME))
    store.check_csrf(session, auth.get("csrf_token"))
    return store.actor(session_id, user, session)


def validate_actor_session(actor: dict, *, persisted=False):
    if actor.get("_dev_auth"):
        if not dev_auth_enabled():
            raise HTTPException(401, "Development authentication is disabled")
        return
    if not actor.get("_session_id") or actor.get("_expires_at", 0) <= time.time():
        raise HTTPException(401, "Session ended. Sign in again.")
    if persisted:
        _, user, session = AuthStore(get_service()).session_by_id(actor["_session_id"])
        if user["id"] != actor["id"] or user["role"] != actor["role"] or session["auth_version"] != actor["_auth_version"]:
            raise HTTPException(401, "Session identity changed. Sign in again.")
