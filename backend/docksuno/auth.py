"""Named prototype identities and revocable opaque sessions, independent of billing."""
from collections import OrderedDict, deque
from datetime import datetime, timezone
import base64
import hashlib
import hmac
import os
import re
import secrets
import threading
import time
from urllib.parse import urlsplit

from fastapi import HTTPException

COOKIE_NAME = "docksuno_session"
PASSWORD_ITERATIONS = 600_000


def dev_auth_enabled():
    return os.getenv("DOCKSUNO_DEV_AUTH", "0") == "1" and os.getenv("DOCKSUNO_MODE", "local") == "local" and os.getenv("DOCKSUNO_PUBLIC_SANDBOX", "0") != "1"


def secure_cookie():
    return os.getenv("DOCKSUNO_PUBLIC_SANDBOX") == "1" or os.getenv("DOCKSUNO_MODE", "local") == "cloud" or os.getenv("DOCKSUNO_AUTH_COOKIE_SECURE") == "1"


def require_origin(connection):
    origin = connection.headers.get("origin", "")
    host = connection.headers.get("host", "").lower()
    try:
        parsed = urlsplit(origin)
    except ValueError:
        raise HTTPException(403, "Same-origin sign-in or action required")
    allowed_scheme = "https" if secure_cookie() else "http"
    same = parsed.scheme == allowed_scheme and parsed.netloc.lower() == host
    local_ui = not secure_cookie() and origin in {"http://localhost:5173", "http://127.0.0.1:5173"}
    if not origin or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or not (same or local_ui):
        raise HTTPException(403, "Same-origin sign-in or action required")


def hash_password(password):
    if not isinstance(password, str) or not 14 <= len(password) <= 128:
        raise ValueError("Seeded password must contain 14–128 characters")
    salt = secrets.token_bytes(16)
    value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return {"algorithm": "pbkdf2_sha256", "iterations": PASSWORD_ITERATIONS,
            "salt": base64.b64encode(salt).decode(), "digest": base64.b64encode(value).decode()}


def verify_password(password, record):
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        return False
    try:
        if record["algorithm"] != "pbkdf2_sha256" or record["iterations"] != PASSWORD_ITERATIONS:
            return False
        salt = base64.b64decode(record["salt"], validate=True)
        expected = base64.b64decode(record["digest"], validate=True)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
        return hmac.compare_digest(actual, expected)
    except (ValueError, KeyError, TypeError):
        return False


_dummy_password = hash_password(secrets.token_urlsafe(32))


class LoginBounds:
    """Per-process bounds, appropriate to the single-instance review deployment."""
    def __init__(self):
        self.lock = threading.Lock()
        self.attempts = OrderedDict()
        self.slots = threading.BoundedSemaphore(2)

    def check(self, username, address):
        stamp = time.monotonic()
        keys = [("user:" + username, 5, 300), ("ip:" + address, 15, 300), ("global", 30, 300)]
        with self.lock:
            for key, limit, window in keys:
                values = self.attempts.pop(key, deque())
                while values and values[0] <= stamp - window:
                    values.popleft()
                self.attempts[key] = values
                if len(values) >= limit:
                    raise HTTPException(429, "Too many sign-in attempts. Wait five minutes.", headers={"Retry-After": "300"})
            for key, _, _ in keys:
                self.attempts[key].append(stamp)
            while len(self.attempts) > 4096:
                self.attempts.popitem(last=False)


login_bounds = LoginBounds()


class AuthStore:
    def __init__(self, service, clock=time.time):
        self.service, self.clock = service, clock

    def users(self):
        return self.service.col("auth_users")

    def sessions(self):
        return self.service.col("auth_sessions")

    @staticmethod
    def username(value):
        if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}", value):
            raise ValueError("Username must use 3–64 letters, digits, dots, underscores or hyphens")
        return value.lower()

    def seed_user(self, username, display_name, role, password, *, rotate=False):
        username = self.username(username)
        if role not in {"operator", "supervisor"}:
            raise ValueError("Invalid server role")
        ref = self.users().document(username)
        record = {"id": username, "username": username, "display_name": str(display_name)[:80], "role": role,
                  "password_hash": hash_password(password), "active": True, "auth_version": secrets.token_hex(16)}
        if ref.get().exists:
            if not rotate:
                return False
            ref.set(record)
        else:
            ref.create(record)
        return True

    def login(self, username, password):
        try:
            username = self.username(username)
        except ValueError:
            username = "invalid-username"
        snap = self.users().document(username).get()
        user = snap.to_dict() if snap.exists else None
        valid = verify_password(password, user.get("password_hash", _dummy_password) if user else _dummy_password)
        if not valid or not user or not user.get("active") or user.get("role") not in {"operator", "supervisor"}:
            raise HTTPException(401, "Username or password is incorrect")
        token = "ds_" + secrets.token_urlsafe(32)
        session_id = hashlib.sha256(token.encode()).hexdigest()
        ttl = max(900, min(28800, int(os.getenv("DOCKSUNO_SESSION_TTL_SECONDS", "7200"))))
        session = {"user_id": user["id"], "role": user["role"], "auth_version": user["auth_version"],
                   "created_at": self.clock(), "expires_at": self.clock() + ttl, "revoked_at": None,
                   "csrf_token": secrets.token_urlsafe(32)}
        self.sessions().document(session_id).create(session)
        return token, self.envelope(user, session), ttl

    def session(self, token):
        if not isinstance(token, str) or not re.fullmatch(r"ds_[A-Za-z0-9_-]{43}", token):
            raise HTTPException(401, "Sign in to continue")
        session_id = hashlib.sha256(token.encode()).hexdigest()
        return self.session_by_id(session_id)

    def session_by_id(self, session_id):
        snap = self.sessions().document(session_id).get()
        session = snap.to_dict() if snap.exists else None
        if not session or session.get("revoked_at") is not None or session["expires_at"] <= self.clock():
            raise HTTPException(401, "Session ended. Sign in again.")
        user_snap = self.users().document(session["user_id"]).get()
        user = user_snap.to_dict() if user_snap.exists else None
        if not user or not user.get("active") or user.get("role") != session["role"] or user.get("auth_version") != session["auth_version"]:
            raise HTTPException(401, "Session ended. Sign in again.")
        return session_id, user, session

    @staticmethod
    def envelope(user, session):
        return {"user": {k: user[k] for k in ("id", "username", "display_name", "role")},
                "csrf_token": session["csrf_token"],
                "expires_at": datetime.fromtimestamp(session["expires_at"], timezone.utc).isoformat()}

    @staticmethod
    def actor(session_id, user, session):
        return {**{k: user[k] for k in ("id", "username", "display_name", "role")},
                "_session_id": session_id, "_expires_at": session["expires_at"], "_auth_version": session["auth_version"]}

    @staticmethod
    def check_csrf(session, provided):
        if not isinstance(provided, str) or not hmac.compare_digest(session["csrf_token"], provided):
            raise HTTPException(403, "Invalid request verification token. Refresh your session.")

    def logout(self, session_id):
        self.sessions().document(session_id).update({"revoked_at": self.clock()})
