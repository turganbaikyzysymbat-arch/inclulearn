"""Shared helpers: access checks, progress/gamification, PDF export."""
import io
import os
import secrets
import string
from datetime import date, datetime, timedelta

from flask import session, abort

from .config import ROOT
from .db import query, scalar


# ------------------------------------------------------------------ access control
def uid():
    return session.get("uid")


def role():
    return session.get("role")


def owned_class_or_404(cid):
    c = query("SELECT * FROM classes WHERE id=?", (cid,), one=True)
    if not c:
        abort(404)
    if role() != "admin" and c["teacher_id"] != uid():
        abort(403)
    return c


def student_class_ids(student_id):
    return [r["class_id"] for r in query("SELECT class_id FROM class_members WHERE student_id=?", (student_id,))]


def teacher_class_ids(teacher_id):
    return [r["id"] for r in query("SELECT id FROM classes WHERE teacher_id=?", (teacher_id,))]


def student_can_see_assignment(a, student_id):
    if not a["class_id"]:
        return False
    if a["student_id"] and a["student_id"] != student_id:
        return False
    return a["class_id"] in student_class_ids(student_id)


def assignment_or_404(aid):
    a = query("""SELECT a.*, c.name AS class_title, c.teacher_id AS class_teacher
                 FROM assignments a LEFT JOIN classes c ON c.id = a.class_id WHERE a.id=?""", (aid,), one=True)
    if not a:
        abort(404)
    r = role()
    if r == "admin":
        return a
    if r == "teacher" and a["teacher_id"] == uid():
        return a
    if r == "student" and student_can_see_assignment(a, uid()):
        return a
    abort(403)


def material_access(m):
    r = role()
    if r == "admin" or (r == "teacher" and m["teacher_id"] == uid()):
        return True
    if r == "student":
        rows = query("SELECT * FROM assignments WHERE material_id=?", (m["id"],))
        return any(student_can_see_assignment(a, uid()) for a in rows)
    return False


def new_join_code():
    alphabet = string.ascii_uppercase + string.digits
    alphabet = alphabet.replace("O", "").replace("0", "").replace("I", "").replace("1", "")
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(6))
        if not query("SELECT 1 FROM classes WHERE join_code=?", (code,), one=True):
            return code


def student_assignments(student_id):
    ids = student_class_ids(student_id)
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    return query(f"""
        SELECT a.*, c.name AS class_title, u.name AS teacher_name,
               s.id AS sub_id, s.status AS sub_status, s.teacher_score, s.teacher_feedback, s.created_at AS sub_at
        FROM assignments a
        JOIN classes c ON c.id = a.class_id
        JOIN users u ON u.id = a.teacher_id
        LEFT JOIN submissions s ON s.assignment_id = a.id AND s.student_id = ?
        WHERE a.class_id IN ({marks}) AND (a.student_id IS NULL OR a.student_id = ?)
        ORDER BY CASE WHEN a.due_date IS NULL THEN 1 ELSE 0 END, a.due_date, a.id DESC""",
        (student_id, *ids, student_id))


def percent(score, max_score):
    try:
        if score is None or not max_score:
            return None
        return round(float(score) * 100.0 / float(max_score), 1)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ student progress
def _dates(student_id):
    rows = query("""SELECT substr(created_at,1,10) d FROM submissions WHERE student_id=?
                    UNION SELECT substr(created_at,1,10) d FROM quiz_attempts WHERE student_id=?""",
                 (student_id, student_id))
    out = set()
    for r in rows:
        try:
            out.add(datetime.strptime(r["d"], "%Y-%m-%d").date())
        except (TypeError, ValueError):
            pass
    return out


def streak(student_id, today=None):
    days = _dates(student_id)
    today = today or date.today()
    start = today if today in days else today - timedelta(days=1)
    n = 0
    while start in days:
        n += 1
        start -= timedelta(days=1)
    return n


def student_progress(student_id):
    tasks = student_assignments(student_id)
    total = len(tasks)
    done = sum(1 for a in tasks if a["sub_id"])
    reviewed = [a for a in tasks if a["sub_status"] in ("reviewed", "auto") and a["teacher_score"] is not None]
    scores = [percent(a["teacher_score"], a["max_score"] or 100) for a in reviewed]
    scores = [s for s in scores if s is not None]
    attempts = query("SELECT * FROM quiz_attempts WHERE student_id=? ORDER BY created_at", (student_id,))
    avg = round(sum(scores) / len(scores), 1) if scores else None
    st = streak(student_id)
    n_sub = scalar("SELECT COUNT(*) FROM submissions WHERE student_id=?", (student_id,))
    points = n_sub * 10 + len(attempts) * 5 + int(sum(scores) // 10) + st * 5
    classes = scalar("SELECT COUNT(*) FROM class_members WHERE student_id=?", (student_id,))
    best_quiz = max([a["percent"] or 0 for a in attempts], default=0)
    badges = [
        ("first", "star", n_sub + len(attempts) >= 1),
        ("team", "users", classes >= 1),
        ("quiz", "quiz", len(attempts) >= 1),
        ("high", "trophy", best_quiz >= 90),
        ("worker", "award", n_sub + len(attempts) >= 5),
        ("fire", "flame", st >= 3),
    ]
    return {
        "tasks": tasks, "total": total, "done": done, "pending": total - done,
        "completion": round(done * 100 / total) if total else 0,
        "avg": avg, "scores": scores, "attempts": attempts,
        "streak": st, "points": points, "badges": badges, "classes": classes,
    }


# ------------------------------------------------------------------ PDF export
def export_pdf(title, text, subtitle=""):
    """Render plain text to a PDF (Cyrillic/Kazakh supported via bundled DejaVu fonts)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
    from xml.sax.saxutils import escape

    fonts = os.path.join(ROOT, "static", "fonts")
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(fonts, "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(fonts, "DejaVuSans-Bold.ttf")))
    purple = colors.HexColor("#0B6B47")
    h1 = ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=18, leading=23, textColor=purple, spaceAfter=4)
    sub = ParagraphStyle("sub", fontName="DejaVu", fontSize=9, leading=12, textColor=colors.HexColor("#85839A"), spaceAfter=10)
    h2 = ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=12.5, leading=17, textColor=colors.HexColor("#17271F"), spaceBefore=8, spaceAfter=3)
    body = ParagraphStyle("b", fontName="DejaVu", fontSize=11, leading=16, textColor=colors.HexColor("#17271F"), spaceAfter=3)
    mono = ParagraphStyle("m", fontName="DejaVu", fontSize=9, leading=12.5)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title=title, author="IncluLearn AI")
    story = [Paragraph(escape(title), h1)]
    if subtitle:
        story.append(Paragraph(escape(subtitle), sub))
    pre_block = []

    def flush():
        if pre_block:
            story.append(Preformatted("\n".join(pre_block), mono))
            pre_block.clear()

    for line in text.splitlines():
        if any(ch in line for ch in "│┌└─→►↓↑") or line.startswith("    "):
            pre_block.append(line)
            continue
        flush()
        s = line.strip()
        if not s:
            story.append(Spacer(1, 4))
        elif s.startswith("## "):
            story.append(Paragraph(escape(s[3:]), h2))
        elif s.isupper() and len(s) < 80 and len(s.split()) <= 10:
            story.append(Paragraph(escape(s), h2))
        else:
            story.append(Paragraph(escape(s), body))
    flush()
    doc.build(story)
    return buf.getvalue()
