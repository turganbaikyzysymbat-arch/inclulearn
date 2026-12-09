import json

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, jsonify, session, current_app

from core.db import query, execute, get_db, log_activity
from core.helpers import uid
from core.i18n import t
from core.security import role_required, rate_limited
from demo_data.quizzes import SUBJECTS, QUIZZES
from services.ai_service import get_ai, LiveAIError
from services.quiz_service import options_of

bp = Blueprint("quizzes", __name__)


def quiz_or_404(qid):
    q = query("SELECT * FROM quizzes WHERE id=?", (qid,), one=True)
    if not q:
        abort(404)
    if session.get("role") != "admin" and q["teacher_id"] != uid():
        abort(403)
    return q


@bp.route("/quizzes")
@role_required("teacher", "admin")
def index():
    rows = query("""SELECT q.*, (SELECT COUNT(*) FROM quiz_questions x WHERE x.quiz_id=q.id) AS n,
                      (SELECT COUNT(*) FROM quiz_attempts a WHERE a.quiz_id=q.id) AS n_att,
                      (SELECT AVG(percent) FROM quiz_attempts a WHERE a.quiz_id=q.id) AS avg
                    FROM quizzes q WHERE q.teacher_id=? ORDER BY q.id DESC""", (uid(),))
    return render_template("teacher/quizzes.html", quizzes=rows, subjects=SUBJECTS)


@bp.route("/quizzes/generator")
@role_required("teacher", "admin")
def generator():
    bank = [{"key": q["key"], "title": q["title"], "subject": q["subject"], "grade": q["grade"], "topic": q["topic"],
             "difficulty": q["difficulty"], "n": len(q["questions"])} for q in QUIZZES]
    return render_template("teacher/quiz_generator.html", subjects=SUBJECTS, bank=bank)


@bp.route("/api/quiz/generate", methods=["POST"])
@role_required("teacher", "admin")
def api_generate():
    d = request.get_json(silent=True) or {}
    if d.get("subject") not in SUBJECTS:
        return jsonify(ok=False, error=t("err_subject")), 400
    try:
        count = max(1, min(15, int(d.get("count", 5))))
    except (TypeError, ValueError):
        count = 5
    settings = {"subject": d["subject"], "topic": str(d.get("topic", ""))[:120], "grade": d.get("grade") or None,
                "difficulty": d.get("difficulty") if d.get("difficulty") in ("easy", "medium", "hard") else "medium",
                "count": count, "qtype": d.get("qtype") if d.get("qtype") in ("mixed", "mc", "tf", "short") else "mixed"}
    if rate_limited(f"ai:{uid()}", current_app.config["AI_RATE_LIMIT_PER_MIN"]):
        return jsonify(ok=False, error=t("err_rate")), 429
    try:
        quiz = get_ai(force_demo=bool(d.get("force_demo"))).quiz(settings)
    except LiveAIError as e:
        return jsonify(ok=False, error=str(e), live_error=True), 502
    return jsonify(quiz)


@bp.route("/api/quiz/save", methods=["POST"])
@role_required("teacher", "admin")
def api_save():
    d = request.get_json(silent=True) or {}
    qs = [q for q in d.get("questions", []) if q.get("q") and q.get("answer") and q.get("type") in ("mc", "tf", "short")]
    if not qs:
        return jsonify(ok=False, error=t("err_quiz_empty")), 400
    conn = get_db()
    qid = conn.execute("INSERT INTO quizzes(teacher_id,title,subject,grade,topic,difficulty,source,demo_key) VALUES(?,?,?,?,?,?,?,?)",
                       (uid(), (d.get("title") or "Quiz")[:120], d.get("subject"), d.get("grade") or None,
                        (d.get("topic") or "")[:120], d.get("difficulty") or "medium", d.get("mode", "demo"), d.get("demo_key"))).lastrowid
    for i, q in enumerate(qs):
        opts = q.get("options") or []
        if q["type"] == "tf":
            opts = ["True", "False"]
        conn.execute("INSERT INTO quiz_questions(quiz_id,position,qtype,question,options,answer,explanation) VALUES(?,?,?,?,?,?,?)",
                     (qid, i, q["type"], q["q"][:500], json.dumps(opts[:6], ensure_ascii=False), str(q["answer"])[:300],
                      (q.get("explanation") or "")[:600]))
    conn.commit()
    log_activity(uid(), "create_quiz", d.get("title") or "")
    return jsonify(ok=True, quiz_id=qid, url=url_for("quizzes.detail", qid=qid), message=t("ok_quiz_saved"))


@bp.route("/quizzes/<int:qid>")
@role_required("teacher", "admin")
def detail(qid):
    q = quiz_or_404(qid)
    questions = query("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position, id", (qid,))
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (uid(),))
    assigned = query("""SELECT a.*, c.name AS class_title FROM assignments a LEFT JOIN classes c ON c.id=a.class_id
                        WHERE a.quiz_id=? ORDER BY a.id DESC""", (qid,))
    return render_template("teacher/quiz_detail.html", q=q, questions=questions, classes=classes, assigned=assigned,
                           subjects=SUBJECTS, options_of=options_of)


@bp.route("/quizzes/<int:qid>/questions/<int:qq>", methods=["POST"])
@role_required("teacher", "admin")
def edit_question(qid, qq):
    quiz_or_404(qid)
    item = query("SELECT * FROM quiz_questions WHERE id=? AND quiz_id=?", (qq, qid), one=True)
    if not item:
        abort(404)
    text = request.form.get("question", "").strip()
    answer = request.form.get("answer", "").strip()
    opts = [o.strip() for o in request.form.getlist("options") if o.strip()]
    if item["qtype"] == "tf":
        opts = ["True", "False"]
        answer = answer.lower() if answer.lower() in ("true", "false") else item["answer"]
    if item["qtype"] == "mc" and answer not in opts:
        flash(t("err_answer_in_options"), "error")
        return redirect(url_for("quizzes.detail", qid=qid) + f"#q{qq}")
    if not text or not answer:
        flash(t("err_question_fields"), "error")
    else:
        execute("UPDATE quiz_questions SET question=?, options=?, answer=?, explanation=? WHERE id=?",
                (text[:500], json.dumps(opts, ensure_ascii=False), answer[:300], request.form.get("explanation", "")[:600], qq))
        flash(t("ok_saved"), "success")
    return redirect(url_for("quizzes.detail", qid=qid) + f"#q{qq}")


@bp.route("/quizzes/<int:qid>/questions/<int:qq>/delete", methods=["POST"])
@role_required("teacher", "admin")
def delete_question(qid, qq):
    quiz_or_404(qid)
    execute("DELETE FROM quiz_questions WHERE id=? AND quiz_id=?", (qq, qid))
    flash(t("ok_deleted"), "success")
    return redirect(url_for("quizzes.detail", qid=qid))


@bp.route("/quizzes/<int:qid>/questions/add", methods=["POST"])
@role_required("teacher", "admin")
def add_question(qid):
    quiz_or_404(qid)
    qtype = request.form.get("qtype", "mc")
    text = request.form.get("question", "").strip()
    answer = request.form.get("answer", "").strip()
    opts = [o.strip() for o in request.form.get("options", "").split("\n") if o.strip()]
    if qtype == "tf":
        opts, answer = ["True", "False"], ("true" if answer.lower() in ("true", "t", "1", "yes", "иә", "да") else "false")
    if qtype not in ("mc", "tf", "short") or not text or not answer or (qtype == "mc" and (len(opts) < 2 or answer not in opts)):
        flash(t("err_question_fields"), "error")
    else:
        pos = (query("SELECT MAX(position) m FROM quiz_questions WHERE quiz_id=?", (qid,), one=True)["m"] or 0) + 1
        execute("INSERT INTO quiz_questions(quiz_id,position,qtype,question,options,answer,explanation) VALUES(?,?,?,?,?,?,?)",
                (qid, pos, qtype, text[:500], json.dumps(opts, ensure_ascii=False), answer[:300], request.form.get("explanation", "")[:600]))
        flash(t("ok_question_added"), "success")
    return redirect(url_for("quizzes.detail", qid=qid))


@bp.route("/quizzes/<int:qid>/edit", methods=["POST"])
@role_required("teacher", "admin")
def edit(qid):
    quiz_or_404(qid)
    title = request.form.get("title", "").strip()[:120]
    if title:
        execute("UPDATE quizzes SET title=?, topic=? WHERE id=?", (title, request.form.get("topic", "")[:120], qid))
        flash(t("ok_saved"), "success")
    return redirect(url_for("quizzes.detail", qid=qid))


@bp.route("/quizzes/<int:qid>/delete", methods=["POST"])
@role_required("teacher", "admin")
def delete(qid):
    quiz_or_404(qid)
    conn = get_db()
    conn.execute("DELETE FROM submissions WHERE assignment_id IN (SELECT id FROM assignments WHERE quiz_id=?)", (qid,))
    conn.execute("DELETE FROM assignments WHERE quiz_id=?", (qid,))
    conn.execute("DELETE FROM quiz_attempts WHERE quiz_id=?", (qid,))
    conn.execute("DELETE FROM quiz_questions WHERE quiz_id=?", (qid,))
    conn.execute("DELETE FROM quizzes WHERE id=?", (qid,))
    conn.commit()
    flash(t("ok_deleted"), "success")
    return redirect(url_for("quizzes.index"))


@bp.route("/quizzes/<int:qid>/assign", methods=["POST"])
@role_required("teacher", "admin")
def assign(qid):
    q = quiz_or_404(qid)
    c = query("SELECT * FROM classes WHERE id=? AND teacher_id=?", (request.form.get("class_id", type=int), uid()), one=True)
    if not c:
        flash(t("err_choose_class"), "error")
        return redirect(url_for("quizzes.detail", qid=qid))
    if not query("SELECT 1 FROM quiz_questions WHERE quiz_id=?", (qid,), one=True):
        flash(t("err_quiz_empty"), "error")
        return redirect(url_for("quizzes.detail", qid=qid))
    aid = execute("""INSERT INTO assignments(teacher_id,class_name,title,instructions,kind,class_id,quiz_id,due_date,max_score)
                     VALUES(?,?,?,?, 'quiz',?,?,?,100)""",
                  (uid(), c["name"], request.form.get("title", "").strip()[:120] or q["title"],
                   request.form.get("instructions", "")[:1000], c["id"], qid, request.form.get("due_date") or None))
    log_activity(uid(), "assign", q["title"])
    flash(t("ok_assigned"), "success")
    return redirect(url_for("assignments.detail", aid=aid))


@bp.route("/quizzes/<int:qid>/results")
@role_required("teacher", "admin")
def results(qid):
    q = quiz_or_404(qid)
    attempts = query("""SELECT a.*, u.name, u.is_demo FROM quiz_attempts a JOIN users u ON u.id=a.student_id
                        WHERE a.quiz_id=? ORDER BY a.created_at DESC""", (qid,))
    questions = query("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position, id", (qid,))
    per_q = []
    for item in questions:
        right = total = 0
        for at in attempts:
            ans = json.loads(at["answers"] or "{}")
            if str(item["id"]) in ans:
                total += 1
                from services.quiz_service import check_answer
                right += 1 if check_answer(item, ans[str(item["id"])]) else 0
        per_q.append({"q": item, "right": right, "total": total, "pct": round(right * 100 / total) if total else None})
    return render_template("teacher/quiz_results.html", q=q, attempts=attempts, per_q=per_q)
