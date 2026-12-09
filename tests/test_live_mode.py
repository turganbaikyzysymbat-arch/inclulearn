"""LIVE AI MODE tests against a local mock provider (no real key or internet needed)."""
import os
import shutil
import sqlite3
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from app import create_app  # noqa: E402
import mock_ai_server  # noqa: E402
from test_app import client_as, post_json  # noqa: E402

SERVER = mock_ai_server.start()
BASE = f"http://127.0.0.1:{SERVER.server_address[1]}/v1"


def make_app(provider="compatible", key="test-key", timeout=10):
    tmp = tempfile.mkdtemp()
    return create_app({"DATABASE": os.path.join(tmp, "t.db"), "UPLOAD_FOLDER": tmp, "TESTING": True, "SEED_DEMO_DATA": True,
                       "AI_MODE": "auto", "AI_API_KEY": key, "AI_PROVIDER": provider, "AI_BASE_URL": BASE,
                       "AI_MODEL": "mock-model", "AI_TIMEOUT": timeout})


@pytest.fixture(params=["compatible", "anthropic"])
def live_app(request):
    a = make_app(request.param)
    yield a
    shutil.rmtree(os.path.dirname(a.config["DATABASE"]), ignore_errors=True)


def test_badge_and_connection(live_app):
    t = client_as(live_app, "teacher")
    assert b"LIVE AI" in t.get("/dashboard").data and b"DEMO MODE</span>" not in t.get("/dashboard").data
    r = post_json(client_as(live_app, "admin"), "/admin/ai-test", {}).json
    assert r["ok"] and r["reply"] == "OK" and r["model"] == "mock-model"


def test_live_adaptation_structured(live_app):
    t = client_as(live_app, "teacher")
    r = post_json(t, "/api/adapt", {"text": "An algorithm is a sequence of instructions.", "title": "Algo",
                                    "supports": ["simplified", "steps", "visual", "language", "focus", "audio"]}).json
    assert r["ok"] and r["mode"] == "live" and r["method"] == "live_ai"
    keys = [s["key"] for s in r["sections"]]
    assert keys[:2] == ["goal", "main"] and "unknown" not in keys          # ordered and validated
    assert {"steps", "visual", "language", "audio", "checklist"} <= set(keys)
    assert r["changes"] == ["Sentences were shortened."]
    saved = post_json(t, "/api/studio/save", {"title": "Algo", "adapted": r["text"], "original": r["original"],
                                              "supports": r["applied"], "mode": "live", "method": "live_ai"}).json
    assert saved["ok"]
    conn = sqlite3.connect(live_app.config["DATABASE"])
    assert conn.execute("SELECT mode FROM materials WHERE id=?", (saved["material_id"],)).fetchone()[0] == "live"


def test_live_slow_main_text(live_app):
    t = client_as(live_app, "teacher")
    r = post_json(t, "/api/adapt", {"text": "Text.", "supports": ["slower"]}).json
    assert r["sections"][0]["kind"] == "chunks"


def test_live_quiz_validates_answers(live_app):
    t = client_as(live_app, "teacher")
    q = post_json(t, "/api/quiz/generate", {"subject": "math", "topic": "addition", "count": 5}).json
    assert q["ok"] and q["mode"] == "live"
    assert len(q["questions"]) == 3                                    # broken question dropped
    assert q["questions"][0]["answer"] == "4"                         # letter "B" mapped to the option
    assert q["questions"][1]["answer"] == "true"
    assert post_json(t, "/api/quiz/save", dict(q, title="Live quiz")).json["ok"]


def test_live_ayla_followups_and_history(live_app):
    s = client_as(live_app, "student")
    r = post_json(s, "/api/ayla/send", {"message": "Hi"}).json
    assert r["ok"] and "FOLLOWUPS" not in r["reply"] and len(r["followups"]) == 3
    r2 = post_json(s, "/api/ayla/send", {"message": "More", "conversation_id": r["conversation_id"]}).json
    assert r2["ok"] and r2["conversation_id"] == r["conversation_id"]


@pytest.mark.parametrize("key,timeout", [("bad-key", 10), ("junk-key", 10), ("slow-key", 1)])
def test_live_errors_and_demo_fallback(key, timeout):
    a = make_app("compatible", key, timeout)
    t = client_as(a, "teacher")
    r = post_json(t, "/api/adapt", {"text": "Some text.", "supports": ["steps"]})
    assert r.status_code == 502 and r.json["live_error"] and r.json["error"]
    demo = post_json(t, "/api/adapt", {"text": "Some text.", "supports": ["steps"], "force_demo": True}).json
    assert demo["ok"] and demo["mode"] == "demo"                      # clearly labelled demo fallback
    q = post_json(t, "/api/quiz/generate", {"subject": "math", "count": 3})
    assert q.status_code == 502
    if key != "junk-key":  # plain text is a valid chat answer, so only real failures are errors there
        s = client_as(a, "student")
        assert post_json(s, "/api/ayla/send", {"message": "hi"}).status_code == 502


def test_retired_default_model_falls_back_automatically():
    """AI_MODEL empty + the provider's default model retired + next model strict about parameters → still works."""
    tmp = tempfile.mkdtemp()
    a = create_app({"DATABASE": os.path.join(tmp, "t.db"), "UPLOAD_FOLDER": tmp, "TESTING": True, "SEED_DEMO_DATA": True,
                    "AI_MODE": "auto", "AI_API_KEY": "k", "AI_PROVIDER": "gemini", "AI_BASE_URL": BASE, "AI_MODEL": "", "AI_TIMEOUT": 10})
    r = post_json(client_as(a, "admin"), "/admin/ai-test", {}).json
    assert r["ok"] and r["model"] == "gemini-3.5-flash"
    q = post_json(client_as(a, "teacher"), "/api/quiz/generate", {"subject": "math", "count": 3}).json
    assert q["ok"] and q["mode"] == "live"


def test_fixed_retired_model_gives_clear_error():
    a = make_app("compatible", "k")
    a.config["AI_MODEL"] = "retired-model"
    r = post_json(client_as(a, "admin"), "/admin/ai-test", {}).json
    assert not r["ok"] and "retired-model" in r["error"]
