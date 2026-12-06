import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from docksuno.limits import RequestBounds


def application(limit=0, clock=lambda: 0):
    app = FastAPI()
    app.add_middleware(RequestBounds, max_body_bytes=32, requests_per_minute=limit, clock=clock)
    @app.post('/api/echo')
    async def echo(request: Request):
        return {"text": (await request.body()).decode()}
    @app.get('/api/health')
    def health(): return {"status": "ok"}
    return app


def test_body_limit_and_body_replay():
    with TestClient(application()) as client:
        assert client.post('/api/echo', content='hello').json() == {"text": "hello"}
        assert client.post('/api/echo', content='x'*33).status_code == 413
        def chunks():
            yield b'a'*20
            yield b'b'*20
        assert client.post('/api/echo', content=chunks()).status_code == 413


def test_rate_limit_expires_and_health_remains_available():
    stamp = [0]
    with TestClient(application(2, lambda: stamp[0])) as client:
        assert client.post('/api/echo', content='a').status_code == 200
        assert client.post('/api/echo', content='b').status_code == 200
        response = client.post('/api/echo', content='c')
        assert response.status_code == 429 and response.headers['retry-after'] == '60'
        assert client.get('/api/health').status_code == 200
        stamp[0] = 61
        assert client.post('/api/echo', content='d').status_code == 200


def review_app(**kwargs):
    from docksuno.limits import PublicSandboxBounds
    from fastapi import WebSocket
    app = FastAPI()
    app.add_middleware(PublicSandboxBounds, **kwargs)
    @app.post('/api/echo')
    def echo(): return {'ok': True}
    @app.websocket('/voice')
    async def voice(ws: WebSocket):
        await ws.accept()
        try:
            while True:
                text = await ws.receive_text()
                await ws.send_text(text)
        except Exception:
            pass
    return app


def test_public_sandbox_rejects_cross_origin_mutation_and_websocket():
    from starlette.websockets import WebSocketDisconnect
    with TestClient(review_app()) as client:
        assert client.post('/api/echo', headers={'Origin':'https://evil.example'}).status_code == 403
        assert client.post('/api/echo', headers={'Origin':'http://testserver'}).status_code == 200
        assert client.post('/api/echo').status_code == 200  # Bearer-auth API scripts remain supported.
        for origin in [None, 'https://evil.example', 'null']:
            with pytest.raises(WebSocketDisconnect) as error:
                with client.websocket_connect('/voice', headers={'Origin':origin} if origin else {}):
                    pass
            assert error.value.code == 1008


def test_public_sandbox_voice_budget_and_slot_recovery():
    from starlette.websockets import WebSocketDisconnect
    with TestClient(review_app(max_sessions=2, max_active=1)) as client:
        with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}) as first:
            first.send_text('one')
            assert first.receive_text() == 'one'
            with pytest.raises(WebSocketDisconnect) as error:
                with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}): pass
            assert error.value.code == 1013
        with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}) as second:
            second.send_text('two')
            assert second.receive_text() == 'two'
        with pytest.raises(WebSocketDisconnect) as error:
            with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}): pass
        assert error.value.code == 1013


def test_public_sandbox_voice_frame_size_and_time_limit():
    from starlette.websockets import WebSocketDisconnect
    with TestClient(review_app(max_seconds=0.1)) as client:
        with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}) as ws:
            ws.send_text('x' * 65537)
            with pytest.raises(WebSocketDisconnect) as error: ws.receive_text()
            assert error.value.code == 1008
        with client.websocket_connect('/voice', headers={'Origin':'http://testserver'}) as ws:
            with pytest.raises(WebSocketDisconnect) as error: ws.receive_text()
            assert error.value.code == 1000


def test_global_rate_limit_cannot_be_bypassed_with_different_client_ips():
    app = FastAPI()
    app.add_middleware(RequestBounds, requests_per_minute=1, global_limit=True)
    @app.get('/api/test')
    def get(): return {'ok':True}
    with TestClient(app, client=('first', 1)) as first, TestClient(app, client=('second', 2)) as second:
        assert first.get('/api/test').status_code == 200
        assert second.get('/api/test').status_code == 429


def test_public_voice_budget_not_consumed_by_unauthenticated_attempts(monkeypatch):
    from fastapi import HTTPException
    from starlette.websockets import WebSocketDisconnect
    from docksuno.auth import AuthStore
    monkeypatch.setattr('docksuno.dependencies.get_service', lambda: object())
    def session(self, token):
        if token != 'test-authenticated-session':
            raise HTTPException(401)
        return 'id', {'role': 'operator'}, {}
    monkeypatch.setattr(AuthStore, 'session', session)
    with TestClient(review_app(max_sessions=1, authenticated_only=True)) as client:
        for _ in range(3):
            with pytest.raises(WebSocketDisconnect) as error:
                with client.websocket_connect('/voice', headers={'Origin': 'http://testserver'}):
                    pass
            assert error.value.code == 1008
        client.cookies.set('docksuno_session', 'test-authenticated-session')
        with client.websocket_connect('/voice', headers={'Origin': 'http://testserver'}) as ws:
            ws.send_text('authenticated')
            assert ws.receive_text() == 'authenticated'
