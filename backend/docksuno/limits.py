"""Small per-instance abuse bounds for a synthetic hosted demo, not a global quota."""
from collections import OrderedDict, deque
import time
from starlette.responses import JSONResponse


class RequestBounds:
    def __init__(self, app, *, max_body_bytes=32768, requests_per_minute=0, max_clients=2048, global_limit=False, clock=time.monotonic):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.limit = requests_per_minute
        self.max_clients = max_clients
        self.clock = clock
        self.clients = OrderedDict()
        self.global_limit = global_limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope.get("path", "").startswith("/api/"):
            return await self.app(scope, receive, send)
        if self.limit and scope["path"] != "/api/health":
            host = "global" if self.global_limit else (scope.get("client") or ("unknown", 0))[0]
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


class PublicSandboxBounds:
    """Single-process review guard; shared demo roles are not production identities."""
    def __init__(self, app, *, max_sessions=20, max_active=2, max_seconds=180, authenticated_only=False, clock=time.monotonic):
        self.app = app
        self.max_sessions = max_sessions
        self.max_active = max_active
        self.max_seconds = max_seconds
        self.clock = clock
        self.started = 0
        self.active = 0
        self.authenticated_only = authenticated_only

    async def __call__(self, scope, receive, send):
        import asyncio
        from urllib.parse import urlsplit
        kind = scope['type']
        if kind not in {'http', 'websocket'}:
            return await self.app(scope, receive, send)
        headers = dict(scope.get('headers', []))
        origin = headers.get(b'origin', b'').decode('latin1')
        host = headers.get(b'host', b'').decode('latin1').lower()
        try:
            parsed = urlsplit(origin)
        except ValueError:
            parsed = urlsplit("")
        valid_origin = bool(origin and parsed.netloc.lower() == host and (
            parsed.scheme == 'https' or parsed.scheme == 'http' and parsed.hostname in {'localhost', '127.0.0.1', 'testserver'}
        ) and not parsed.path and not parsed.query and not parsed.fragment)
        protected_http = kind == 'http' and scope.get('method') not in {'GET', 'HEAD', 'OPTIONS'}
        if (kind == 'websocket' and not valid_origin) or (protected_http and origin and not valid_origin):
            if kind == 'websocket':
                return await send({'type': 'websocket.close', 'code': 1008, 'reason': 'Same-origin review session required'})
            return await JSONResponse({'detail': 'Cross-origin mutations are disabled for this review sandbox'}, status_code=403)(scope, receive, send)
        if kind != 'websocket':
            return await self.app(scope, receive, send)
        if self.authenticated_only:
            from fastapi import HTTPException
            from starlette.requests import HTTPConnection
            from .auth import AuthStore, COOKIE_NAME
            from .dependencies import get_service
            try:
                token = HTTPConnection(scope).cookies.get(COOKIE_NAME)
                _, user, _ = await asyncio.to_thread(AuthStore(get_service()).session, token)
                if user['role'] != 'operator':
                    raise HTTPException(403, 'Operator session required')
            except HTTPException:
                return await send({'type': 'websocket.close', 'code': 1008, 'reason': 'Named operator session required'})
        if self.active >= self.max_active or self.started >= self.max_sessions:
            return await send({'type': 'websocket.close', 'code': 1013, 'reason': 'Temporary review voice budget exhausted or busy'})
        self.active += 1
        self.started += 1
        recent = deque()
        closed = False
        async def bounded_receive():
            nonlocal closed
            message = await receive()
            if message['type'] == 'websocket.receive':
                size = len(message.get('bytes') or b'') + len((message.get('text') or '').encode())
                now = self.clock()
                while recent and recent[0] <= now - 1:
                    recent.popleft()
                recent.append(now)
                if size > 65536 or len(recent) > 80:
                    closed = True
                    await send({'type': 'websocket.close', 'code': 1008, 'reason': 'Voice frame limit exceeded'})
                    return {'type': 'websocket.disconnect', 'code': 1008}
            return message
        try:
            await asyncio.wait_for(self.app(scope, bounded_receive, send), timeout=self.max_seconds)
        except asyncio.TimeoutError:
            if not closed:
                await send({'type': 'websocket.close', 'code': 1000, 'reason': 'Temporary review session time limit'})
        finally:
            self.active -= 1
