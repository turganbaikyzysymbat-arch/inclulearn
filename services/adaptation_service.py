"""Adaptation logic used in DEMO MODE.

Two honest strategies:
  * predefined  – a gallery example was chosen: prepared pieces matching the
                  selected support options are combined.
  * rule_based  – the teacher's own text/upload: transparent local rules
                  (sentence splitting, word substitution, key-term extraction).
Neither strategy calls an AI model.
"""
import re
from collections import Counter

from core.i18n import t, tr, get_lang
from demo_data.adaptation_examples import EXAMPLES

SUPPORT_OPTIONS = [
    ("simplified", "text"), ("shorter", "list"), ("steps", "steps"), ("visual", "layout"),
    ("examples", "lightbulb"), ("focus", "target"), ("language", "language"),
    ("slower", "turtle"), ("advanced", "rocket"), ("audio", "volume"),
]
OPTION_KEYS = [k for k, _ in SUPPORT_OPTIONS]
ORDER = {k: i for i, k in enumerate(OPTION_KEYS)}


# ------------------------------------------------------------------ helpers
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9\"«(])")
_WORD = re.compile(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі'-]+")


def is_heading(line):
    line = line.strip()
    return bool(line) and len(line.split()) <= 9 and not line.endswith((".", "!", "?", ":", ";", ",")) and not line.startswith(("-", "•", "*"))


def split_headings(text):
    """Return (first_heading_or_None, text_without_heading_lines)."""
    lines = text.splitlines()
    heads = [l.strip() for l in lines if is_heading(l) and not l.strip().startswith("[Slide")]
    body = "\n".join(l for l in lines if not (is_heading(l) and not l.strip().startswith("[Slide")))
    return (heads[0] if heads else None), (body if body.strip() else text)


def sentences(text):
    out = []
    for para in re.split(r"\n\s*\n|\n", text):
        para = para.strip()
        if para:
            out.extend(s.strip() for s in _SENT.split(para) if s.strip())
    return out


def words(text):
    return _WORD.findall(text.replace("==", ""))


def stats(text):
    s = sentences(text.replace("==", ""))
    w = words(text)
    return {
        "words": len(w),
        "sentences": len(s),
        "avg_sentence": round(len(w) / len(s), 1) if s else 0,
        "minutes": max(1, round(len(w) / 130)),
    }


STOP = set("""
the a an and or of to in on for with is are was were be been by as at it its this that these those from which who whom
whose what when where how than then there their they them we our you your he she his her i me my can may must will would
should could not no yes also such into over under between about after before during each other more most some any all
only very much many one two three first second called used using use while whereas because so if but do does did has have had
и в во на с со по к ко о об от до из за для не что это как а но или же ли бы то так его ее её их они он она мы вы я у при
также который которая которые которое является может могут быть был была были есть этот эта эти том тем чем где когда
және мен бен пен да де та те бұл осы сол ол олар біз сіз мен үшін деп деген арқылы бойынша жоқ бар емес ал бірақ немесе
оның олардың болып болады болды кейін дейін туралы сияқты әр бір екі үш
алайда дегенмен сонымен қатар яғни кезде кезінде ретінде арасында бойынша сондай-ақ немесе
однако данный данная данное также поэтому который которая которые является являются может можно нужно необходимо
благодаря кроме между через после перед около более менее очень всего каждый
""".split())

# Short, plain-English replacements (applied only to English text).
SIMPLE_WORDS = {
    "utilize": "use", "utilise": "use", "utilizes": "uses", "approximately": "about", "consequently": "so",
    "therefore": "so", "however": "but", "demonstrate": "show", "demonstrates": "shows", "obtain": "get",
    "obtains": "gets", "obtaining": "getting", "sufficient": "enough", "commence": "start", "terminate": "end",
    "terminates": "ends", "assist": "help", "numerous": "many", "indicate": "show", "indicates": "shows",
    "require": "need", "requires": "needs", "required": "needed", "construct": "build", "purchase": "buy",
    "additional": "more", "facilitate": "help", "facilitated": "helped", "subsequently": "later",
    "nevertheless": "still", "essential": "very important", "significant": "important", "fundamental": "basic",
    "represent": "show", "represents": "shows", "transported": "carried", "contribute": "help",
    "contributing": "helping", "possess": "have", "possesses": "has", "determine": "find out",
    "determines": "decides", "frequently": "often", "initially": "at first", "comprise": "include",
    "comprises": "includes", "observe": "see", "observable": "visible", "individual": "person",
    "majority": "most", "modify": "change", "sufficiently": "enough", "attempt": "try", "located": "found",
    "perform": "do", "performed": "done", "execute": "carry out",
}
# Plain-word replacements for Russian and Kazakh (phrases, matched case-insensitively).
SIMPLE_PHRASES_RU = {
    "в связи с тем, что": "потому что", "в результате чего": "поэтому", "следовательно": "поэтому",
    "посредством": "с помощью", "в целях": "для", "необходимо": "нужно", "необходимый": "нужный",
    "необходимые": "нужные", "осуществляет": "делает", "осуществляется": "происходит", "осуществляются": "происходят", "осуществляют": "делают", "осуществлять": "делать",
    "демонстрирует": "показывает", "обладает": "имеет", "обладают": "имеют", "однако": "но",
    "впоследствии": "потом", "предоставляет": "даёт", "является": "это", "являются": "это",
    "данный": "этот", "данная": "эта", "данное": "это", "данные процессы": "эти процессы",
    "приобретает": "получает", "функционирует": "работает", "функционируют": "работают",
    "в настоящее время": "сейчас", "с целью": "чтобы", "вследствие": "из-за",
}
SIMPLE_PHRASES_KK = {
    "жүзеге асырады": "жасайды", "жүзеге асырылады": "жасалады", "қамтамасыз етеді": "береді",
    "пайдаланылады": "қолданылады", "алайда": "бірақ", "дегенмен": "бірақ", "сонымен қатар": "және",
    "атап айтқанда": "мысалы", "нәтижесінде": "сондықтан", "тиісінше": "сәйкесінше", "орындалады": "жасалады",
    "айқындайды": "көрсетеді", "білдіреді": "көрсетеді", "қарастырылады": "айтылады", "іске асады": "болады",
    "қазіргі уақытта": "қазір", "мақсатында": "үшін",
}
KK_LETTERS = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")

SPLIT_MARKERS = [", поэтому ", ", так как ", ", потому что ", ", а ", ", но ", ", ал ", ", сондықтан ", ", өйткені ", ", which ", "; ", ", whereas ", " whereas ", ", while ", ", because ", ", but ",
                 ", and ", ", so ", ", что ", ", который ", ", которые ", "; ", ", бірақ ", ", себебі "]


def _is_english(text):
    latin = len(re.findall(r"[A-Za-z]", text))
    cyr = len(re.findall(r"[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі]", text))
    return latin > cyr


def key_terms(text, n=6):
    cnt = Counter()
    first = {}
    for w in words(text):
        lw = w.lower()
        if len(lw) < 5 or lw in STOP:
            continue
        cnt[lw] += 1
        first.setdefault(lw, w)
    ranked = sorted(cnt.items(), key=lambda x: (-x[1], list(first).index(x[0])))
    return [first[w] for w, _ in ranked[:n]]


def simplify_sentence(s, english):
    parts = [s]
    for marker in SPLIT_MARKERS:
        nxt = []
        for p in parts:
            if marker in p and len(p.split()) > 12:
                a, b = p.split(marker, 1)
                a = a.strip().rstrip(",;") + "."
                b = b.strip()
                if marker.strip(", ;") in ("which", "который", "которые"):
                    b = ("It " if english else "Это ") + b
                b = b[:1].upper() + b[1:]
                nxt.extend([a, b])
            else:
                nxt.append(p)
        parts = nxt
    if not english:
        table = SIMPLE_PHRASES_KK if any(ch in KK_LETTERS for ch in s) else SIMPLE_PHRASES_RU
        out = []
        for p in parts:
            for old, new in table.items():
                def rep(m, new=new):
                    w = m.group(0)
                    return "==" + (new[0].upper() + new[1:] if w[0].isupper() else new) + "=="
                p = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", rep, p, flags=re.I)
            out.append(p)
        parts = out
    if english:
        def repl(m):
            w = m.group(0)
            low = w.lower()
            if low in SIMPLE_WORDS:
                new = SIMPLE_WORDS[low]
                if w[0].isupper():
                    new = new[0].upper() + new[1:]
                return f"=={new}=="
            return w
        parts = [re.sub(r"[A-Za-z]+", repl, p) for p in parts]
    return [p if p.endswith((".", "!", "?", ":")) else p + "." for p in parts]


def _highlight_terms(text, terms):
    for term in terms[:4]:
        text = re.sub(rf"(?<![=\w])({re.escape(term)})(?![=\w])", r"==\1==", text, count=1, flags=re.I)
    return text


def _glossary_index():
    idx = {}
    for ex in EXAMPLES:
        for en, kk, ru, definition in ex["segments"]["language"]["glossary"]:
            for key in (en.lower(), kk.lower(), ru.lower()):
                idx[key] = (en, kk, ru, definition)
    return idx


GLOSSARY = None


def glossary_lookup(term):
    global GLOSSARY
    if GLOSSARY is None:
        GLOSSARY = _glossary_index()
        from demo_data.glossary import TERMS
        for row in TERMS:
            for key in row[:3]:
                GLOSSARY.setdefault(key.lower(), row)
    low = term.lower()
    if low in GLOSSARY:
        return GLOSSARY[low]
    for key, val in GLOSSARY.items():  # simple stem match (fractions -> fraction)
        if len(key) >= 5 and (low.startswith(key) or key.startswith(low)):
            return val
    return None


# ------------------------------------------------------------------ sections
def _section(key, options, kind, body, title=None):
    return {"key": key, "options": options, "kind": kind, "body": body,
            "title": title or t(f"sec_{key}")}


def compose_predefined(example, supports):
    """Build an adapted material from prepared segments of a gallery example."""
    seg = example["segments"]
    sel = sorted(set(supports), key=ORDER.get)
    sections = []

    goal = tr(example["objective"])
    if "focus" in sel:
        sections.append(_section("goal", ["focus"], "callout", goal))

    # Main text
    if "slower" in sel:
        chunks = seg["slower"][:2] if "shorter" in sel else seg["slower"]
        sections.append(_section("main", [o for o in ("slower", "simplified", "shorter") if o in sel], "chunks",
                                 [{"text": c, "check": q} for c, q in chunks], t("sec_main_slow")))
    elif "simplified" in sel and "shorter" in sel:
        sections.append(_section("main", ["simplified", "shorter"], "text", seg["simple_short"], t("sec_main")))
    elif "shorter" in sel:
        sections.append(_section("main", ["shorter"], "text", seg["shorter"], t("sec_main")))
    elif "simplified" in sel:
        sections.append(_section("main", ["simplified"], "text", seg["simplified"], t("sec_main")))
    else:
        sections.append(_section("main", [], "text", example["original"], t("sec_main_original")))

    if "focus" in sel:
        sections.append(_section("keypoints", ["focus"], "list", seg["focus"]["key_points"]))
    if "steps" in sel:
        steps = seg["steps"][:4] if "shorter" in sel else seg["steps"]
        sections.append(_section("steps", ["steps"], "steps", steps))
    if "visual" in sel:
        sections.append(_section("visual", ["visual"], "pre", seg["visual"]))
    if "examples" in sel:
        ex = seg["examples"]
        if "shorter" in sel:
            ex = "\n".join(ex.split("\n")[:2])
        sections.append(_section("examples", ["examples"], "text", ex))
    if "language" in sel:
        sections.append(_section("language", ["language"], "glossary", {
            "rows": [list(r) for r in seg["language"]["glossary"]],
            "summary_kk": seg["language"]["summary_kk"],
            "summary_ru": seg["language"]["summary_ru"],
        }))
    if "advanced" in sel:
        sections.append(_section("advanced", ["advanced"], "list", seg["advanced"]))
    if "focus" in sel:
        sections.append(_section("checklist", ["focus"], "checklist", seg["focus"]["checklist"]))
    if "audio" in sel:
        sections.append(_section("audio", ["audio"], "audio", seg["audio"]))
    return sections, sel


def compose_rule_based(text, supports):
    """Transparent local rules for any text. Returns (sections, applied, notes)."""
    sel = sorted(set(supports), key=ORDER.get)
    heading, text = split_headings(text)
    english = _is_english(text)
    sents = sentences(text)
    terms = key_terms(text)
    notes = []

    # main text
    main_sents = sents
    if "simplified" in sel:
        simple = []
        for s in sents:
            simple.extend(simplify_sentence(s, english))
        main_sents = simple
    if "shorter" in sel and len(main_sents) > 3:
        freq = Counter(w.lower() for w in words(text) if w.lower() not in STOP and len(w) >= 5)
        scored = [(sum(freq.get(w.lower(), 0) for w in words(s)) / (len(words(s)) or 1) ** 0.5, i)
                  for i, s in enumerate(main_sents)]
        keep_n = max(2, round(len(main_sents) * 0.45))
        keep = sorted(i for _, i in sorted(scored, reverse=True)[:keep_n])
        if 0 not in keep:
            keep = [0] + keep[:-1]
        main_sents = [main_sents[i] for i in sorted(set(keep))]

    sections = []
    if "focus" in sel and terms:
        sections.append(_section("goal", ["focus"], "callout", t("rb_goal", terms=", ".join(terms[:3]))))
    if "slower" in sel:
        checks = [t("rb_check_1"), t("rb_check_2"), t("rb_check_3"), t("rb_check_4")]
        chunk_size = 2
        chunks = []
        for i in range(0, len(main_sents), chunk_size):
            chunks.append({"text": _highlight_terms(" ".join(main_sents[i:i + chunk_size]), terms),
                           "check": checks[(i // chunk_size) % len(checks)]})
        sections.append(_section("main", [o for o in ("slower", "simplified", "shorter") if o in sel],
                                 "chunks", chunks[:8], t("sec_main_slow")))
    else:
        body = _highlight_terms(" ".join(main_sents), terms)
        opts = [o for o in ("simplified", "shorter") if o in sel]
        sections.append(_section("main", opts, "text", body, t("sec_main") if opts else t("sec_main_original")))

    if "focus" in sel:
        points = []
        for s in sents[:6]:
            w = s.split()
            points.append(" ".join(w[:12]) + ("…" if len(w) > 12 else ""))
            if len(points) == 3:
                break
        sections.append(_section("keypoints", ["focus"], "list", points))
    if "steps" in sel:
        base = main_sents if "simplified" in sel else sents
        steps = [t("rb_step_read")] + [s.replace("==", "") for s in base[:6]] + [t("rb_step_check")]
        if "shorter" in sel:
            steps = steps[:4] + steps[-1:]
        sections.append(_section("steps", ["steps"], "steps", steps))
    if "visual" in sel and terms:
        flow = "  →  ".join(term.upper() for term in terms[:5])
        blocks = []
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for i, p in enumerate(paras[:5], 1):
            first = sentences(p)[0] if sentences(p) else p
            w = first.split()
            blocks.append(f"[ {i} ] " + " ".join(w[:14]) + ("…" if len(w) > 14 else ""))
        sections.append(_section("visual", ["visual"], "pre", f"{t('rb_key_ideas')}:\n{flow}\n\n" + "\n".join(blocks)))
    if "examples" in sel:
        items = []
        for term in terms[:3]:
            items.append("• " + t("rb_example_prompt", term=term))
        sections.append(_section("examples", ["examples"], "text", "\n".join(items) + "\n\n" + t("rb_example_note")))
        notes.append(t("note_examples"))
    if "language" in sel:
        rows = []
        for term in terms[:6]:
            g = glossary_lookup(term)
            if g:
                rows.append([g[0], g[1], g[2], g[3]])
            else:
                rows.append([term, "—", "—", t("rb_not_in_dictionary")])
        sections.append(_section("language", ["language"], "glossary", {"rows": rows, "summary_kk": "", "summary_ru": ""}))
    if "advanced" in sel and terms:
        a = terms[0]
        b = terms[1] if len(terms) > 1 else terms[0]
        sections.append(_section("advanced", ["advanced"], "list", [
            t("rb_adv_1", a=a, b=b), t("rb_adv_2", a=a), t("rb_adv_3", a=a), t("rb_adv_4"),
        ]))
    if "focus" in sel:
        n_parts = max(1, min(4, (len(main_sents) + 1) // 2))
        checklist = [t("rb_check_part", n=i) for i in range(1, n_parts + 1)]
        if terms:
            checklist.append(t("rb_check_term", term=terms[0]))
        sections.append(_section("checklist", ["focus"], "checklist", checklist))
    if "audio" in sel:
        audio_src = main_sents if "simplified" in sel else [s for s in sents]
        script = " ".join(s.replace("==", "") for s in audio_src[:8])
        sections.append(_section("audio", ["audio"], "audio", script))
    return sections, sel, notes, heading


# ------------------------------------------------------------------ plain text & explanations
def sections_to_text(title, sections):
    out = [title.upper(), ""]
    for s in sections:
        out.append(f"## {s['title']}")
        body = s["body"]
        if s["kind"] in ("text", "pre", "callout", "audio"):
            out.append(body.replace("==", ""))
        elif s["kind"] in ("list",):
            out.extend(f"• {x}" for x in body)
        elif s["kind"] == "steps":
            out.extend(f"{i}. {x}" for i, x in enumerate(body, 1))
        elif s["kind"] == "checklist":
            out.extend(f"☐ {x}" for x in body)
        elif s["kind"] == "chunks":
            for i, c in enumerate(body, 1):
                out.append(f"[{t('part')} {i}] {c['text'].replace('==', '')}")
                out.append(f"   ⏸ {t('pause_check')}: {c['check']}")
        elif s["kind"] == "glossary":
            for r in body["rows"]:
                out.append(f"• {r[0]} — {r[1]} — {r[2]}: {r[3]}")
            if body.get("summary_kk"):
                out.append(f"KZ: {body['summary_kk']}")
            if body.get("summary_ru"):
                out.append(f"RU: {body['summary_ru']}")
        out.append("")
    return "\n".join(out).strip()


def main_text_of(sections):
    for s in sections:
        if s["key"] == "main":
            if s["kind"] == "chunks":
                return " ".join(c["text"] for c in s["body"])
            return s["body"]
    return ""


def explain(applied):
    return ([t(f"chg_{k}") for k in applied], [t(f"why_{k}") for k in applied])
