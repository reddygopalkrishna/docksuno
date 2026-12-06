import hashlib
import time
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from docksuno.auth import AuthStore, COOKIE_NAME, LoginBounds, hash_password, verify_password
from docksuno.dependencies import get_service, actor_for_token, authenticate_websocket, validate_actor_session
from docksuno.main import app

PASSWORD = 'test-only-long-password-42'


@pytest.fixture
def auth_client(service, monkeypatch):
    monkeypatch.setenv('DOCKSUNO_DEV_AUTH', '0')
    monkeypatch.setenv('DOCKSUNO_PUBLIC_SANDBOX', '0')
    monkeypatch.setenv('DOCKSUNO_MODE', 'local')
    monkeypatch.setattr('docksuno.auth_api.login_bounds', LoginBounds())
    monkeypatch.setattr('docksuno.dependencies.get_service', lambda: service)
    store = AuthStore(service)
    store.seed_user('worker.test', 'Worker Test', 'operator', PASSWORD)
    store.seed_user('reviewer.test', 'Reviewer Test', 'supervisor', PASSWORD)
    app.dependency_overrides[get_service] = lambda: service
    with TestClient(app, base_url='http://testserver') as client:
        yield client, store
    app.dependency_overrides.clear()


def login(client, username='worker.test'):
    response = client.post('/api/auth/login', json={'username': username, 'password': PASSWORD}, headers={'Origin': 'http://testserver'})
    assert response.status_code == 200, response.text
    return response


def test_password_hash_salted_and_bounded():
    first, second = hash_password(PASSWORD), hash_password(PASSWORD)
    assert first != second and PASSWORD not in str(first)
    assert verify_password(PASSWORD, first)
    assert not verify_password('wrong', first)
    assert not verify_password('x' * 129, first)
    with pytest.raises(ValueError):
        hash_password('short')


def test_login_cookie_identity_and_no_client_role_assignment(auth_client):
    client, store = auth_client
    assert client.get('/api/auth/me').status_code == 401
    response = login(client)
    cookie = response.headers['set-cookie'].lower()
    assert 'httponly' in cookie and 'samesite=strict' in cookie and 'max-age=7200' in cookie
    data = response.json()
    assert data['user']['role'] == 'operator' and data['user']['id'] == 'worker.test'
    assert 'password' not in str(data) and '_session_id' not in str(data)
    assert client.get('/api/auth/me').json() == data
    assert client.get('/api/orders').status_code == 200
    denied = client.post('/api/auth/login', json={'username': 'worker.test', 'password': PASSWORD, 'role': 'supervisor'}, headers={'Origin': 'http://testserver'})
    assert denied.status_code == 422
    first_token = client.cookies.get(COOKIE_NAME)
    login(client)
    assert client.cookies.get(COOKIE_NAME) != first_token
    assert store.sessions().document(hashlib.sha256(first_token.encode()).hexdigest()).get().exists
    assert not store.sessions().document(first_token).get().exists


def test_mutations_require_csrf_origin_and_actual_role(auth_client):
    client, _ = auth_client
    session = login(client).json()
    headers = {'Origin': 'http://testserver', 'X-CSRF-Token': session['csrf_token']}
    payload = {'po_id': '4821', 'delivery_id': 'AUTH-TEST-01'}
    assert client.post('/api/receipts', json=payload).status_code == 403
    assert client.post('/api/receipts', json=payload, headers={'Origin': 'http://testserver'}).status_code == 403
    assert client.post('/api/receipts', json=payload, headers={**headers, 'Origin': 'https://evil.example'}).status_code == 403
    receipt = client.post('/api/receipts', json=payload, headers=headers).json()
    assert receipt['id']
    assert client.post(f'/api/receipts/{receipt["id"]}/approve', json={'expected_revision': 1}, headers={**headers, 'X-Role': 'supervisor'}).status_code == 403
    supervisor = login(client, 'reviewer.test').json()
    assert client.post('/api/receipts', json={**payload, 'delivery_id': 'AUTH-TEST-02'}, headers={'Origin': 'http://testserver', 'X-CSRF-Token': supervisor['csrf_token']}).status_code == 403


def test_logout_revokes_stolen_cookie_and_invalidates_persisted_actor(auth_client):
    client, store = auth_client
    data = login(client).json()
    token = client.cookies.get(COOKIE_NAME)
    sid, user, session = store.session(token)
    actor = store.actor(sid, user, session)
    validate_actor_session(actor, persisted=True)
    assert client.post('/api/auth/logout', json={}, headers={'Origin': 'http://testserver', 'X-CSRF-Token': data['csrf_token']}).status_code == 204
    assert client.get('/api/auth/me').status_code == 401
    client.cookies.set(COOKIE_NAME, token)
    assert client.get('/api/orders').status_code == 401
    with pytest.raises(HTTPException) as error:
        validate_actor_session(actor, persisted=True)
    assert error.value.status_code == 401


@pytest.mark.parametrize('change', ['expiry', 'role', 'password', 'disabled'])
def test_session_expires_on_server_change(auth_client, change):
    client, store = auth_client
    login(client)
    sid, user, session = store.session(client.cookies.get(COOKIE_NAME))
    if change == 'expiry':
        store.sessions().document(sid).update({'expires_at': time.time() - 1})
    elif change == 'password':
        store.seed_user('worker.test', 'Worker Test', 'operator', PASSWORD + '-new', rotate=True)
    else:
        store.users().document(user['id']).update({'role': 'supervisor'} if change == 'role' else {'active': False})
    assert client.get('/api/auth/me').status_code == 401
    assert client.get('/api/orders').status_code == 401


def test_login_failures_generic_and_bounded(auth_client):
    client, _ = auth_client
    for username in ['worker.test', 'nobody.test']:
        response = client.post('/api/auth/login', json={'username': username, 'password': 'wrong'}, headers={'Origin': 'http://testserver'})
        assert response.status_code == 401 and response.json()['detail'] == 'Username or password is incorrect'
    for _ in range(4):
        client.post('/api/auth/login', json={'username': 'worker.test', 'password': 'wrong'}, headers={'Origin': 'http://testserver'})
    assert client.post('/api/auth/login', json={'username': 'worker.test', 'password': PASSWORD}, headers={'Origin': 'http://testserver'}).status_code == 429
    malformed = client.post('/api/auth/login', json={'username': 'worker.test', 'password': 'x' * 129}, headers={'Origin': 'http://testserver'})
    assert malformed.status_code == 422 and 'x' * 129 not in malformed.text


def test_public_cookie_secure_and_legacy_auth_cannot_be_enabled(auth_client, monkeypatch):
    client, _ = auth_client
    monkeypatch.setenv('DOCKSUNO_PUBLIC_SANDBOX', '1')
    monkeypatch.setenv('DOCKSUNO_DEV_AUTH', '1')
    with TestClient(app, base_url='https://review.test') as secure_client:
        response = secure_client.post('/api/auth/login', json={'username': 'worker.test', 'password': PASSWORD}, headers={'Origin': 'https://review.test'})
        assert response.status_code == 200
        assert 'Secure' in response.headers['set-cookie']
        assert secure_client.get('/api/auth/me').status_code == 200
        assert secure_client.post('/api/auth/logout', json={}, headers={'Origin': 'http://review.test', 'X-CSRF-Token': response.json()['csrf_token']}).status_code == 403
    with pytest.raises(HTTPException):
        actor_for_token('operator-demo')
    assert client.get('/api/orders', headers={'Authorization': 'Bearer operator-demo'}).status_code == 401


def test_websocket_cookie_csrf_and_no_database_per_audio_frame(auth_client, monkeypatch):
    client, store = auth_client
    data = login(client).json()
    connection = SimpleNamespace(headers={'host': 'testserver', 'origin': 'http://testserver'}, cookies={COOKIE_NAME: client.cookies.get(COOKIE_NAME)})
    actor = authenticate_websocket(connection, {'csrf_token': data['csrf_token']})
    assert actor['role'] == 'operator'
    with pytest.raises(HTTPException):
        authenticate_websocket(connection, {'csrf_token': 'bad'})
    monkeypatch.setattr(AuthStore, 'session_by_id', lambda *_: pytest.fail('PCM expiry check must not query database'))
    validate_actor_session(actor)
    with pytest.raises(HTTPException):
        validate_actor_session({**actor, '_expires_at': 0})
