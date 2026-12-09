from datetime import date, timedelta

from flask import Blueprint, render_template, request, session, redirect, url_for

from core.db import query, scalar
from core.helpers import uid, student_progress, percent
from core.security import login_required

bp = Blueprint("analytics", __name__)


def last_days(n=14):
    return [(date.today() - timedelta(days=i)).isoformat() for i in range(n - 1, -1, -1)]


@bp.route("/analytics")
@login_required
def index():
    r = session.get("role")
    if r == "student":
        return student()
    if r == "admin":
        return admin()
    return teacher()


def teacher():
    me = uid()
    cls = request.args.get("class", type=int)
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (me,))
    class_ids = [c["id"] for c in classes if not cls or c["id"] == cls]
    marks = ",".join("?" * len(class_ids)) or "NULL"

    class_stats = []
    for c in classes:
        if cls and c["id"] != cls:
            continue
        n_st = scalar("SELECT COUNT(*) FROM class_members WHERE class_id=?", (c["id"],))
        assigns = query("SELECT id, student_id FROM assignments WHERE class_id=?", (c["id"],))
        expected = sum(1 if a["student_id"] else n_st for a in assigns)
        n_sub = scalar("SELECT COUNT(*) FROM submissions s JOIN assignments a ON a.id=s.assignment_id WHERE a.class_id=?", (c["id"],))
        avg = scalar("""SELECT AVG(s.teacher_score*100.0/COALESCE(a.max_score,100)) FROM submissions s
                        JOIN assignments a ON a.id=s.assignment_id WHERE a.class_id=? AND s.teacher_score IS NOT NULL""", (c["id"],))
        class_stats.append({"c": c, "students": n_st, "assignments": len(assigns),
                            "completion": round(n_sub * 100 / expected) if expected else 0,
                            "avg": round(avg) if avg is not None else None})

    assignment_stats = query(f"""SELECT a.id, a.title, a.kind, a.max_score, c.name AS class_title,
            (SELECT COUNT(*) FROM submissions s WHERE s.assignment_id=a.id) AS n_sub,
            CASE WHEN a.student_id IS NOT NULL THEN 1 ELSE (SELECT COUNT(*) FROM class_members m WHERE m.class_id=a.class_id) END AS n_exp,
            (SELECT AVG(s.teacher_score*100.0/COALESCE(a.max_score,100)) FROM submissions s WHERE s.assignment_id=a.id AND s.teacher_score IS NOT NULL) AS avg
        FROM assignments a JOIN classes c ON c.id=a.class_id WHERE a.class_id IN ({marks}) ORDER BY a.id DESC LIMIT 12""", class_ids)

    quiz_stats = query(f"""SELECT q.id, q.title, COUNT(t.id) AS n, AVG(t.percent) AS avg, MAX(t.percent) AS best, MIN(t.percent) AS worst
        FROM quizzes q JOIN quiz_attempts t ON t.quiz_id=q.id JOIN assignments a ON a.id=t.assignment_id
        WHERE q.teacher_id=? AND a.class_id IN ({marks}) GROUP BY q.id ORDER BY q.id DESC""", (me, *class_ids))

    students = query(f"""SELECT u.id, u.name, u.is_demo, c.name AS class_title, c.id AS class_id,
            (SELECT COUNT(*) FROM submissions s JOIN assignments a ON a.id=s.assignment_id WHERE s.student_id=u.id AND a.class_id=c.id) AS done,
            (SELECT COUNT(*) FROM assignments a WHERE a.class_id=c.id AND (a.student_id IS NULL OR a.student_id=u.id)) AS total,
            (SELECT AVG(s.teacher_score*100.0/COALESCE(a.max_score,100)) FROM submissions s JOIN assignments a ON a.id=s.assignment_id
               WHERE s.student_id=u.id AND a.class_id=c.id AND s.teacher_score IS NOT NULL) AS avg
        FROM class_members m JOIN users u ON u.id=m.student_id JOIN classes c ON c.id=m.class_id
        WHERE c.id IN ({marks}) ORDER BY c.name, u.name""", class_ids)

    days = last_days()
    per_day = {d: 0 for d in days}
    for row in query(f"""SELECT substr(s.created_at,1,10) d, COUNT(*) n FROM submissions s JOIN assignments a ON a.id=s.assignment_id
                         WHERE a.class_id IN ({marks}) AND substr(s.created_at,1,10) >= ? GROUP BY d""", (*class_ids, days[0])):
        if row["d"] in per_day:
            per_day[row["d"]] = row["n"]
    has_demo = any(c["is_demo"] for c in classes)
    return render_template("teacher/analytics.html", classes=classes, cls=cls, class_stats=class_stats,
                           assignment_stats=assignment_stats, quiz_stats=quiz_stats, students=students,
                           per_day=per_day, has_demo=has_demo)


def student():
    me = uid()
    p = student_progress(me)
    timeline = []
    for a in p["attempts"]:
        timeline.append({"d": a["created_at"][:10], "v": a["percent"] or 0, "label": "quiz"})
    for task in p["tasks"]:
        if task["teacher_score"] is not None and task["kind"] != "quiz":
            timeline.append({"d": (task["sub_at"] or "")[:10], "v": percent(task["teacher_score"], task["max_score"] or 100) or 0,
                             "label": task["title"]})
    timeline.sort(key=lambda x: x["d"])
    by_kind = {}
    for task in p["tasks"]:
        k = task["kind"] or "homework"
        by_kind.setdefault(k, [0, 0])
        by_kind[k][1] += 1
        if task["sub_id"]:
            by_kind[k][0] += 1
    is_demo = bool(query("SELECT is_demo FROM users WHERE id=?", (me,), one=True)["is_demo"])
    return render_template("student/analytics.html", p=p, timeline=timeline[-12:], by_kind=by_kind, is_demo=is_demo)


def admin():
    days = last_days()
    roles = {r["role"]: r["n"] for r in query("SELECT role, COUNT(*) n FROM users GROUP BY role")}
    act = {d: {"teacher": 0, "student": 0, "admin": 0} for d in days}
    for row in query("""SELECT substr(l.created_at,1,10) d, u.role, COUNT(*) n FROM activity_log l JOIN users u ON u.id=l.user_id
                        WHERE substr(l.created_at,1,10) >= ? GROUP BY d, u.role""", (days[0],)):
        if row["d"] in act and row["role"] in act[row["d"]]:
            act[row["d"]][row["role"]] = row["n"]
    actions = query("""SELECT action, COUNT(*) n FROM activity_log WHERE substr(created_at,1,10) >= ?
                       GROUP BY action ORDER BY n DESC LIMIT 8""", (days[0],))
    teachers = query("""SELECT u.id, u.name, u.is_demo,
            (SELECT COUNT(*) FROM classes c WHERE c.teacher_id=u.id) AS classes,
            (SELECT COUNT(*) FROM materials m WHERE m.teacher_id=u.id) AS materials,
            (SELECT COUNT(*) FROM assignments a WHERE a.teacher_id=u.id) AS assignments,
            (SELECT COUNT(*) FROM activity_log l WHERE l.user_id=u.id) AS actions
        FROM users u WHERE u.role='teacher' ORDER BY actions DESC LIMIT 10""")
    totals = {
        "users": scalar("SELECT COUNT(*) FROM users"), "classes": scalar("SELECT COUNT(*) FROM classes"),
        "materials": scalar("SELECT COUNT(*) FROM materials"), "assignments": scalar("SELECT COUNT(*) FROM assignments"),
        "submissions": scalar("SELECT COUNT(*) FROM submissions"), "attempts": scalar("SELECT COUNT(*) FROM quiz_attempts"),
        "ayla": scalar("SELECT COUNT(*) FROM ayla_messages WHERE role='user'"),
    }
    has_demo = bool(scalar("SELECT COUNT(*) FROM users WHERE is_demo=1"))
    return render_template("admin/analytics.html", roles=roles, act=act, actions=actions, teachers=teachers,
                           totals=totals, has_demo=has_demo)
