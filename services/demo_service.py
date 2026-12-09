"""DEMO MODE implementation: prepared examples + transparent local rules. No network calls."""
import re

from core.i18n import t, tr, get_lang
from demo_data.adaptation_examples import EXAMPLES_BY_ID
from demo_data.ayla_scenarios import SCENARIOS, SCENARIOS_BY_ID
from services import adaptation_service as ad
from services.quiz_service import select_demo_quiz


class DemoAIService:
    mode = "demo"

    # -------------------------------------------------------------- adaptation
    def adapt(self, text, supports, meta, example_id=None):
        supports = [s for s in supports if s in ad.OPTION_KEYS]
        example = EXAMPLES_BY_ID.get(example_id) if example_id else None
        # The gallery example is used only while its original text is unchanged.
        if example and text and _norm(text) != _norm(example["original"]):
            example = None
        if example:
            sections, applied = ad.compose_predefined(example, supports)
            method = "predefined"
            notes = []
            original = example["original"]
            explanation = tr(example["explanation"])
        else:
            sections, applied, notes, heading = ad.compose_rule_based(text, supports)
            if heading and not meta.get("title"):
                meta = dict(meta, title=heading)
            method = "rule_based"
            original = text
            explanation = t("rb_explanation")
        title = meta.get("title") or meta.get("topic") or t("adapted_material")
        changes, why = ad.explain(applied)
        before = ad.stats(original)
        after = ad.stats(ad.main_text_of(sections))
        return {
            "ok": True, "mode": self.mode, "method": method,
            "title": title, "sections": sections, "applied": applied,
            "changes": changes, "why": why, "explanation": explanation, "notes": notes,
            "stats": {"before": before, "after": after},
            "text": ad.sections_to_text(title, sections),
            "original": original,
        }

    # -------------------------------------------------------------- Ayla chat
    def chat(self, message, history=None):
        sc, score = match_scenario(message)
        lang = detect_lang(message) or get_lang()
        if sc and score >= 2:
            return {
                "ok": True, "mode": self.mode, "matched": True, "scenario": sc["id"],
                "reply": sc["response"].get(lang) or tr(sc["response"]),
                "followups": [_followup(i) for i in sc["followups"] if i in SCENARIOS_BY_ID],
            }
        return {
            "ok": True, "mode": self.mode, "matched": False, "scenario": None,
            "reply": t("ayla_no_match"),
            "followups": [_followup(s["id"]) for s in SCENARIOS[:6]],
        }

    # -------------------------------------------------------------- quiz & lesson
    def quiz(self, settings):
        q = select_demo_quiz(settings.get("subject"), settings.get("topic", ""), settings.get("grade"),
                             settings.get("difficulty"), settings.get("count", 5), settings.get("qtype", "mixed"),
                             lang=get_lang())
        q.update(ok=True, mode=self.mode, method="predefined")
        return q


def detect_lang(text):
    """Answer in the language the user wrote in (kk / ru / en)."""
    if re.search(r"[әғқңөұүһіӘҒҚҢӨҰҮҺІ]", text or ""):
        return "kk"
    cyr = len(re.findall(r"[А-Яа-яЁё]", text or ""))
    lat = len(re.findall(r"[A-Za-z]", text or ""))
    if cyr > lat:
        return "ru"
    if lat > 3:
        return "en"
    return None


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _followup(sid):
    sc = SCENARIOS_BY_ID[sid]
    return {"id": sid, "question": tr(sc["question"]), "category": tr(sc["category"])}


_TOKEN = re.compile(r"[\wәғқңөұүһіё]+", re.I)


def _stems(text, n=5):
    return {w[:n] for w in _TOKEN.findall(text.lower()) if len(w) >= 4}


def match_scenario(message):
    """Rule-based matching (no AI).
    Exact phrase of an intent keyword = 3 points, topic keyword = 1 point.
    Word-stem overlap (first 5 letters, handles endings like "алгоритмдер", "дробями") = 2 / 1 points."""
    low = _norm(message).lower()
    stems = _stems(low)
    best, best_score = None, 0
    for sc in SCENARIOS:
        for q in sc["question"].values():
            if _norm(q).lower() == low:
                return sc, 99
        score = 0
        for k in sc["intent"]:
            if k in low:
                score += 3
            elif " " not in k and len(k) >= 5 and k[:5] in stems:
                score += 2
        for k in sc["topic"]:
            if k in low:
                score += 1
            elif " " not in k and len(k) >= 5 and k[:5] in stems:
                score += 1
        if score > best_score:
            best, best_score = sc, score
    return best, best_score
