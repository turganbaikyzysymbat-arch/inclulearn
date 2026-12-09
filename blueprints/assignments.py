import json
from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session

from core.db import query, execute, get_db, log_activity
from core.helpers import uid, assignment_or_404, student_assignments, percent, student_progress
from core.i18n import t
from core.security import login_required, role_required
from services.quiz_service import check_answer, options_of

bp = Blueprint("assignments", __name__)


@bp.route("/assignments")
@login_required
def index():
    if session.get("role") == "student":
        tasks = student_assignments(uid())
        tab = request.args.get("tab", "active")
        return render_template("student/assignments.html", tasks=tasks, tab=tab, today=date.today().isoformat())
    if session.get("role") == "admin":
        rows = query("""SELECT a.*, c.name AS class_title, u.name AS teacher_name,
                          (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id) AS n_sub
                        FROM assignments a LEFT JOIN classes c ON c.id=a.class_id LEFT JOIN users u ON u.id=a.teacher_id
                        ORDER BY a.id DESC""")
        return render_template("teacher/assignments.html", rows=rows, classes=[], cls=None, today=date.today().isoformat())
    cls = request.args.get("class", type=int)
    sql = """SELECT a.*, c.name AS class_title,
               (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id) AS n_sub,
               (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id AND s.status='pending') AS n_pending,
               (SELECT COUNT(*) FROM class_members m WHERE m.class_id=a.class_id) AS n_students
             FROM assignments a LEFT JOIN classes c ON c.id=a.class_id WHERE a.teacher_id=?"""
    args = [uid()]
    if cls:
        sql += " AND a.class_id=?"
        args.append(cls)
    rows = query(sql + " ORDER BY a.id DESC", args)
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (uid(),))
    return render_template("teacher/assignments.html", rows=rows, classes=classes, cls=cls, today=date.today().isoformat())


@bp.route("/assignments/new", methods=["GET", "POST"])
@role_required("teacher")
def new():
    me = uid()
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (me,))
    if request.method == "POST":
        f = request.form
        kind = f.get("kind", "homework")
        c = query("SELECT * FROM classes WHERE id=? AND teacher_id=?", (f.get("class_id", type=int), me), one=True)
        title = f.get("title", "").strip()[:120]
        mid = f.get("material_id", type=int) if kind == "material" else None
        qid = f.get("quiz_id", type=int) if kind == "quiz" else None
        sid = f.get("student_id", type=int) or None
        error = None
        if kind not in ("material", "quiz", "homework"):
            error = t("err_kind")
        elif not c:
            error = t("err_choose_class")
        elif not title:
            error = t("err_title")
        elif kind == "material" and not query("SELECT 1 FROM materials WHERE id=? AND teacher_id=?", (mid, me), one=True):
            error = t("err_choose_material")
        elif kind == "quiz" and not query("SELECT 1 FROM quizzes WHERE id=? AND teacher_id=?", (qid, me), one=True):
            error = t("err_choose_quiz")
        elif sid and not query("SELECT 1 FROM class_members WHERE class_id=? AND student_id=?", (c["id"], sid), one=True):
            error = t("err_student_not_in_class")
        if error:
            flash(error, "error")
        else:
            max_score = max(1, min(1000, f.get("max_score", type=int) or 100))
            aid = execute("""INSERT INTO assignments(material_id,teacher_id,class_name,criteria,title,instructions,kind,class_id,
                             student_id,quiz_id,due_date,max_score) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (mid, me, c["name"], f.get("criteria", "")[:1000], title, f.get("instructions", "")[:3000], kind,
                           c["id"], sid, qid, f.get("due_date") or None, max_score))
            log_activity(me, "assign", title)
            flash(t("ok_assigned"), "success")
            return redirect(url_for("assignments.detail", aid=aid))
    materials = query("SELECT id, title, kind FROM materials WHERE teacher_id=? ORDER BY id DESC", (me,))
    quizzes = query("SELECT id, title FROM quizzes WHERE teacher_id=? ORDER BY id DESC", (me,))
    members = query("""SELECT m.class_id, u.id, u.name FROM class_members m JOIN users u ON u.id=m.student_id
                       JOIN classes c ON c.id=m.class_id WHERE c.teacher_id=? ORDER BY u.name""", (me,))
    return render_template("teacher/assignment_new.html", classes=classes, materials=materials, quizzes=quizzes,
                           members=[dict(r) for r in members], pre_material=request.args.get("material", type=int),
                           pre_quiz=request.args.get("quiz", type=int), pre_class=request.args.get("class", type=int))


@bp.route("/assignments/<int:aid>")
@login_required
def detail(aid):
    a = assignment_or_404(aid)
    material = query("SELECT * FROM materials WHERE id=?", (a["material_id"],), one=True) if a["material_id"] else None
    quiz = query("SELECT * FROM quizzes WHERE id=?", (a["quiz_id"],), one=True) if a["quiz_id"] else None
    if session.get("role") == "student":
        log_activity(uid(), "view_assignment", a["title"] or "")
        sub = query("SELECT * FROM submissions WHERE assignment_id=? AND student_id=?", (aid, uid()), one=True)
        attempt = query("SELECT * FROM quiz_attempts WHERE assignment_id=? AND student_id=? ORDER BY id DESC",
                        (aid, uid()), one=True) if quiz else None
        return render_template("student/assignment.html", a=a, material=material, quiz=quiz, sub=sub, attempt=attempt,
                               today=date.today().isoformat())
    subs = query("""SELECT s.*, u.name AS student, u.is_demo FROM submissions s JOIN users u ON u.id=s.student_id
                    WHERE s.assignment_id=? ORDER BY CASE s.status WHEN 'pending' THEN 0 ELSE 1 END, s.created_at DESC""", (aid,))
    missing = query("""SELECT u.id, u.name FROM class_members m JOIN users u ON u.id=m.student_id
                       WHERE m.class_id=? AND (? IS NULL OR u.id=?)
                       AND u.id NOT IN (SELECT student_id FROM submissions WHERE assignment_id=?) ORDER BY u.name""",
                    (a["class_id"], a["student_id"], a["student_id"], aid)) if a["class_id"] else []
    target = query("SELECT name FROM users WHERE id=?", (a["student_id"],), one=True) if a["student_id"] else None
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (a["teacher_id"],)) if not a["class_id"] else []
    return render_template("teacher/assignment_detail.html", a=a, material=material, quiz=quiz, subs=subs,
                           missing=missing, target=target, percent=percent, classes=classes)


@bp.route("/assignments/<int:aid>/submit", methods=["POST"])
@role_required("student")
def submit(aid):
    a = assignment_or_404(aid)
    if a["kind"] == "quiz":
        return redirect(url_for("assignments.take_quiz", aid=aid))
    answer = request.form.get("answer", "").strip()
    if not answer:
        flash(t("err_answer_empty"), "error")
        return redirect(url_for("assignments.detail", aid=aid))
    sub = query("SELECT * FROM submissions WHERE assignment_id=? AND student_id=?", (aid, uid()), one=True)
    if sub and sub["status"] == "reviewed":
        flash(t("err_already_reviewed"), "error")
    elif sub:
        execute("UPDATE submissions SET answer=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (answer[:10000], sub["id"]))
        flash(t("ok_submission_updated"), "success")
    else:
        execute("""INSERT INTO submissions(assignment_id,student_id,answer,status,created_at,updated_at)
                   VALUES(?,?,?, 'pending', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""", (aid, uid(), answer[:10000]))
        log_activity(uid(), "submission", a["title"] or "")
        flash(t("ok_submitted"), "success")
    return redirect(url_for("assignments.detail", aid=aid))


@bp.route("/assignments/<int:aid>/delete", methods=["POST"])
@role_required("teacher", "admin")
def delete(aid):
    a = assignment_or_404(aid)
    conn = get_db()
    conn.execute("DELETE FROM submissions WHERE assignment_id=?", (aid,))
    conn.execute("DELETE FROM quiz_attempts WHERE assignment_id=?", (aid,))
    conn.execute("DELETE FROM assignments WHERE id=?", (aid,))
    conn.commit()
    flash(t("ok_deleted"), "success")
    return redirect(url_for("assignments.index"))


@bp.route("/submissions/<int:sid>/review", methods=["POST"])
@role_required("teacher", "admin")
def review(sid):
    s = query("""SELECT s.*, a.teacher_id, a.max_score, a.id AS aid FROM submissions s
                 JOIN assignments a ON a.id=s.assignment_id WHERE s.id=?""", (sid,), one=True)
    if not s:
        abort(404)
    if session.get("role") != "admin" and s["teacher_id"] != uid():
        abort(403)
    try:
        score = float(request.form.get("score", ""))
    except ValueError:
        flash(t("err_score"), "error")
        return redirect(request.referrer or url_for("assignments.detail", aid=s["aid"]))
    max_score = s["max_score"] or 100
    if not 0 <= score <= max_score:
        flash(t("err_score_range", max=max_score), "error")
        return redirect(request.referrer or url_for("assignments.detail", aid=s["aid"]))
    execute("""UPDATE submissions SET teacher_score=?, teacher_feedback=?, status='reviewed', reviewed_at=CURRENT_TIMESTAMP
               WHERE id=?""", (score, request.form.get("feedback", "")[:3000], sid))
    flash(t("ok_reviewed"), "success")
    return redirect(request.referrer or url_for("assignments.detail", aid=s["aid"]))


@bp.route("/assessment")
@role_required("teacher", "admin")
def assessment():
    me = uid()
    pending = query("""SELECT s.*, u.name AS student, a.title, a.max_score, a.kind, a.criteria, c.name AS class_title
                       FROM submissions s JOIN assignments a ON a.id=s.assignment_id JOIN users u ON u.id=s.student_id
                       LEFT JOIN classes c ON c.id=a.class_id
                       WHERE a.teacher_id=? AND s.status='pending' ORDER BY s.created_at""", (me,))
    reviewed = query("""SELECT s.*, u.name AS student, a.title, a.max_score, c.name AS class_title
                        FROM submissions s JOIN assignments a ON a.id=s.assignment_id JOIN users u ON u.id=s.student_id
                        LEFT JOIN classes c ON c.id=a.class_id
                        WHERE a.teacher_id=? AND s.status IN ('reviewed','auto') ORDER BY COALESCE(s.reviewed_at, s.created_at) DESC
                        LIMIT 30""", (me,))
    return render_template("teacher/assessment.html", pending=pending, reviewed=reviewed, percent=percent)


@bp.route("/grades")
@role_required("student")
def grades():
    p = student_progress(uid())
    graded = [a for a in p["tasks"] if a["sub_id"]]
    return render_template("student/grades.html", p=p, graded=graded, percent=percent)


# ------------------------------------------------------------------ quizzes for students
@bp.route("/assignments/<int:aid>/quiz", methods=["GET", "POST"])
@role_required("student")
def take_quiz(aid):
    a = assignment_or_404(aid)
    if a["kind"] != "quiz" or not a["quiz_id"]:
        abort(404)
    quiz = query("SELECT * FROM quizzes WHERE id=?", (a["quiz_id"],), one=True)
    questions = query("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position, id", (a["quiz_id"],))
    if request.method == "POST":
        answers = {str(q["id"]): request.form.get(f"q{q['id']}", "").strip()[:300] for q in questions}
        correct = sum(1 for q in questions if check_answer(q, answers[str(q["id"])]))
        total = len(questions)
        pct = round(correct * 100 / total, 1) if total else 0
        conn = get_db()
        att = conn.execute("INSERT INTO quiz_attempts(quiz_id,assignment_id,student_id,score,total,percent,answers) VALUES(?,?,?,?,?,?,?)",
                           (quiz["id"], aid, uid(), correct, total, pct, json.dumps(answers, ensure_ascii=False))).lastrowid
        score = round(pct * (a["max_score"] or 100) / 100, 1)
        sub = conn.execute("SELECT * FROM submissions WHERE assignment_id=? AND student_id=?", (aid, uid())).fetchone()
        if sub and sub["status"] == "reviewed":
            pass  # teacher already finalised the grade; keep it
        elif sub:
            conn.execute("UPDATE submissions SET answer=?, teacher_score=?, status='auto', updated_at=CURRENT_TIMESTAMP WHERE id=?",
                         (f"Quiz: {correct}/{total}", score, sub["id"]))
        else:
            conn.execute("""INSERT INTO submissions(assignment_id,student_id,answer,teacher_score,status,created_at,updated_at)
                            VALUES(?,?,?,?, 'auto', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""", (aid, uid(), f"Quiz: {correct}/{total}", score))
        conn.commit()
        log_activity(uid(), "quiz_attempt", f"{quiz['title']} {correct}/{total}")
        return redirect(url_for("assignments.quiz_result", aid=aid, att=att))
    return render_template("student/quiz_take.html", a=a, quiz=quiz, questions=questions, options_of=options_of)


@bp.route("/assignments/<int:aid>/quiz/result/<int:att>")
@role_required("student")
def quiz_result(aid, att):
    a = assignment_or_404(aid)
    attempt = query("SELECT * FROM quiz_attempts WHERE id=? AND student_id=? AND assignment_id=?", (att, uid(), aid), one=True)
    if not attempt:
        abort(404)
    quiz = query("SELECT * FROM quizzes WHERE id=?", (attempt["quiz_id"],), one=True)
    questions = query("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position, id", (attempt["quiz_id"],))
    answers = json.loads(attempt["answers"] or "{}")
    rows = [{"q": q, "given": answers.get(str(q["id"]), ""), "ok": check_answer(q, answers.get(str(q["id"]), ""))} for q in questions]
    return render_template("student/quiz_result.html", a=a, quiz=quiz, attempt=attempt, rows=rows)


@bp.route("/assignments/<int:aid>/attach-class", methods=["POST"])
@role_required("teacher", "admin")
def attach_class(aid):
    """Old 4.1 assignments have no class; the teacher can attach one so students see them."""
    a = assignment_or_404(aid)
    c = query("SELECT * FROM classes WHERE id=? AND teacher_id=?", (request.form.get("class_id", type=int), a["teacher_id"]), one=True)
    if not c:
        flash(t("err_choose_class"), "error")
    else:
        execute("UPDATE assignments SET class_id=?, class_name=?, title=COALESCE(title, ?) WHERE id=?",
                (c["id"], c["name"], t("untitled"), aid))
        flash(t("ok_assigned"), "success")
    return redirect(url_for("assignments.detail", aid=aid))
