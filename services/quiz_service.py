"""Quiz selection (demo), scoring and persistence helpers."""
import json

from demo_data.quizzes import QUIZZES, SUBJECTS


def _score(quiz, subject, topic, grade, difficulty, lang=None):
    s = 0
    if lang and quiz.get("lang", "en") == lang:
        s += 15
    if subject and quiz["subject"] == subject:
        s += 100
    if topic:
        low = topic.lower()
        if any(k in low for k in quiz["keywords"]) or quiz["topic"].lower() in low or low in quiz["title"].lower():
            s += 50
    if grade:
        s -= abs(int(grade) - quiz["grade"]) * 3
    if difficulty and quiz["difficulty"] == difficulty:
        s += 10
    return s


def select_demo_quiz(subject, topic, grade, difficulty, count, qtype, lang=None):
    ranked = sorted(QUIZZES, key=lambda q: _score(q, subject, topic, grade, difficulty, lang), reverse=True)
    best = ranked[0]
    # extra questions only from quizzes of the same subject and language, so a quiz never mixes languages
    same_subject = [q for q in ranked if q["subject"] == best["subject"] and q.get("lang", "en") == best.get("lang", "en")]
    pool = []
    for q in same_subject:
        for item in q["questions"]:
            if qtype in ("mixed", "", None) or item["type"] == qtype:
                pool.append(item)
    # questions of the best quiz first, then other quizzes of the same subject
    questions = pool[:max(1, int(count))]
    topic_matched = bool(topic) and _score(best, None, topic, None, None) >= 50
    return {
        "demo_key": best["key"],
        "title": best["title"],
        "subject": best["subject"],
        "grade": best["grade"],
        "topic": best["topic"],
        "difficulty": best["difficulty"],
        "questions": [dict(q) for q in questions],
        "requested": int(count),
        "available": len(questions),
        "topic_matched": topic_matched,
        "subject_matched": best["subject"] == subject,
    }


def normalise(s):
    return " ".join(str(s).strip().lower().replace("−", "-").split())


def check_answer(question, given):
    """question: sqlite Row/dict with qtype, answer. Returns bool."""
    qtype = question["qtype"]
    given_n = normalise(given or "")
    if not given_n:
        return False
    if qtype == "short":
        return given_n in [normalise(a) for a in question["answer"].split("|")]
    return given_n == normalise(question["answer"])


def options_of(question):
    try:
        return json.loads(question["options"] or "[]")
    except (ValueError, TypeError):
        return []


def subject_label(key, lang="en"):
    return SUBJECTS.get(key, {}).get(lang) or SUBJECTS.get(key, {}).get("en") or key
