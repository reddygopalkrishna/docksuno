from contextlib import asynccontextmanager
import logging
import json
import os
from pathlib import Path
import time

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .config import settings
from .limits import RequestBounds, PublicSandboxBounds
from .dependencies import get_actor, get_service
logging.basicConfig(level=logging.INFO, format="%(message)s")

from .models import Commit, CreateReceipt, ReadbackToken, Reason, Reverse, Revision, UpdateLines


@asynccontextmanager
async def lifespan(app):
    get_service().seed()
    yield


app = FastAPI(title="DockSuno receiving API", version="0.1.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def bounded_validation_error(request, error):
    if request.url.path == "/api/auth/login":
        # Pydantic's normal response includes the rejected input. Never echo
        # a password, even when it is malformed or exceeds the input bound.
        return JSONResponse({"detail": "Provide a username and a password within the supported limits."}, status_code=422, headers={"Cache-Control": "no-store"})
    return await request_validation_exception_handler(request, error)


public_sandbox = os.getenv("DOCKSUNO_PUBLIC_SANDBOX") == "1"
http_rate_limit = 180 if public_sandbox else (max(30, min(600, int(os.getenv("DOCKSUNO_HTTP_RATE_LIMIT", "180")))) if os.getenv("DOCKSUNO_MODE", "local") == "cloud" else 0)
app.add_middleware(RequestBounds, max_body_bytes=32768, global_limit=public_sandbox, requests_per_minute=http_rate_limit)
if public_sandbox:
    app.add_middleware(PublicSandboxBounds, authenticated_only=True)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=False, allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"])


@app.middleware("http")
async def timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter()-start)*1000, 1)
    response.headers["Server-Timing"] = f"api;dur={duration_ms}"
    logging.getLogger("docksuno.http").info(json.dumps({"severity": "INFO", "event": "http_response", "method": request.method, "path": request.url.path, "status": response.status_code, "latency_ms": duration_ms}))
    return response


@app.get("/api/health")
def health():
    config = settings()
    return {"status": "ok", "database": "firestore-emulator" if config.emulator_host else "firestore", "voice_mode": "local", "demo_auth": config.demo_auth, "auth_mode": "named_sessions", "dev_auth": config.demo_auth, "public_sandbox": public_sandbox, "wms_enabled": os.getenv("DOCKSUNO_WMS_ENABLED", "0") == "1"}


@app.get("/api/orders")
def orders(actor=Depends(get_actor), service=Depends(get_service)):
    return service.list_orders()


@app.get("/api/receipts")
def receipts(actor=Depends(get_actor), service=Depends(get_service)):
    return service.list_receipts()


@app.post("/api/receipts")
def create(body: CreateReceipt, actor=Depends(get_actor), service=Depends(get_service)):
    return service.create_receipt(body.po_id, body.delivery_id, actor)


@app.get("/api/receipts/{receipt_id}")
def receipt(receipt_id: str, actor=Depends(get_actor), service=Depends(get_service)):
    return service.get_receipt(receipt_id)


@app.patch("/api/receipts/{receipt_id}/lines")
def lines(receipt_id: str, body: UpdateLines, actor=Depends(get_actor), service=Depends(get_service)):
    return service.update_lines(receipt_id, body.expected_revision, [l.model_dump() for l in body.lines], actor)


@app.post("/api/receipts/{receipt_id}/readback")
def readback(receipt_id: str, body: Revision, actor=Depends(get_actor), service=Depends(get_service)):
    return service.prepare_readback(receipt_id, body.expected_revision, actor)


@app.post("/api/receipts/{receipt_id}/readback-complete")
def readback_complete(receipt_id: str, body: ReadbackToken, actor=Depends(get_actor), service=Depends(get_service)):
    return service.complete_readback(receipt_id, body.expected_revision, body.token, actor)


@app.post("/api/receipts/{receipt_id}/interrupt")
def interrupt(receipt_id: str, body: Revision, actor=Depends(get_actor), service=Depends(get_service)):
    return service.interrupt(receipt_id, body.expected_revision, actor)


@app.post("/api/receipts/{receipt_id}/confirm")
def confirm(receipt_id: str, body: ReadbackToken, actor=Depends(get_actor), service=Depends(get_service)):
    return service.confirm(receipt_id, body.expected_revision, body.token, actor)


@app.post("/api/receipts/{receipt_id}/approve")
def approve(receipt_id: str, body: Revision, actor=Depends(get_actor), service=Depends(get_service)):
    return service.approve(receipt_id, body.expected_revision, actor)


@app.post("/api/receipts/{receipt_id}/return")
def recount(receipt_id: str, body: Reason, actor=Depends(get_actor), service=Depends(get_service)):
    return service.return_for_recount(receipt_id, body.expected_revision, body.reason, actor)


@app.post("/api/receipts/{receipt_id}/commit")
def commit(receipt_id: str, body: Commit, actor=Depends(get_actor), service=Depends(get_service)):
    return service.commit(receipt_id, body.expected_revision, body.idempotency_key, actor)


@app.post("/api/receipts/{receipt_id}/reverse")
def reverse(receipt_id: str, body: Reverse, actor=Depends(get_actor), service=Depends(get_service)):
    return service.reverse(receipt_id, body.expected_revision, body.reason, body.idempotency_key, actor)


@app.get("/api/inventory")
def inventory(actor=Depends(get_actor), service=Depends(get_service)):
    return service.inventory()


@app.get("/api/cases")
def cases(actor=Depends(get_actor), service=Depends(get_service)):
    return service.cases()


try:
    from .voice import router as voice_router
except ModuleNotFoundError as exc:
    if exc.name != "docksuno.voice":
        raise
else:
    app.include_router(voice_router)

from .wms_api import router as wms_router
app.include_router(wms_router)
from .auth_api import router as auth_router
app.include_router(auth_router)

static_dir = Path(os.getenv("DOCKSUNO_STATIC_DIR", "../frontend/dist"))
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
