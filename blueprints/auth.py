import re
import secrets
import sqlite3

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from werkzeug.security import generate_password_hash, check_password_hash

from core.db import query, execute, log_activity
from core.i18n import t
from core.security import rate_limited
from core.seed import DEMO_TEACHER, DEMO_STUDENT, ADMIN_EMAIL

bp = Blueprint("auth", __name__)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _demo_accounts():
    if not current_app.config.get("SEED_DEMO_DATA"):
        return []
    return [("teacher", DEMO_TEACHER, "Demo123!"), ("student", DEMO_STUDENT, "Demo123!"), ("admin", ADMIN_EMAIL, "Admin123!")]


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80]
        email = request.form.get("email", "").strip().lower()[:120]
        pw = request.form.get("password", "")
        role = request.form.get("role", "student")
        if role not in ("teacher", "student"):
            role = "student"  # administrators are created by an administrator only
        if not name or not EMAIL.match(email):
            flash(t("err_register_fields"), "error")
        elif len(pw) < 8:
            flash(t("err_password_len"), "error")
        elif pw != request.form.get("password2", pw):
            flash(t("err_password_match"), "error")
        else:
            try:
                new_id = execute("INSERT INTO users(name,email,password,role,language,created_at) VALUES(?,?,?,?,?,CURRENT_TIMESTAMP)",
                                 (name, email, generate_password_hash(pw), role, session.get("lang", "kk")))
                log_activity(new_id, "register", role)
                flash(t("ok_registered"), "success")
                return redirect(url_for("auth.login"))
            except sqlite3.IntegrityError:
                flash(t("err_email_taken"), "error")
    return render_template("auth.html", mode="register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr or "?"
        if not current_app.config.get("TESTING") and rate_limited(f"login:{ip}", 15, 300):
            flash(t("err_too_many"), "error")
            return render_template("auth.html", mode="login", demo=_demo_accounts()), 429
        email = request.form.get("email", "").strip().lower()
        u = query("SELECT * FROM users WHERE email=?", (email,), one=True)
        if u and check_password_hash(u["password"], request.form.get("password", "")):
            if u["is_active"] == 0:
                flash(t("err_inactive"), "error")
            else:
                lang = session.get("lang")
                session.clear()  # prevent session fixation
                session.permanent = True
                session["_csrf"] = secrets.token_urlsafe(32)
                session.update(uid=u["id"], name=u["name"], role=u["role"], lang=lang or u["language"] or "kk")
                execute("UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?", (u["id"],))
                log_activity(u["id"], "login")
                nxt = request.args.get("next", "")
                if nxt.startswith("/") and not nxt.startswith("//"):
                    return redirect(nxt)
                return redirect(url_for("main.dashboard"))
        else:
            flash(t("err_login_failed"), "error")
    return render_template("auth.html", mode="login", demo=_demo_accounts())


@bp.route("/logout", methods=["POST"])
def logout():
    lang = session.get("lang")
    session.clear()
    if lang:
        session["lang"] = lang
    return redirect(url_for("main.home"))
