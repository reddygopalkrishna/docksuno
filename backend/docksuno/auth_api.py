from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictStr

from .auth import AuthStore, COOKIE_NAME, login_bounds, require_origin, secure_cookie
from .dependencies import get_actor, get_service

router = APIRouter(prefix="/api/auth")


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: StrictStr = Field(min_length=1, max_length=64)
    password: StrictStr = Field(min_length=1, max_length=128)


@router.post("/login")
def login(body: Login, request: Request, response: Response, service=Depends(get_service)):
    require_origin(request)
    login_bounds.check(body.username.lower(), request.client.host if request.client else "unknown")
    if not login_bounds.slots.acquire(blocking=False):
        raise HTTPException(429, "Sign-in service is busy. Try again shortly.")
    try:
        token, result, ttl = AuthStore(service).login(body.username, body.password)
        response.set_cookie(COOKIE_NAME, token, max_age=ttl, httponly=True, secure=secure_cookie(), samesite="strict", path="/")
        response.headers["Cache-Control"] = "no-store"
        return result
    finally:
        login_bounds.slots.release()


@router.get("/me")
def me(request: Request, response: Response, service=Depends(get_service)):
    _, user, session = AuthStore(service).session(request.cookies.get(COOKIE_NAME))
    response.headers["Cache-Control"] = "no-store"
    return AuthStore.envelope(user, session)


@router.post("/logout", status_code=204)
def logout(response: Response, actor=Depends(get_actor), service=Depends(get_service)):
    if actor.get("_session_id"):
        AuthStore(service).logout(actor["_session_id"])
    response.delete_cookie(COOKIE_NAME, secure=secure_cookie(), httponly=True, samesite="strict", path="/")
    response.headers["Cache-Control"] = "no-store"
