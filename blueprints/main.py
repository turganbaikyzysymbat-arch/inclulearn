from datetime import date, timedelta

from flask import Blueprint, render_template, redirect, url_for, session, request, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash

from core.db import query, scalar, execute, log_activity
from core.helpers import uid, student_progress, percent, teacher_class_ids
from core.i18n import t, LANGUAGES
from core.security import login_required
from core.config import Config
from demo_data.ayla_scenarios import SCENARIOS

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    if session.get("uid"):
        return redirect(url_for("main.dashboard"))
    return render_template("home.html")


@bp.route("/lang/<code>")
def set_lang(code):
    if code in LANGUAGES:
        session["lang"] = code
        if session.get("uid"):
            execute("UPDATE users SET language=? WHERE id=?", (code, uid()))
    nxt = request.args.get("next") or request.referrer or url_for("main.home")
    if not nxt.startswith("/") and not nxt.startswith(request.host_url):
        nxt = url_for("main.home")
    return redirect(nxt)


@bp.route("/dashboard")
@login_required
def dashboard():
    r = session.get("role")
    if r == "admin":
        return redirect(url_for("admin.index"))
    if r == "student":
        return student_dashboard()
    return teacher_dashboard()


def teacher_dashboard():
    me = uid()
    today = date.today().isoformat()
    soon = (date.today() + timedelta(days=14)).isoformat()
    stats = {
        "students": scalar("""SELECT COUNT(DISTINCT m.student_id) FROM class_members m JOIN classes c ON c.id=m.class_id
                              WHERE c.teacher_id=?""", (me,)),
        "classes": scalar("SELECT COUNT(*) FROM classes WHERE teacher_id=?", (me,)),
        "active": scalar("SELECT COUNT(*) FROM assignments WHERE teacher_id=? AND (due_date IS NULL OR due_date>=?)", (me, today)),
        "completed": scalar("SELECT COUNT(*) FROM assignments WHERE teacher_id=? AND due_date<?", (me, today)),
        "materials": scalar("SELECT COUNT(*) FROM materials WHERE teacher_id=?", (me,)),
        "pending": scalar("""SELECT COUNT(*) FROM submissions s JOIN assignments a ON a.id=s.assignment_id
                             WHERE a.teacher_id=? AND s.status='pending'""", (me,)),
    }
    rows = query("""SELECT s.teacher_score, a.max_score FROM submissions s JOIN assignments a ON a.id=s.assignment_id
                    WHERE a.teacher_id=? AND s.teacher_score IS NOT NULL""", (me,))
    vals = [percent(r["teacher_score"], r["max_score"] or 100) for r in rows]
    vals = [v for v in vals if v is not None]
    stats["avg"] = round(sum(vals) / len(vals)) if vals else None

    activity = query("""SELECT * FROM (
          SELECT s.created_at AS at, u.name AS who, 'submitted' AS what, a.title AS item, a.id AS aid
            FROM submissions s JOIN assignments a ON a.id=s.assignment_id JOIN users u ON u.id=s.student_id
            WHERE a.teacher_id=?
          UNION ALL
          SELECT m.created_at, '', 'material', m.title, NULL FROM materials m WHERE m.teacher_id=?
          UNION ALL
          SELECT a.created_at, '', 'assigned', a.title, a.id FROM assignments a WHERE a.teacher_id=?
        ) ORDER BY at DESC LIMIT 7""", (me, me, me))
    upcoming = query("""SELECT a.*, c.name AS class_title,
                          (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id) AS n_sub,
                          (SELECT COUNT(*) FROM class_members m WHERE m.class_id=a.class_id) AS n_students
                        FROM assignments a LEFT JOIN classes c ON c.id=a.class_id
                        WHERE a.teacher_id=? AND a.due_date BETWEEN ? AND ? ORDER BY a.due_date LIMIT 5""", (me, today, soon))
    classes = query("""SELECT c.*, (SELECT COUNT(*) FROM class_members m WHERE m.class_id=c.id) AS n
                       FROM classes c WHERE c.teacher_id=? ORDER BY c.id DESC LIMIT 4""", (me,))
    has_demo = bool(query("SELECT 1 FROM classes WHERE teacher_id=? AND is_demo=1", (me,), one=True))
    return render_template("teacher/dashboard.html", stats=stats, activity=activity, upcoming=upcoming,
                           classes=classes, has_demo=has_demo)


def student_dashboard():
    me = uid()
    p = student_progress(me)
    today = date.today().isoformat()
    todays = [a for a in p["tasks"] if not a["sub_id"]][:4]
    subjects = query("""SELECT c.subject, c.name, c.grade, u.name AS teacher FROM class_members m
                        JOIN classes c ON c.id=m.class_id JOIN users u ON u.id=c.teacher_id WHERE m.student_id=?""", (me,))
    low_quiz = [a for a in p["tasks"] if a["kind"] == "quiz" and a["teacher_score"] is not None
                and (percent(a["teacher_score"], a["max_score"] or 100) or 0) < 70]
    recs = []
    for a in todays[:2]:
        recs.append({"icon": "clipboard", "text": t("rec_finish", title=a["title"]), "url": url_for("assignments.detail", aid=a["id"])})
    for a in low_quiz[:1]:
        recs.append({"icon": "refresh", "text": t("rec_review_quiz", title=a["title"]), "url": url_for("assignments.detail", aid=a["id"])})
    recs.append({"icon": "chat", "text": t("rec_ayla"), "url": url_for("ayla.index")})
    recs.append({"icon": "accessibility", "text": t("rec_access"), "url": url_for("main.settings")})
    return render_template("student/dashboard.html", p=p, todays=todays, subjects=subjects, recs=recs[:4], today=today)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    u = g.user
    if request.method == "POST":
        action = request.form.get("action")
        if action == "info":
            name = request.form.get("name", "").strip()[:80]
            if not name:
                flash(t("err_name"), "error")
            else:
                execute("UPDATE users SET name=?, school=?, bio=? WHERE id=?",
                        (name, request.form.get("school", "").strip()[:120], request.form.get("bio", "").strip()[:400], u["id"]))
                session["name"] = name
                flash(t("ok_saved"), "success")
        elif action == "password":
            cur, new = request.form.get("current", ""), request.form.get("new", "")
            if not check_password_hash(u["password"], cur):
                flash(t("err_current_password"), "error")
            elif len(new) < 8:
                flash(t("err_password_len"), "error")
            else:
                execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(new), u["id"]))
                flash(t("ok_password"), "success")
        return redirect(url_for("main.profile"))
    extra = {}
    if u["role"] == "student":
        extra["p"] = student_progress(u["id"])
    elif u["role"] == "teacher":
        extra["n_classes"] = len(teacher_class_ids(u["id"]))
        extra["n_materials"] = scalar("SELECT COUNT(*) FROM materials WHERE teacher_id=?", (u["id"],))
    return render_template("shared/profile.html", u=u, **extra)


@bp.route("/settings")
@login_required
def settings():
    return render_template("shared/settings.html")


@bp.route("/feedback", methods=["POST"])
def feedback():
    msg = request.form.get("message", "").strip()
    if not msg:
        flash(t("err_feedback_empty"), "error")
    else:
        execute("INSERT INTO feedback(name,email,category,message,status) VALUES(?,?,?,?, 'new')",
                (request.form.get("name", "").strip()[:80] or (session.get("name") or ""),
                 request.form.get("email", "").strip()[:120], request.form.get("category", "idea")[:30], msg[:2000]))
        flash(t("ok_feedback"), "success")
    return redirect(request.referrer or url_for("main.home"))


@bp.route("/health")
def health():
    from services.ai_service import mode_info
    return jsonify(status="ok", product="IncluLearn AI", version=Config.VERSION, ai_mode=mode_info()["mode"])


@bp.route("/api/mode")
def api_mode():
    from services.ai_service import mode_info
    info = mode_info()
    return jsonify(mode=info["mode"], is_demo=info["is_demo"])
