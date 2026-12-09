"""Authentication helpers, role-based access control, CSRF and rate limiting."""
import hmac
import secrets
import time
from functools import wraps

from flask import current_app, session, request, redirect, url_for, flash, abort, jsonify
from markupsafe import Markup

from .i18n import t

# ------------------------------------------------------------------ CSRF
CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def csrf_token():
    tok = session.get("_csrf")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["_csrf"] = tok
    return tok


def csrf_field():
    return Markup(f'<input type="hidden" name="csrf_token" value="{csrf_token()}">')


def csrf_protect():
    """Called from before_request. Rejects state-changing requests without a valid token."""
    if request.method in CSRF_SAFE_METHODS:
        return None
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
    good = session.get("_csrf", "")
    if not good or not sent or not hmac.compare_digest(sent, good):
        if request.path.startswith("/api/") or request.is_json:
            return jsonify(ok=False, error=t("err_csrf")), 400
        flash(t("err_csrf"), "error")
        return redirect(request.referrer or url_for("main.home"))
    return None


# ------------------------------------------------------------------ RBAC
def current_user_id():
    return session.get("uid")


def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not session.get("uid"):
            if request.path.startswith("/api/"):
                return jsonify(ok=False, error=t("err_login")), 401
            return redirect(url_for("auth.login", next=request.path))
        return f(*a, **k)
    return wrapper


def role_required(*roles):
    def deco(f):
        @wraps(f)
        @login_required
        def wrapper(*a, **k):
            if session.get("role") not in roles:
                if request.path.startswith("/api/"):
                    return jsonify(ok=False, error=t("err_forbidden")), 403
                flash(t("err_forbidden"), "error")
                return redirect(url_for("main.dashboard"))
            return f(*a, **k)
        return wrapper
    return deco


def forbid():
    abort(403)


# ------------------------------------------------------------------ rate limiting
def rate_limited(key, limit, window=60):
    """Return True when `key` exceeded `limit` calls during `window` seconds.
    Hits are stored in SQLite, so limits survive restarts and are shared by all server processes."""
    if current_app.config.get("TESTING") and not current_app.config.get("TEST_RATE_LIMIT"):
        return False
    from .db import get_db
    now = time.time()
    conn = get_db()
    try:
        conn.execute("DELETE FROM rate_hits WHERE ts < ?", (now - 3600,))
        n = conn.execute("SELECT COUNT(*) FROM rate_hits WHERE key=? AND ts > ?", (key, now - window)).fetchone()[0]
        if n >= limit:
            conn.commit()
            return True
        conn.execute("INSERT INTO rate_hits(key, ts) VALUES(?, ?)", (key, now))
        conn.commit()
    except Exception:  # never block a user because of a limiter problem
        return False
    return False


# ------------------------------------------------------------------ uploads
MAGIC = {
    "pdf": [b"%PDF"],
    "docx": [b"PK\x03\x04"],
    "pptx": [b"PK\x03\x04"],
}


def allowed_file(filename, allowed):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def validate_file_signature(path, ext):
    """Check the first bytes match the declared type (TXT must be decodable text)."""
    with open(path, "rb") as fh:
        head = fh.read(2048)
    if ext == "txt":
        if b"\x00" in head:
            return False
        try:
            head.decode("utf-8")
        except UnicodeDecodeError as e:
            # a multi-byte char may be cut at the 2048 boundary
            return e.start >= len(head) - 4
        return True
    return any(head.startswith(sig) for sig in MAGIC.get(ext, []))
