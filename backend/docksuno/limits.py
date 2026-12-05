"""Small per-instance abuse bounds for a synthetic hosted demo, not a global quota."""
from collections import OrderedDict, deque
import time
from starlette.responses import JSONResponse


class RequestBounds:
    def __init__(self, app, *, max_body_bytes=32768, requests_per_minute=0, max_clients=2048, clock=time.monotonic):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.limit = requests_per_minute
        self.max_clients = max_clients
        self.clock = clock
        self.clients = OrderedDict()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope.get("path", "").startswith("/api/"):
            return await self.app(scope, receive, send)
        if self.limit and scope["path"] != "/api/health":
            host = (scope.get("client") or ("unknown", 0))[0]
            stamp = self.clock()
            recent = self.clients.pop(host, deque())
            while recent and recent[0] <= stamp - 60:
                recent.popleft()
            self.clients[host] = recent
            while len(self.clients) > self.max_clients:
                self.clients.popitem(last=False)
            if len(recent) >= self.limit:
                return await JSONResponse({"detail": "Too many requests. Wait a minute and retry."}, status_code=429, headers={"Retry-After": "60"})(scope, receive, send)
            recent.append(stamp)
        headers = dict(scope.get("headers", []))
        try:
            length = int(headers.get(b"content-length", b"0"))
        except ValueError:
            return await JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)(scope, receive, send)
        if length > self.max_body_bytes:
            return await JSONResponse({"detail": "Request body is too large"}, status_code=413)(scope, receive, send)
        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > self.max_body_bytes:
                return await JSONResponse({"detail": "Request body is too large"}, status_code=413)(scope, receive, send)
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        first = True
        async def replay():
            nonlocal first
            if first:
                first = False
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()
        return await self.app(scope, replay, send)
