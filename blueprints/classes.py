from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from core.db import query, execute, scalar, log_activity, get_db
from core.helpers import uid, owned_class_or_404, new_join_code, percent
from core.i18n import t
from core.security import login_required, role_required

bp = Blueprint("classes", __name__)


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


@bp.route("/classes")
@login_required
def index():
    if session.get("role") == "student":
        rows = query("""SELECT c.*, u.name AS teacher,
                          (SELECT COUNT(*) FROM class_members x WHERE x.class_id=c.id) AS n
                        FROM class_members m JOIN classes c ON c.id=m.class_id JOIN users u ON u.id=c.teacher_id
                        WHERE m.student_id=? ORDER BY c.name""", (uid(),))
        return render_template("student/classes.html", classes=rows)
    if session.get("role") == "admin":
        return redirect(url_for("admin.classes"))
    rows = query("""SELECT c.*, (SELECT COUNT(*) FROM class_members m WHERE m.class_id=c.id) AS n,
                      (SELECT COUNT(*) FROM assignments a WHERE a.class_id=c.id) AS n_assign
                    FROM classes c WHERE c.teacher_id=? ORDER BY c.id DESC""", (uid(),))
    return render_template("teacher/classes.html", classes=rows)


@bp.route("/classes/new", methods=["POST"])
@role_required("teacher")
def create():
    name = request.form.get("name", "").strip()[:80]
    if not name:
        flash(t("err_class_name"), "error")
        return redirect(url_for("classes.index"))
    cid = execute("INSERT INTO classes(teacher_id,name,grade,subject,description,join_code) VALUES(?,?,?,?,?,?)",
                  (uid(), name, _int(request.form.get("grade")), request.form.get("subject", "")[:60],
                   request.form.get("description", "")[:300], new_join_code()))
    log_activity(uid(), "create_class", name)
    flash(t("ok_class_created"), "success")
    return redirect(url_for("classes.detail", cid=cid))


@bp.route("/classes/<int:cid>")
@role_required("teacher", "admin")
def detail(cid):
    c = owned_class_or_404(cid)
    students = query("""SELECT u.id, u.name, u.email, u.is_demo, m.joined_at,
            (SELECT COUNT(*) FROM submissions s JOIN assignments a ON a.id=s.assignment_id
               WHERE s.student_id=u.id AND a.class_id=?) AS done,
            (SELECT AVG(CASE WHEN s.teacher_score IS NOT NULL THEN s.teacher_score*100.0/COALESCE(a.max_score,100) END)
               FROM submissions s JOIN assignments a ON a.id=s.assignment_id WHERE s.student_id=u.id AND a.class_id=?) AS avg
        FROM class_members m JOIN users u ON u.id=m.student_id WHERE m.class_id=? ORDER BY u.name""", (cid, cid, cid))
    assignments = query("""SELECT a.*, (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id) AS n_sub
                           FROM assignments a WHERE a.class_id=? ORDER BY a.id DESC""", (cid,))
    n_assign = len(assignments)
    return render_template("teacher/class_detail.html", c=c, students=students, assignments=assignments, n_assign=n_assign)


@bp.route("/classes/<int:cid>/edit", methods=["POST"])
@role_required("teacher", "admin")
def edit(cid):
    owned_class_or_404(cid)
    name = request.form.get("name", "").strip()[:80]
    if not name:
        flash(t("err_class_name"), "error")
    else:
        execute("UPDATE classes SET name=?, grade=?, subject=?, description=? WHERE id=?",
                (name, _int(request.form.get("grade")), request.form.get("subject", "")[:60],
                 request.form.get("description", "")[:300], cid))
        flash(t("ok_saved"), "success")
    return redirect(url_for("classes.detail", cid=cid))


@bp.route("/classes/<int:cid>/delete", methods=["POST"])
@role_required("teacher", "admin")
def delete(cid):
    c = owned_class_or_404(cid)
    conn = get_db()
    conn.execute("DELETE FROM submissions WHERE assignment_id IN (SELECT id FROM assignments WHERE class_id=?)", (cid,))
    conn.execute("DELETE FROM quiz_attempts WHERE assignment_id IN (SELECT id FROM assignments WHERE class_id=?)", (cid,))
    conn.execute("DELETE FROM assignments WHERE class_id=?", (cid,))
    conn.execute("DELETE FROM class_members WHERE class_id=?", (cid,))
    conn.execute("DELETE FROM classes WHERE id=?", (cid,))
    conn.commit()
    log_activity(uid(), "delete_class", c["name"])
    flash(t("ok_class_deleted"), "success")
    return redirect(url_for("classes.index"))


@bp.route("/classes/<int:cid>/code", methods=["POST"])
@role_required("teacher", "admin")
def regenerate(cid):
    owned_class_or_404(cid)
    execute("UPDATE classes SET join_code=? WHERE id=?", (new_join_code(), cid))
    flash(t("ok_code"), "success")
    return redirect(url_for("classes.detail", cid=cid))


@bp.route("/classes/<int:cid>/students/add", methods=["POST"])
@role_required("teacher", "admin")
def add_student(cid):
    owned_class_or_404(cid)
    email = request.form.get("email", "").strip().lower()
    s = query("SELECT * FROM users WHERE email=? AND role='student'", (email,), one=True)
    if not s:
        flash(t("err_student_not_found"), "error")
    elif query("SELECT 1 FROM class_members WHERE class_id=? AND student_id=?", (cid, s["id"]), one=True):
        flash(t("err_already_member"), "error")
    else:
        execute("INSERT INTO class_members(class_id,student_id) VALUES(?,?)", (cid, s["id"]))
        flash(t("ok_student_added", name=s["name"]), "success")
    return redirect(url_for("classes.detail", cid=cid))


@bp.route("/classes/<int:cid>/students/<int:sid>/remove", methods=["POST"])
@role_required("teacher", "admin")
def remove_student(cid, sid):
    owned_class_or_404(cid)
    execute("DELETE FROM class_members WHERE class_id=? AND student_id=?", (cid, sid))
    flash(t("ok_student_removed"), "success")
    return redirect(url_for("classes.detail", cid=cid))


@bp.route("/classes/join", methods=["POST"])
@role_required("student")
def join():
    code = request.form.get("code", "").strip().upper()
    c = query("SELECT * FROM classes WHERE join_code=?", (code,), one=True)
    if not c:
        flash(t("err_code"), "error")
    elif query("SELECT 1 FROM class_members WHERE class_id=? AND student_id=?", (c["id"], uid()), one=True):
        flash(t("err_already_joined"), "error")
    else:
        execute("INSERT INTO class_members(class_id,student_id) VALUES(?,?)", (c["id"], uid()))
        log_activity(uid(), "join_class", c["name"])
        flash(t("ok_joined", name=c["name"]), "success")
    return redirect(url_for("classes.index"))


@bp.route("/classes/<int:cid>/leave", methods=["POST"])
@role_required("student")
def leave(cid):
    execute("DELETE FROM class_members WHERE class_id=? AND student_id=?", (cid, uid()))
    flash(t("ok_left"), "success")
    return redirect(url_for("classes.index"))
