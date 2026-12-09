import re
import sqlite3

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, jsonify
from werkzeug.security import generate_password_hash

from core.db import query, scalar, execute, get_db, log_activity
from core.helpers import uid
from core.i18n import t
from core.security import role_required
from core.seed import remove_demo_data, seed_demo

bp = Blueprint("admin", __name__, url_prefix="/admin")
ROLES = ("teacher", "student", "admin")


@bp.route("/")
@role_required("admin")
def index():
    stats = {
        "users": scalar("SELECT COUNT(*) FROM users"),
        "teachers": scalar("SELECT COUNT(*) FROM users WHERE role='teacher'"),
        "students": scalar("SELECT COUNT(*) FROM users WHERE role='student'"),
        "classes": scalar("SELECT COUNT(*) FROM classes"),
        "materials": scalar("SELECT COUNT(*) FROM materials"),
        "assignments": scalar("SELECT COUNT(*) FROM assignments"),
        "feedback_new": scalar("SELECT COUNT(*) FROM feedback WHERE COALESCE(status,'new')='new'"),
        "active_7d": scalar("SELECT COUNT(DISTINCT user_id) FROM activity_log WHERE created_at >= datetime('now','-7 day')"),
    }
    recent_users = query("SELECT * FROM users ORDER BY id DESC LIMIT 6")
    activity = query("""SELECT l.*, u.name, u.role FROM activity_log l LEFT JOIN users u ON u.id=l.user_id
                        ORDER BY l.created_at DESC LIMIT 10""")
    has_demo = bool(scalar("SELECT COUNT(*) FROM users WHERE is_demo=1"))
    return render_template("admin/dashboard.html", stats=stats, recent_users=recent_users, activity=activity, has_demo=has_demo)


@bp.route("/users")
@role_required("admin")
def users():
    role = request.args.get("role", "")
    q = request.args.get("q", "").strip()
    sql, args = "SELECT * FROM users WHERE 1=1", []
    if role in ROLES:
        sql += " AND role=?"
        args.append(role)
    if q:
        sql += " AND (name LIKE ? OR email LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    rows = query(sql + " ORDER BY id DESC", args)
    return render_template("admin/users.html", users=rows, role=role, q=q)


@bp.route("/users/create", methods=["POST"])
@role_required("admin")
def create_user():
    f = request.form
    name, email, pw, role = f.get("name", "").strip(), f.get("email", "").strip().lower(), f.get("password", ""), f.get("role")
    if not name or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) or len(pw) < 8 or role not in ROLES:
        flash(t("err_register_fields") + " " + t("err_password_len"), "error")
    else:
        try:
            execute("INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP)",
                    (name[:80], email[:120], generate_password_hash(pw), role))
            flash(t("ok_user_created"), "success")
        except sqlite3.IntegrityError:
            flash(t("err_email_taken"), "error")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    role = request.form.get("role")
    if role not in ROLES:
        abort(400)
    if user_id == uid() and role != "admin":
        flash(t("err_self_role"), "error")
    else:
        execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
        log_activity(uid(), "change_role", f"{user_id}->{role}")
        flash(t("ok_role"), "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle(user_id):
    if user_id == uid():
        flash(t("err_self_disable"), "error")
    else:
        execute("UPDATE users SET is_active = CASE WHEN COALESCE(is_active,1)=1 THEN 0 ELSE 1 END WHERE id=?", (user_id,))
        flash(t("ok_saved"), "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/users/<int:user_id>/password", methods=["POST"])
@role_required("admin")
def reset_password(user_id):
    pw = request.form.get("password", "")
    if len(pw) < 8:
        flash(t("err_password_len"), "error")
    else:
        execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(pw), user_id))
        flash(t("ok_password"), "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@role_required("admin")
def delete_user(user_id):
    if user_id == uid():
        flash(t("err_self_delete"), "error")
        return redirect(url_for("admin.users"))
    u = query("SELECT * FROM users WHERE id=?", (user_id,), one=True)
    if not u:
        abort(404)
    owns = scalar("SELECT COUNT(*) FROM classes WHERE teacher_id=?", (user_id,)) + scalar("SELECT COUNT(*) FROM materials WHERE teacher_id=?", (user_id,))
    if owns:
        flash(t("err_user_has_content"), "error")
        return redirect(url_for("admin.users"))
    conn = get_db()
    conn.execute("DELETE FROM class_members WHERE student_id=?", (user_id,))
    conn.execute("DELETE FROM submissions WHERE student_id=?", (user_id,))
    conn.execute("DELETE FROM quiz_attempts WHERE student_id=?", (user_id,))
    conn.execute("DELETE FROM ayla_messages WHERE conversation_id IN (SELECT id FROM ayla_conversations WHERE user_id=?)", (user_id,))
    conn.execute("DELETE FROM ayla_conversations WHERE user_id=?", (user_id,))
    conn.execute("DELETE FROM lesson_plans WHERE teacher_id=?", (user_id,))
    conn.execute("DELETE FROM quiz_questions WHERE quiz_id IN (SELECT id FROM quizzes WHERE teacher_id=?)", (user_id,))
    conn.execute("DELETE FROM quizzes WHERE teacher_id=?", (user_id,))
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    flash(t("ok_deleted"), "success")
    return redirect(url_for("admin.users"))


@bp.route("/classes")
@role_required("admin")
def classes():
    rows = query("""SELECT c.*, u.name AS teacher, (SELECT COUNT(*) FROM class_members m WHERE m.class_id=c.id) AS n,
                      (SELECT COUNT(*) FROM assignments a WHERE a.class_id=c.id) AS n_assign
                    FROM classes c JOIN users u ON u.id=c.teacher_id ORDER BY c.id DESC""")
    return render_template("admin/classes.html", classes=rows)


@bp.route("/feedback")
@role_required("admin")
def feedback():
    status = request.args.get("status", "")
    sql, args = "SELECT * FROM feedback", []
    if status in ("new", "resolved"):
        sql += " WHERE COALESCE(status,'new')=?"
        args.append(status)
    return render_template("admin/feedback.html", items=query(sql + " ORDER BY id DESC", args), status=status)


@bp.route("/feedback/<int:fid>/status", methods=["POST"])
@role_required("admin")
def feedback_status(fid):
    st = request.form.get("status")
    if st in ("new", "resolved"):
        execute("UPDATE feedback SET status=? WHERE id=?", (st, fid))
        flash(t("ok_saved"), "success")
    return redirect(request.referrer or url_for("admin.feedback"))


@bp.route("/feedback/<int:fid>/delete", methods=["POST"])
@role_required("admin")
def feedback_delete(fid):
    execute("DELETE FROM feedback WHERE id=?", (fid,))
    flash(t("ok_deleted"), "success")
    return redirect(url_for("admin.feedback"))


@bp.route("/demo-data", methods=["POST"])
@role_required("admin")
def demo_data():
    conn = get_db()
    if request.form.get("action") == "remove":
        n = remove_demo_data(conn)
        flash(t("ok_demo_removed", n=n), "success")
    else:
        if seed_demo(conn):
            flash(t("ok_demo_added"), "success")
        else:
            flash(t("err_demo_exists"), "error")
    return redirect(url_for("admin.index"))


@bp.route("/ai-test", methods=["POST"])
@role_required("admin", "teacher")
def ai_test():
    """Send one tiny request to the configured AI provider and report the result."""
    from services.ai_service import current_mode, LiveAIService, LiveAIError, ACTIVE
    if current_mode() != "live":
        return jsonify(ok=False, error=t("ai_test_demo"))
    try:
        return jsonify(LiveAIService(ACTIVE).test())
    except LiveAIError as e:
        return jsonify(ok=False, error=str(e))
