"""LIVE AI MODE — real model calls from the server (the key never reaches the browser).

Providers (AI_PROVIDER):
  openai      – OpenAI Chat Completions (default)
  gemini      – Google Gemini through its OpenAI-compatible endpoint
  deepseek    – DeepSeek (OpenAI-compatible)
  openrouter  – OpenRouter (OpenAI-compatible, many models)
  compatible  – any other OpenAI-compatible server (set AI_BASE_URL)
  anthropic   – Anthropic Messages API (Claude)

Only the standard library is used (urllib), so no extra package is needed.
All features ask the model for JSON and validate it; if the model returns
something unusable, a clear error is raised instead of showing broken output.
"""
import json
import re
import socket
import time
import urllib.error
import urllib.request
import ssl


def _ssl_context():
    # macOS python.org builds often have no root certificates -> use certifi if present
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


_SSL = _ssl_context()

from core.config import Config
from core.i18n import t, get_lang
from services import adaptation_service as ad

SYSTEM = (
    "You are Ayla, the educational assistant of IncluLearn AI, an inclusive learning platform for schools in "
    "Kazakhstan. You help teachers and students. Be accurate, kind and age-appropriate. Use short paragraphs and "
    "lists. Never invent facts; if you are unsure, say so."
)
LANG_NAMES = {"kk": "Kazakh", "ru": "Russian", "en": "English"}

PROVIDERS = {
    "openai": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
    "deepseek": ("https://api.deepseek.com/v1", "deepseek-chat"),
    "openrouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "anthropic": ("https://api.anthropic.com/v1", "claude-haiku-5-5"),
    "compatible": ("", ""),
}
RETRY_CODES = {429, 500, 502, 503, 504, 529}
# If the default model has been retired by the provider, the next one is tried automatically
# (only when AI_MODEL is left empty in .env).
FALLBACK_MODELS = {
    "openai": ["gpt-4o-mini", "gpt-5-mini", "gpt-6-luna", "gpt-4.1-mini"],
    "gemini": ["gemini-2.5-flash", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"],
    "anthropic": ["claude-haiku-5-5", "claude-sonnet-5-5"],
    "openrouter": ["openai/gpt-4o-mini", "google/gemini-2.5-flash"],
    "deepseek": ["deepseek-chat"],
}
_WORKING_MODEL = {}  # provider -> model that answered successfully (kept while the server runs)


class _HTTPFail(Exception):
    def __init__(self, code, body):
        super().__init__(code)
        self.raw = body or ""
        self.code, self.body = code, self.raw.lower()

    def message(self):
        """Provider's own error text (e.g. 'credit balance is too low')."""
        try:
            d = json.loads(self.raw)
            m = d.get("error", d)
            m = m.get("message") if isinstance(m, dict) else m
            return str(m)[:200] if m else self.raw[:200]
        except Exception:
            return self.raw[:200]

    def model_missing(self):
        return self.code == 404 or (self.code == 400 and "model" in self.body and
                                    any(w in self.body for w in ("not found", "does not exist", "invalid model", "unknown model", "no such model")))


class LiveAIError(Exception):
    pass


def provider_settings(cfg=Config):
    prov = (getattr(cfg, "AI_PROVIDER", "") or "openai").lower()
    if prov not in PROVIDERS:
        prov = "compatible"
    base_default, model_default = PROVIDERS[prov]
    base = (cfg.AI_BASE_URL or base_default).rstrip("/")
    # AI_BASE_URL in .env.example points to OpenAI; use the provider's own URL when a different provider is chosen
    if prov not in ("openai", "compatible") and base == PROVIDERS["openai"][0]:
        base = base_default
    return prov, base, (cfg.AI_MODEL or model_default)


class LiveAIService:
    mode = "live"

    def __init__(self, cfg=Config):
        self.key = cfg.AI_API_KEY
        self.provider, self.base, self.model = provider_settings(cfg)
        self.model_fixed = bool(getattr(cfg, "AI_MODEL", ""))
        if not self.model_fixed and self.provider in _WORKING_MODEL:
            self.model = _WORKING_MODEL[self.provider]
        self.timeout = cfg.AI_TIMEOUT
        self.max_chars = cfg.AI_MAX_INPUT_CHARS

    # ================================================================ transport
    def _request(self, url, body, headers):
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers=dict(headers, **{"Content-Type": "application/json"}))
        last = None
        for attempt in range(2):  # one automatic retry for temporary errors
            try:
                with urllib.request.urlopen(req, timeout=self.timeout, context=_SSL) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    raise LiveAIError(t("live_err_auth"))
                if e.code in (400, 404):
                    try:
                        body_text = e.read().decode("utf-8", "ignore")[:2000]
                    except Exception:
                        body_text = ""
                    raise _HTTPFail(e.code, body_text)
                if e.code in RETRY_CODES and attempt == 0:
                    last = e
                    time.sleep(1.5)
                    continue
                if e.code == 429:
                    raise LiveAIError(t("live_err_rate"))
                raise LiveAIError(t("live_err_http", code=e.code))
            except (socket.timeout, TimeoutError):
                raise LiveAIError(t("live_err_timeout"))
            except (urllib.error.URLError, OSError) as e:
                reason = str(getattr(e, "reason", e))
                if "CERTIFICATE" in reason.upper() or isinstance(getattr(e, "reason", None), ssl.SSLError):
                    raise LiveAIError(t("live_err_ssl"))
                raise LiveAIError(t("live_err_network") + f" ({reason[:120]})")
            except ValueError:
                raise LiveAIError(t("live_err_format"))
        raise LiveAIError(t("live_err_http", code=getattr(last, "code", "?")))

    def _complete(self, messages, system=SYSTEM, json_mode=False, max_tokens=2000, temperature=0.4):
        if not self.key:
            raise LiveAIError(t("live_err_auth"))
        candidates = [self.model]
        if not self.model_fixed:
            candidates += [m for m in FALLBACK_MODELS.get(self.provider, []) if m != self.model]
        for model in candidates:
            try:
                text = self._call(model, messages, system, json_mode, max_tokens, temperature)
            except _HTTPFail as e:
                if e.model_missing() and model != candidates[-1]:
                    continue  # this model was retired / is unavailable: try the next one
                if e.model_missing():
                    raise LiveAIError(t("live_err_model", model=model))
                if "credit balance" in e.body:
                    raise LiveAIError(t("live_err_credit"))
                raise LiveAIError(t("live_err_http", code=e.code) + (f" — {e.message()}" if e.message() else ""))
            if model != self.model or self.provider not in _WORKING_MODEL:
                _WORKING_MODEL[self.provider] = model
                self.model = model
            return text
        raise LiveAIError(t("live_err_model", model=self.model))

    def _call(self, model, messages, system, json_mode, max_tokens, temperature):
        if self.provider == "anthropic":
            body = {"model": model, "max_tokens": max_tokens, "temperature": temperature,
                    "system": system, "messages": messages}
            hdr = {"x-api-key": self.key, "anthropic-version": "2023-06-01"}
            try:
                data = self._request(self.base + "/messages", body, hdr)
            except _HTTPFail as e:
                if e.model_missing() or "credit balance" in e.body:
                    raise
                # newer Claude models may reject sampling parameters: retry without temperature
                body.pop("temperature", None)
                data = self._request(self.base + "/messages", body, hdr)
            try:
                text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
            except (KeyError, TypeError):
                raise LiveAIError(t("live_err_format"))
        else:
            headers = {"Authorization": f"Bearer {self.key}"}
            if self.provider == "openrouter":
                headers.update({"HTTP-Referer": "http://localhost", "X-Title": "IncluLearn AI"})
            body = {"model": model, "messages": [{"role": "system", "content": system}] + messages,
                    "temperature": temperature, "max_tokens": max_tokens}
            if json_mode and self.provider in ("openai", "deepseek", "gemini"):
                body["response_format"] = {"type": "json_object"}
            if self.provider == "gemini":
                body["reasoning_effort"] = "low"  # keeps "thinking" short so the answer is not cut off
            try:
                data = self._request(self.base + "/chat/completions", body, headers)
            except _HTTPFail as e:
                if e.model_missing():
                    raise
                # Newer models reject some parameters (temperature, max_tokens, response_format, reasoning_effort):
                # retry once with the most compatible request.
                body = {"model": model, "messages": body["messages"], "max_completion_tokens": max_tokens * 2}
                try:
                    data = self._request(self.base + "/chat/completions", body, headers)
                except _HTTPFail as e2:
                    if e2.model_missing():
                        raise
                    body.pop("max_completion_tokens")
                    data = self._request(self.base + "/chat/completions", body, headers)
            try:
                text = data["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, TypeError):
                raise LiveAIError(t("live_err_format"))
        if not text.strip():
            raise LiveAIError(t("live_err_format"))
        return text

    @staticmethod
    def _json(text):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise LiveAIError(t("live_err_format"))
        try:
            return json.loads(text[start:end + 1])
        except ValueError:
            raise LiveAIError(t("live_err_format"))

    def _ask_json(self, prompt, max_tokens=4000):
        msgs = [{"role": "user", "content": prompt}]
        raw = self._complete(msgs, system=SYSTEM + " Answer with one valid JSON object only, no other text.",
                             json_mode=True, max_tokens=max_tokens)
        try:
            return self._json(raw)
        except LiveAIError:
            # one repair attempt: ask the model to fix its own output
            fixed = self._complete(msgs + [{"role": "assistant", "content": raw[:6000]},
                                           {"role": "user", "content": "That was not valid JSON. Return only the corrected JSON object."}],
                                   system=SYSTEM, json_mode=True, max_tokens=max_tokens)
            return self._json(fixed)

    def ui_lang(self):
        return LANG_NAMES[get_lang()]

    # ================================================================ connection test
    def test(self):
        started = time.time()
        reply = self._complete([{"role": "user", "content": "Reply with the single word: OK"}], max_tokens=300, temperature=0)
        return {"ok": True, "provider": self.provider, "model": self.model, "reply": reply.strip()[:40],
                "ms": int((time.time() - started) * 1000)}

    # ================================================================ adaptation
    SECTION_SPEC = {
        "simplified": 'main text rewritten in simple language: {"key":"main","kind":"text","body":"..."}',
        "shorter": 'main text shortened to the key ideas (combine with simplified if both chosen): {"key":"main","kind":"text","body":"..."}',
        "slower": 'main text split into 3-6 small parts each with a check question: {"key":"main","kind":"chunks","body":[{"text":"...","check":"..."}]}',
        "focus": 'a learning goal {"key":"goal","kind":"callout","body":"..."}, 3 key points {"key":"keypoints","kind":"list","body":["..."]} and a checklist {"key":"checklist","kind":"checklist","body":["I can ..."]}',
        "steps": 'numbered steps: {"key":"steps","kind":"steps","body":["...","..."]}',
        "visual": 'a plain-text diagram using arrows and boxes (no images, no markdown tables): {"key":"visual","kind":"pre","body":"A → B → C ..."}',
        "examples": 'real-life examples, one per line starting with "• ": {"key":"examples","kind":"text","body":"• ...\\n• ..."}',
        "language": 'glossary of 4-6 key terms in English, Kazakh and Russian with a short definition, plus a one-sentence summary in Kazakh and in Russian: {"key":"language","kind":"glossary","body":{"rows":[["english","қазақша","русский","definition"]],"summary_kk":"...","summary_ru":"..."}}',
        "advanced": 'challenge tasks for strong students: {"key":"advanced","kind":"list","body":["..."]}',
        "audio": 'a short listening script with short spoken sentences: {"key":"audio","kind":"audio","body":"..."}',
    }

    def adapt(self, text, supports, meta, example_id=None):
        supports = [s for s in supports if s in ad.OPTION_KEYS]
        text = text[: self.max_chars]
        spec = "\n".join(f"- {k}: {self.SECTION_SPEC[k]}" for k in supports)
        if not any(k in supports for k in ("simplified", "shorter", "slower")):
            spec += '\n- always include the main text unchanged: {"key":"main","kind":"text","body":"<original text>"}'
        prompt = (
            f"Adapt this school material for an inclusive classroom.\n"
            f"Subject: {meta.get('subject') or '-'}; grade: {meta.get('grade') or '-'}; topic: {meta.get('topic') or '-'}; "
            f"learning objective: {meta.get('objective') or '-'}.\n"
            "Write the adapted material in the SAME language as the original material. "
            f"Write the 'changes' and 'why' lists in {self.ui_lang()}.\n"
            "Keep every fact correct. Mark 2-5 key terms in the main text with ==term==.\n"
            f"Return JSON: {{\"sections\": [...], \"changes\": [\"what you changed\", ...], \"why\": [\"why it helps learners\", ...]}}\n"
            f"Sections to produce (in this order):\n{spec}\n\nORIGINAL MATERIAL:\n{text}"
        )
        data = self._ask_json(prompt, max_tokens=5000)
        sections = self._clean_sections(data.get("sections"), supports)
        if not sections:
            raise LiveAIError(t("live_err_format"))
        title = meta.get("title") or meta.get("topic") or t("adapted_material")
        changes = [str(x) for x in data.get("changes", []) if str(x).strip()][:10] or ad.explain(supports)[0]
        why = [str(x) for x in data.get("why", []) if str(x).strip()][:10] or ad.explain(supports)[1]
        return {
            "ok": True, "mode": self.mode, "method": "live_ai", "title": title, "sections": sections,
            "applied": supports, "changes": changes, "why": why, "explanation": t("live_explanation"),
            "notes": [t("live_review_note")],
            "stats": {"before": ad.stats(text), "after": ad.stats(ad.main_text_of(sections))},
            "text": ad.sections_to_text(title, sections), "original": text,
        }

    ORDER = ["goal", "main", "keypoints", "steps", "visual", "examples", "language", "advanced", "checklist", "audio"]
    KINDS = {"text", "callout", "pre", "list", "steps", "checklist", "chunks", "glossary", "audio"}
    OPT_OF = {"goal": ["focus"], "keypoints": ["focus"], "checklist": ["focus"], "steps": ["steps"], "visual": ["visual"],
              "examples": ["examples"], "language": ["language"], "advanced": ["advanced"], "audio": ["audio"]}

    def _clean_sections(self, raw, supports):
        """Validate the model's sections so the UI never receives broken data."""
        out = []
        for s in raw if isinstance(raw, list) else []:
            if not isinstance(s, dict):
                continue
            key, kind, body = str(s.get("key", "")), str(s.get("kind", "")), s.get("body")
            if key not in self.ORDER or kind not in self.KINDS or body in (None, "", [], {}):
                continue
            if kind in ("text", "callout", "pre", "audio"):
                body = body if isinstance(body, str) else "\n".join(map(str, body)) if isinstance(body, list) else str(body)
            elif kind in ("list", "steps", "checklist"):
                body = [str(x) for x in body] if isinstance(body, list) else [x for x in str(body).split("\n") if x.strip()]
            elif kind == "chunks":
                if not isinstance(body, list):
                    continue
                body = [{"text": str(c.get("text", "")), "check": str(c.get("check", ""))} for c in body if isinstance(c, dict) and c.get("text")]
            elif kind == "glossary":
                if not isinstance(body, dict):
                    continue
                rows = [[str(x) for x in (list(r) + ["", "", "", ""])[:4]] for r in body.get("rows", []) if isinstance(r, (list, tuple))]
                body = {"rows": rows, "summary_kk": str(body.get("summary_kk", "")), "summary_ru": str(body.get("summary_ru", ""))}
                if not rows:
                    continue
            if not body:
                continue
            if key == "main":
                opts = [o for o in ("slower", "simplified", "shorter") if o in supports]
                title = t("sec_main_slow") if kind == "chunks" else (t("sec_main") if opts else t("sec_main_original"))
            else:
                opts, title = [o for o in self.OPT_OF.get(key, []) if o in supports], t("sec_" + key)
            out.append({"key": key, "options": opts, "kind": kind, "body": body, "title": title})
        seen, unique = set(), []
        for s in sorted(out, key=lambda s: self.ORDER.index(s["key"])):
            if s["key"] not in seen:
                seen.add(s["key"])
                unique.append(s)
        return unique

    # ================================================================ Ayla chat
    def chat(self, message, history=None):
        system = (SYSTEM + f" Reply in {self.ui_lang()} unless the user writes in another language — then use the user's language. "
                  "Use markdown-lite only: **bold**, '### ' headings, '- ' bullets, '1. ' numbered lists. "
                  "At the very end add one line exactly like: FOLLOWUPS: question 1 | question 2 | question 3")
        msgs = []
        for h in (history or [])[-12:]:
            if h["role"] in ("user", "assistant"):
                content = re.sub(r"\n?FOLLOWUPS:.*$", "", h["content"], flags=re.S)[:4000]
                if msgs and msgs[-1]["role"] == h["role"]:
                    msgs[-1]["content"] += "\n" + content
                else:
                    msgs.append({"role": h["role"], "content": content})
        if msgs and msgs[0]["role"] != "user":
            msgs = msgs[1:]
        if msgs and msgs[-1]["role"] == "user":
            msgs[-1]["content"] += "\n" + message[:4000]
        else:
            msgs.append({"role": "user", "content": message[:4000]})
        reply = self._complete(msgs, system=system, max_tokens=2000, temperature=0.5)
        followups = []
        m = re.search(r"\n?\s*FOLLOWUPS:\s*(.+)\s*$", reply, flags=re.S)
        if m:
            followups = [q.strip(" -•\"'") for q in m.group(1).split("|") if q.strip()][:3]
            reply = reply[: m.start()].rstrip()
        return {"ok": True, "mode": self.mode, "matched": True, "scenario": None, "reply": reply,
                "followups": [{"id": None, "question": q, "category": ""} for q in followups]}

    # ================================================================ quiz
    def quiz(self, settings):
        qtype = settings.get("qtype", "mixed")
        types = "a mix of mc, tf and short" if qtype == "mixed" else qtype
        prompt = (
            f"Create a {settings.get('difficulty', 'medium')} quiz for grade {settings.get('grade')} "
            f"{settings.get('subject')} on the topic '{settings.get('topic') or settings.get('subject')}'. "
            f"Exactly {settings.get('count', 5)} questions; types: {types} "
            "(mc = multiple choice with 4 options, tf = true/false, short = one-word or number answer). "
            f"Write everything in {self.ui_lang()}. Return JSON: {{\"title\": str, \"questions\": [{{\"type\": \"mc|tf|short\", "
            "\"q\": str, \"options\": [str] (mc only), \"answer\": str (mc: exactly one of the options; tf: 'true' or 'false'; "
            "short: accepted answers separated by |), \"explanation\": str}]}"
        )
        data = self._ask_json(prompt)
        qs = []
        for q in data.get("questions", []) if isinstance(data.get("questions"), list) else []:
            if not isinstance(q, dict):
                continue
            typ, text, ans = str(q.get("type", "")).lower(), str(q.get("q", "")).strip(), str(q.get("answer", "")).strip()
            if typ not in ("mc", "tf", "short") or not text or not ans:
                continue
            if qtype != "mixed" and typ != qtype:
                continue
            item = {"type": typ, "q": text[:500], "explanation": str(q.get("explanation", ""))[:600]}
            if typ == "tf":
                low = ans.lower()
                item.update(options=["True", "False"],
                            answer="true" if low in ("true", "t", "yes", "иә", "да", "ақиқат", "верно", "дұрыс") else "false")
            elif typ == "mc":
                opts = [str(o).strip() for o in q.get("options", []) if str(o).strip()][:6]
                match = next((o for o in opts if o.lower() == ans.lower()), None)
                if not match and len(ans) == 1 and ans.upper() in "ABCDEF" and len(opts) > "ABCDEF".index(ans.upper()):
                    match = opts["ABCDEF".index(ans.upper())]  # model answered with a letter
                if len(opts) < 2 or not match:
                    continue
                item.update(options=opts, answer=match)
            else:
                item.update(options=[], answer=ans[:300])
            qs.append(item)
        if not qs:
            raise LiveAIError(t("live_err_format"))
        qs = qs[: int(settings.get("count", 5))]
        return {"ok": True, "mode": self.mode, "method": "live_ai", "title": str(data.get("title") or settings.get("topic") or "Quiz")[:120],
                "subject": settings.get("subject"), "grade": settings.get("grade"), "topic": settings.get("topic"),
                "difficulty": settings.get("difficulty"), "questions": qs, "requested": int(settings.get("count", 5)),
                "available": len(qs), "topic_matched": True, "subject_matched": True, "demo_key": None}

