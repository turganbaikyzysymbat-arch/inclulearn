"""IncluLearn AI 5.0 — Learning Without Limits.

Run locally:   python3 app.py          (http://127.0.0.1:5000)
Other port:    PORT=5050 python3 app.py
"""
import json
import os

from flask import Flask, render_template, request, session, g, jsonify

from core.config import Config
from core import db as dbm
from core.i18n import t, tr, get_lang, LANGUAGES
from core.icons import icon
from core.security import csrf_field, csrf_token, csrf_protect
from core.seed import ensure_admin, seed_demo
from services.ai_service import mode_info


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    if os.environ.get("RENDER") or os.environ.get("BEHIND_PROXY") == "1":
        # Render/hosting proxy: trust X-Forwarded-For / -Proto (real IP + https)
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # ---- database: safe migrations (+ backup), admin account, optional demo data
    dbm.migrate(app.config["DATABASE"])
    conn = dbm.connect(app.config["DATABASE"])
    try:
        ensure_admin(conn)
        if app.config.get("SEED_DEMO_DATA"):
            seed_demo(conn)
    finally:
        conn.close()

    app.teardown_appcontext(dbm.close_db)
    app.jinja_env.filters["fromjson"] = lambda s: json.loads(s) if s else {}

    # ---- blueprints
    from blueprints import main, auth, classes, materials, studio, quizzes, assignments, analytics, ayla, admin
    for bp in (main.bp, auth.bp, classes.bp, materials.bp, studio.bp, quizzes.bp,
               assignments.bp, analytics.bp, ayla.bp, admin.bp):
        app.register_blueprint(bp)

    @app.before_request
    def before():
        session.permanent = True
        if "lang" not in session:
            session["lang"] = app.config.get("DEFAULT_LANGUAGE", "kk")
        g.user = None
        if session.get("uid"):
            u = dbm.query("SELECT * FROM users WHERE id=?", (session["uid"],), one=True)
            if not u or not (u["is_active"] if u["is_active"] is not None else 1):
                session.clear()
            else:
                g.user = u
                session["role"] = u["role"]
                session["name"] = u["name"]
        return csrf_protect()

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    @app.context_processor
    def inject():
        return dict(t=t, tr=tr, icon=icon, csrf_field=csrf_field, csrf_token=csrf_token,
                    lang=get_lang(), LANGUAGES=LANGUAGES, ai=mode_info(), version=app.config["VERSION"],
                    user=g.get("user"))

    def err(code, title_key, msg_key):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error=t(msg_key)), code
        return render_template("error.html", code=code, title=t(title_key), message=t(msg_key)), code

    app.register_error_handler(403, lambda e: err(403, "err403_t", "err_forbidden"))
    app.register_error_handler(404, lambda e: err(404, "err404_t", "err404_m"))
    app.register_error_handler(413, lambda e: err(413, "err413_t", "err_file_size"))
    app.register_error_handler(500, lambda e: err(500, "err500_t", "err500_m"))
    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    info = mode_info()
    print(f"\n  IncluLearn AI {Config.VERSION} → http://127.0.0.1:{port}")
    if info["is_demo"]:
        print("  AI: кілт жоқ / no key (AI_Kilt_Kosu.command арқылы қосыңыз)\n")
    else:
        # one tiny request at start, so a wrong key or model is visible immediately
        from services.live_ai_service import LiveAIService, LiveAIError
        with app.test_request_context():
            try:
                r = LiveAIService().test()
                print(f"  AI: ✓ ЖҰМЫС ІСТЕЙДІ / OK — {r['provider']} · {r['model']} · {r['ms']} ms\n")
            except LiveAIError as e:
                print(f"  AI: ✗ ҚАТЕ / ERROR — {e}\n")
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=port, debug=debug)
