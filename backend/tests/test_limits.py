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
