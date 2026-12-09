"""Automated tests for IncluLearn AI 5.0.   Run:  python3 -m pytest -q"""
import io
import os
import re
import shutil
import sqlite3
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["AI_MODE"] = "demo"
os.environ["AI_API_KEY"] = ""

from app import create_app  # noqa: E402
from core import db as dbm  # noqa: E402


@pytest.fixture()
def app():
    tmp = tempfile.mkdtemp()
    a = create_app({"DATABASE": os.path.join(tmp, "test.db"), "UPLOAD_FOLDER": tmp, "TESTING": True, "SEED_DEMO_DATA": True})
    yield a
    shutil.rmtree(tmp, ignore_errors=True)


def token(c):
    c.get("/login")
    with c.session_transaction() as s:
        return s["_csrf"]


def login(c, email, pw):
    return c.post("/login", data={"email": email, "password": pw, "csrf_token": token(c)})


def client_as(app, who):
    c = app.test_client()
    creds = {"teacher": ("teacher@inclulearn.local", "Demo123!"), "student": ("student@inclulearn.local", "Demo123!"),
             "admin": ("admin@inclulearn.local", "Admin123!")}[who]
    assert login(c, *creds).status_code == 302
    return c


def post_json(c, url, data):
    with c.session_transaction() as s:
        tok = s["_csrf"]
    return c.post(url, json=data, headers={"X-CSRFToken": tok})


def form(c, url, data, **kw):
    with c.session_transaction() as s:
        has = "_csrf" in s
    if not has:
        c.get("/login")
    with c.session_transaction() as s:
        data = dict(data, csrf_token=s["_csrf"])
    return c.post(url, data=data, **kw)


# ---------------------------------------------------------------- auth & security
def test_health_and_demo_mode(app):
    r = app.test_client().get("/health")
    assert r.json["ai_mode"] == "demo" and r.json["version"] == "5.0"


def test_register_login_logout(app):
    c = app.test_client()
    r = form(c, "/register", {"name": "New T", "email": "new@x.kz", "password": "secret123", "password2": "secret123", "role": "teacher"})
    assert r.status_code == 302
    assert login(c, "new@x.kz", "secret123").status_code == 302
    assert c.get("/dashboard").status_code == 200
    form(c, "/logout", {})
    assert c.get("/dashboard").status_code == 302


def test_cannot_register_as_admin(app):
    c = app.test_client()
    form(c, "/register", {"name": "X", "email": "x@x.kz", "password": "secret123", "password2": "secret123", "role": "admin"})
    conn = sqlite3.connect(app.config["DATABASE"])
    assert conn.execute("SELECT role FROM users WHERE email='x@x.kz'").fetchone()[0] == "student"


def test_password_hashed(app):
    conn = sqlite3.connect(app.config["DATABASE"])
    pw = conn.execute("SELECT password FROM users WHERE email='teacher@inclulearn.local'").fetchone()[0]
    assert pw != "Demo123!" and pw.startswith(("scrypt:", "pbkdf2:"))


def test_csrf_required(app):
    c = app.test_client()
    r = c.post("/login", data={"email": "admin@inclulearn.local", "password": "Admin123!"})
    assert r.status_code == 302 and "uid" not in dict(c.session_transaction().__enter__())


def test_role_permissions(app):
    s = client_as(app, "student")
    assert s.get("/studio").status_code == 302          # redirected away
    assert s.get("/admin/").status_code == 302
    assert post_json(s, "/api/adapt", {"text": "x", "supports": ["steps"]}).status_code == 403
    t = client_as(app, "teacher")
    assert t.get("/admin/users").status_code == 302


def test_student_cannot_see_other_class_assignment(app):
    t = client_as(app, "teacher")
    form(t, "/classes/new", {"name": "Private class"})
    conn = sqlite3.connect(app.config["DATABASE"])
    cid = conn.execute("SELECT id FROM classes WHERE name='Private class'").fetchone()[0]
    form(t, "/assignments/new", {"kind": "homework", "class_id": cid, "title": "Secret task"})
    aid = conn.execute("SELECT id FROM assignments WHERE title='Secret task'").fetchone()[0]
    s = client_as(app, "student")
    assert s.get(f"/assignments/{aid}").status_code == 403
    assert b"Secret task" not in s.get("/assignments").data


# ---------------------------------------------------------------- pages
def test_all_navigation_pages(app):
    for who in ("teacher", "student", "admin"):
        c = client_as(app, who)
        seen, queue = set(), ["/dashboard"]
        while queue:
            u = queue.pop()
            if u in seen or any(x in u for x in ("download", "/file", "/lang/", "/static")):
                continue
            seen.add(u)
            r = c.get(u)
            assert r.status_code in (200, 302, 403), (who, u, r.status_code)
            if r.status_code == 302:
                queue.append(r.headers["Location"].replace("http://localhost", ""))
            elif r.content_type.startswith("text/html"):
                queue += re.findall(r'href="(/[^"#?]*)"', r.data.decode())
        assert len(seen) > 8


def test_three_languages(app):
    c = client_as(app, "teacher")
    for code, word in (("kk", "Сыныптарым"), ("ru", "Мои классы"), ("en", "My Classes")):
        c.get(f"/lang/{code}")
        assert word in c.get("/dashboard").data.decode()


# ---------------------------------------------------------------- demo AI
def test_twelve_examples_and_combinations_differ(app):
    from demo_data.adaptation_examples import EXAMPLES
    assert len(EXAMPLES) >= 12
    c = client_as(app, "teacher")
    for ex in EXAMPLES:
        a = post_json(c, "/api/adapt", {"text": ex["original"], "example_id": ex["id"], "supports": ["simplified"]}).json
        b = post_json(c, "/api/adapt", {"text": ex["original"], "example_id": ex["id"], "supports": ["steps", "visual", "language"]}).json
        assert a["ok"] and b["ok"] and a["method"] == "predefined" and a["mode"] == "demo"
        assert a["text"] != b["text"]
        assert len(b["changes"]) == 3 and set(b["applied"]) == {"steps", "visual", "language"}


def test_all_ten_support_options(app):
    from services.adaptation_service import OPTION_KEYS
    assert len(OPTION_KEYS) == 10
    c = client_as(app, "teacher")
    r = post_json(c, "/api/adapt", {"text": "Photosynthesis is the process by which green plants, which contain chlorophyll, convert light energy into chemical energy. Consequently they produce oxygen.", "supports": OPTION_KEYS}).json
    assert r["ok"] and r["method"] == "rule_based" and len(r["applied"]) == 10


def test_adapt_validation(app):
    c = client_as(app, "teacher")
    assert post_json(c, "/api/adapt", {"text": "", "supports": ["steps"]}).status_code == 400
    assert post_json(c, "/api/adapt", {"text": "Some text.", "supports": []}).status_code == 400


def test_file_extraction(app):
    from docx import Document
    c = client_as(app, "teacher")
    d = Document(); d.add_paragraph("The water cycle moves water around the Earth. Water evaporates and condenses into clouds.")
    buf = io.BytesIO(); d.save(buf); buf.seek(0)
    with c.session_transaction() as s:
        tok = s["_csrf"]
    r = c.post("/api/extract", data={"file": (buf, "cycle.docx"), "keep": "1"}, headers={"X-CSRFToken": tok}, content_type="multipart/form-data")
    assert r.json["ok"] and "water cycle" in r.json["text"] and r.json["material_id"]
    # unsupported / fake files are rejected honestly
    r = c.post("/api/extract", data={"file": (io.BytesIO(b"hello"), "x.exe")}, headers={"X-CSRFToken": tok}, content_type="multipart/form-data")
    assert r.status_code == 400
    r = c.post("/api/extract", data={"file": (io.BytesIO(b"not a pdf at all"), "fake.pdf")}, headers={"X-CSRFToken": tok}, content_type="multipart/form-data")
    assert r.status_code == 400 and not r.json["ok"]


def test_pdf_extraction():
    from reportlab.pdfgen import canvas
    from services.extraction_service import extract_text
    path = os.path.join(tempfile.mkdtemp(), "t.pdf")
    cv = canvas.Canvas(path); cv.drawString(72, 720, "Electric current flows in a closed circuit."); cv.save()
    text, info = extract_text(path, "pdf")
    assert "closed circuit" in text and info["pages"] == 1


def test_save_and_assign_adapted_material(app):
    c = client_as(app, "teacher")
    r = post_json(c, "/api/studio/save", {"title": "T", "adapted": "Adapted text", "original": "Orig", "supports": ["steps"]}).json
    assert r["ok"]
    conn = sqlite3.connect(app.config["DATABASE"])
    cid = conn.execute("SELECT id FROM classes WHERE join_code='INF7A1'").fetchone()[0]
    sid = conn.execute("SELECT id FROM users WHERE email='student@inclulearn.local'").fetchone()[0]
    a = post_json(c, "/api/studio/assign", {"material_id": r["material_id"], "class_id": cid, "student_id": sid, "title": "Read T"}).json
    assert a["ok"]
    s = client_as(app, "student")
    assert b"Read T" in s.get("/assignments").data


def test_ayla_scenarios(app):
    from demo_data.ayla_scenarios import SCENARIOS
    assert len(SCENARIOS) >= 10
    c = client_as(app, "student")
    for sc in SCENARIOS:
        r = post_json(c, "/api/ayla/send", {"message": sc["question"]["en"]}).json
        assert r["ok"] and r["matched"] and r["scenario"] == sc["id"] and r["followups"]
    r = post_json(c, "/api/ayla/send", {"message": "What is the weather on Mars tomorrow?"}).json
    assert r["ok"] and not r["matched"]


def test_quiz_generate_save_take(app):
    from demo_data.quizzes import QUIZZES
    assert len(QUIZZES) >= 10
    t = client_as(app, "teacher")
    q = post_json(t, "/api/quiz/generate", {"subject": "physics", "topic": "electricity", "count": 5, "qtype": "mixed"}).json
    assert q["ok"] and q["demo_key"] == "phys-electricity" and len(q["questions"]) == 5
    tf = post_json(t, "/api/quiz/generate", {"subject": "biology", "count": 3, "qtype": "tf"}).json
    assert all(x["type"] == "tf" for x in tf["questions"])
    saved = post_json(t, "/api/quiz/save", dict(q, title="Elec quiz")).json
    assert saved["ok"]
    conn = sqlite3.connect(app.config["DATABASE"])
    cid = conn.execute("SELECT id FROM classes WHERE join_code='INF7A1'").fetchone()[0]
    form(t, f"/quizzes/{saved['quiz_id']}/assign", {"class_id": cid})
    aid = conn.execute("SELECT id FROM assignments WHERE quiz_id=?", (saved["quiz_id"],)).fetchone()[0]
    s = client_as(app, "student")
    qs = conn.execute("SELECT id, answer FROM quiz_questions WHERE quiz_id=?", (saved["quiz_id"],)).fetchall()
    data = {f"q{qid}": ans.split("|")[0] for qid, ans in qs}
    r = form(s, f"/assignments/{aid}/quiz", data)
    assert r.status_code == 302
    pct = conn.execute("SELECT percent FROM quiz_attempts WHERE assignment_id=?", (aid,)).fetchone()[0]
    assert pct == 100.0
    assert b"lightbulb" in s.get(r.headers["Location"]).data or s.get(r.headers["Location"]).status_code == 200


def test_submission_and_review(app):
    conn = sqlite3.connect(app.config["DATABASE"])
    aid = conn.execute("SELECT id FROM assignments WHERE title LIKE 'Homework%'").fetchone()[0]
    s = client_as(app, "student")
    form(s, f"/assignments/{aid}/submit", {"answer": "Updated answer"})
    sid = conn.execute("SELECT id FROM submissions WHERE assignment_id=? AND student_id=(SELECT id FROM users WHERE email='student@inclulearn.local')", (aid,)).fetchone()[0]
    t = client_as(app, "teacher")
    form(t, f"/submissions/{sid}/review", {"score": 88, "feedback": "Well done"})
    row = conn.execute("SELECT teacher_score, status, teacher_feedback FROM submissions WHERE id=?", (sid,)).fetchone()
    assert row == (88.0, "reviewed", "Well done")
    assert b"Well done" in s.get("/grades").data


def test_class_management_and_join(app):
    t = client_as(app, "teacher")
    form(t, "/classes/new", {"name": "9C", "grade": 9})
    conn = sqlite3.connect(app.config["DATABASE"])
    cid, code = conn.execute("SELECT id, join_code FROM classes WHERE name='9C'").fetchone()
    s = client_as(app, "student")
    form(s, "/classes/join", {"code": code})
    assert conn.execute("SELECT 1 FROM class_members WHERE class_id=?", (cid,)).fetchone()
    form(t, f"/classes/{cid}/edit", {"name": "9C renamed"})
    form(t, f"/classes/{cid}/delete", {})
    assert not conn.execute("SELECT 1 FROM classes WHERE id=?", (cid,)).fetchone()


def test_admin_user_management(app):
    a = client_as(app, "admin")
    form(a, "/admin/users/create", {"name": "Z", "email": "z@z.kz", "password": "password1", "role": "teacher"})
    conn = sqlite3.connect(app.config["DATABASE"])
    uid = conn.execute("SELECT id FROM users WHERE email='z@z.kz'").fetchone()[0]
    form(a, f"/admin/users/{uid}/role", {"role": "student"})
    assert conn.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()[0] == "student"
    form(a, f"/admin/users/{uid}/delete", {})
    assert not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone()


# ---------------------------------------------------------------- migrations
def test_migrates_v41_database_safely():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "old.db")
    conn = sqlite3.connect(path)
    with open(os.path.join(ROOT, "migrations", "0001_base_v4.sql")) as fh:
        conn.executescript(fh.read())
    conn.execute("CREATE TABLE textbooks(id INTEGER PRIMARY KEY, title TEXT)")
    conn.execute("INSERT INTO users(name,email,password,role) VALUES('Old','old@x.kz','h','teacher')")
    conn.commit(); conn.close()
    applied = dbm.migrate(path)
    assert "0002_v5_schema" in applied
    conn = sqlite3.connect(path)
    assert conn.execute("SELECT name FROM users").fetchone()[0] == "Old"        # data kept
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='textbooks'").fetchone()
    assert os.listdir(os.path.join(tmp, "backups"))                              # backup written
    assert dbm.migrate(path) == []                                               # idempotent


def test_live_mode_switch_and_error_handling(app):
    from services.ai_service import current_mode
    from services.live_ai_service import LiveAIService, LiveAIError

    class Cfg:
        AI_MODE, AI_API_KEY, AI_MODEL, AI_BASE_URL = "auto", "test-key", "m", "http://127.0.0.1:9"
        AI_TIMEOUT, AI_MAX_INPUT_CHARS = 2, 1000

    assert current_mode(Cfg) == "live"
    Cfg.AI_MODE = "demo"
    assert current_mode(Cfg) == "demo"
    with app.test_request_context():
        with pytest.raises(LiveAIError):
            LiveAIService(Cfg).chat("hello")          # unreachable endpoint -> clear error, no crash


def test_destructive_and_secondary_buttons(app):
    """Delete / leave / disable / new-code / feedback buttons that the browser click test skips."""
    conn = sqlite3.connect(app.config["DATABASE"])
    t = client_as(app, "teacher")
    cid = conn.execute("SELECT id FROM classes WHERE join_code='INF7A1'").fetchone()[0]
    old = conn.execute("SELECT join_code FROM classes WHERE id=?", (cid,)).fetchone()[0]
    form(t, f"/classes/{cid}/code", {})
    assert conn.execute("SELECT join_code FROM classes WHERE id=?", (cid,)).fetchone()[0] != old
    mid = conn.execute("SELECT id FROM materials LIMIT 1").fetchone()[0]
    assert t.get(f"/materials/{mid}/download.pdf").data[:4] == b"%PDF"
    assert t.get(f"/materials/{mid}/download.txt").status_code == 200
    form(t, f"/materials/{mid}/delete", {})
    assert not conn.execute("SELECT 1 FROM materials WHERE id=?", (mid,)).fetchone()
    qid = conn.execute("SELECT id FROM quizzes LIMIT 1").fetchone()[0]
    form(t, f"/quizzes/{qid}/delete", {})
    assert not conn.execute("SELECT 1 FROM quizzes WHERE id=?", (qid,)).fetchone()
    aid = conn.execute("SELECT id FROM assignments LIMIT 1").fetchone()[0]
    form(t, f"/assignments/{aid}/delete", {})
    assert not conn.execute("SELECT 1 FROM assignments WHERE id=?", (aid,)).fetchone()
    s = client_as(app, "student")
    form(s, f"/classes/{cid}/leave", {})
    sid = conn.execute("SELECT id FROM users WHERE email='student@inclulearn.local'").fetchone()[0]
    assert not conn.execute("SELECT 1 FROM class_members WHERE class_id=? AND student_id=?", (cid, sid)).fetchone()
    r = post_json(s, "/api/ayla/send", {"message": "Explain photosynthesis to a 7th grader."}).json
    form(s, f"/ayla/{r['conversation_id']}/delete", {})
    assert not conn.execute("SELECT 1 FROM ayla_conversations WHERE id=?", (r["conversation_id"],)).fetchone()
    form(app.test_client(), "/feedback", {"message": "Great", "name": "X", "category": "idea"})
    fid = conn.execute("SELECT id FROM feedback").fetchone()[0]
    a = client_as(app, "admin")
    form(a, f"/admin/feedback/{fid}/status", {"status": "resolved"})
    assert conn.execute("SELECT status FROM feedback WHERE id=?", (fid,)).fetchone()[0] == "resolved"
    form(a, f"/admin/users/{sid}/toggle", {})
    assert conn.execute("SELECT is_active FROM users WHERE id=?", (sid,)).fetchone()[0] == 0
    form(a, f"/admin/users/{sid}/password", {"password": "newpass123"})
    form(a, "/admin/demo-data", {"action": "remove"})
    assert conn.execute("SELECT COUNT(*) FROM users WHERE is_demo=1").fetchone()[0] == 0
    form(a, f"/admin/feedback/{fid}/delete", {})
