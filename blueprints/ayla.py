from flask import Blueprint, render_template, request, jsonify, redirect, url_for, abort, current_app

from core.db import query, execute, log_activity
from core.helpers import uid
from core.i18n import t, tr
from core.security import login_required, rate_limited
from demo_data.ayla_scenarios import SCENARIOS
from services.ai_service import get_ai, LiveAIError, current_mode

bp = Blueprint("ayla", __name__)


def conv_or_404(cid):
    c = query("SELECT * FROM ayla_conversations WHERE id=? AND user_id=?", (cid, uid()), one=True)
    if not c:
        abort(404)
    return c


@bp.route("/ayla")
@bp.route("/ayla/<int:cid>")
@login_required
def index(cid=None):
    convs = query("""SELECT c.*, (SELECT COUNT(*) FROM ayla_messages m WHERE m.conversation_id=c.id) AS n
                     FROM ayla_conversations c WHERE c.user_id=? ORDER BY c.id DESC LIMIT 30""", (uid(),))
    current, messages = None, []
    if cid:
        current = conv_or_404(cid)
        messages = query("SELECT * FROM ayla_messages WHERE conversation_id=? ORDER BY id", (cid,))
    scenarios = [{"id": s["id"], "icon": s["icon"], "category": tr(s["category"]), "question": tr(s["question"])}
                 for s in SCENARIOS]
    return render_template("shared/ayla.html", convs=convs, current=current, messages=messages, scenarios=scenarios)


@bp.route("/api/ayla/send", methods=["POST"])
@login_required
def send():
    d = request.get_json(silent=True) or {}
    msg = (d.get("message") or "").strip()
    if not msg:
        return jsonify(ok=False, error=t("err_message_empty")), 400
    if len(msg) > 2000:
        return jsonify(ok=False, error=t("err_message_long")), 400
    if rate_limited(f"ayla:{uid()}", current_app.config["AI_RATE_LIMIT_PER_MIN"]):
        return jsonify(ok=False, error=t("err_rate")), 429
    cid = d.get("conversation_id")
    conv = query("SELECT * FROM ayla_conversations WHERE id=? AND user_id=?", (cid, uid()), one=True) if cid else None
    if not conv:
        cid = execute("INSERT INTO ayla_conversations(user_id,title) VALUES(?,?)", (uid(), msg[:60]))
    else:
        cid = conv["id"]
    history = [dict(role=r["role"], content=r["content"]) for r in
               query("SELECT role, content FROM ayla_messages WHERE conversation_id=? ORDER BY id", (cid,))]
    try:
        result = get_ai().chat(msg, history)
    except LiveAIError as e:
        return jsonify(ok=False, error=str(e), conversation_id=cid), 502
    execute("INSERT INTO ayla_messages(conversation_id,role,content,mode) VALUES(?,?,?,?)", (cid, "user", msg, result["mode"]))
    import json
    execute("INSERT INTO ayla_messages(conversation_id,role,content,mode,meta) VALUES(?,?,?,?,?)",
            (cid, "assistant", result["reply"], result["mode"],
             json.dumps({"matched": result.get("matched"), "scenario": result.get("scenario"), "followups": result.get("followups", [])},
                        ensure_ascii=False)))
    log_activity(uid(), "ayla_message", result.get("scenario") or "")
    result["conversation_id"] = cid
    return jsonify(result)


@bp.route("/ayla/<int:cid>/delete", methods=["POST"])
@login_required
def delete(cid):
    conv_or_404(cid)
    execute("DELETE FROM ayla_messages WHERE conversation_id=?", (cid,))
    execute("DELETE FROM ayla_conversations WHERE id=?", (cid,))
    return redirect(url_for("ayla.index"))
