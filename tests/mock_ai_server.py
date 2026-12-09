"""A fake AI provider for testing LIVE AI MODE without a real API key.

It speaks both the OpenAI Chat Completions API (/v1/chat/completions) and the
Anthropic Messages API (/v1/messages) and returns realistic, well-formed
answers. It is used by tests/test_live_mode.py and can be run by hand:

    python3 tests/mock_ai_server.py 8765
    # .env:  AI_MODE=auto  AI_PROVIDER=compatible  AI_BASE_URL=http://127.0.0.1:8765/v1  AI_API_KEY=test

Special keys: "bad-key" → HTTP 401, "slow-key" → waits longer than the timeout,
"junk-key" → returns text that is not JSON.
"""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def adapt_answer(prompt):
    sections = [{"key": "main", "kind": "text", "body": "An ==algorithm== is a list of clear steps. The steps solve a problem."}]
    if '"key":"goal"' in prompt:
        sections += [{"key": "goal", "kind": "callout", "body": "I can explain what an algorithm is."},
                     {"key": "keypoints", "kind": "list", "body": ["Steps are clear", "It always ends", "It solves a problem"]},
                     {"key": "checklist", "kind": "checklist", "body": ["I can give an example"]}]
    if '"kind":"chunks"' in prompt:
        sections[0] = {"key": "main", "kind": "chunks", "body": [{"text": "An algorithm is a list of steps.", "check": "What is a step?"},
                                                               {"text": "It always ends.", "check": "Why must it end?"}]}
    if '"key":"steps"' in prompt:
        sections.append({"key": "steps", "kind": "steps", "body": ["Understand the problem", "Write the steps", "Check the result"]})
    if '"key":"visual"' in prompt:
        sections.append({"key": "visual", "kind": "pre", "body": "PROBLEM → STEPS → RESULT"})
    if '"key":"examples"' in prompt:
        sections.append({"key": "examples", "kind": "text", "body": "• A recipe\n• Brushing teeth"})
    if '"key":"language"' in prompt:
        sections.append({"key": "language", "kind": "glossary", "body": {"rows": [["algorithm", "алгоритм", "алгоритм", "steps"]],
                                                                         "summary_kk": "Алгоритм — қадамдар.", "summary_ru": "Алгоритм — шаги."}})
    if '"key":"advanced"' in prompt:
        sections.append({"key": "advanced", "kind": "list", "body": ["Write an algorithm for sorting three numbers."]})
    if '"key":"audio"' in prompt:
        sections.append({"key": "audio", "kind": "audio", "body": "An algorithm is a list of steps."})
    sections.append({"key": "unknown", "kind": "text", "body": "this invalid section must be dropped"})
    return json.dumps({"sections": sections, "changes": ["Sentences were shortened."], "why": ["Easier to read."]})


def answer_for(messages, system=""):
    prompt = messages[-1]["content"] if messages else ""
    if "Reply with the single word" in prompt:
        return "OK"
    if "Adapt this school material" in prompt:
        return "```json\n" + adapt_answer(prompt) + "\n```"
    if "quiz" in prompt and "questions" in prompt:
        return json.dumps({"title": "Mock quiz", "questions": [
            {"type": "mc", "q": "2 + 2 = ?", "options": ["3", "4", "5", "6"], "answer": "B", "explanation": "Two plus two is four."},
            {"type": "tf", "q": "The Sun is a star.", "answer": "True", "explanation": "Yes."},
            {"type": "short", "q": "Capital of Kazakhstan?", "answer": "Astana|Астана", "explanation": "Astana."},
            {"type": "mc", "q": "Broken question", "options": ["a"], "answer": "z"},
        ]})
    if "lesson plan" in prompt:
        return json.dumps({"title": "Mock lesson", "objectives": ["Explain the topic", "Give an example"], "introduction": "(5 min) Hook",
                           "explanation": "(10 min) Explain", "teacher_activities": "(10 min) Model", "student_activities": "(15 min) Practise",
                           "assessment": "Exit ticket (5 min)", "differentiation": "Support / Core / Challenge", "homework": "Read p. 10"})
    return "### Mock answer\nHere is a **helpful** reply from the mock AI.\n- point one\nFOLLOWUPS: Tell me more | Give an example | Make a quiz"


RETIRED = {"gemini-2.5-flash", "retired-model"}   # behave like a model the provider has shut down
STRICT = {"gemini-3.5-flash"}                      # behave like a newer model that rejects old parameters


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        key = self.headers.get("x-api-key") or (self.headers.get("Authorization") or "").replace("Bearer ", "")
        if key == "bad-key":
            return self._send(401, {"error": "invalid key"})
        if key == "slow-key":
            time.sleep(5)
        if self.path.endswith("/messages"):
            text = "not json at all" if key == "junk-key" else answer_for(data["messages"], data.get("system", ""))
            return self._send(200, {"content": [{"type": "text", "text": text}]})
        model = data.get("model", "")
        if model in RETIRED:
            return self._send(404, {"error": {"message": f"The model `{model}` does not exist"}})
        if model in STRICT and any(k in data for k in ("temperature", "max_tokens", "reasoning_effort", "response_format")):
            return self._send(400, {"error": {"message": "Unsupported parameter: 'temperature'"}})
        if self.path.endswith("/chat/completions"):
            msgs = [m for m in data["messages"] if m["role"] != "system"]
            text = "not json at all" if key == "junk-key" else answer_for(msgs)
            return self._send(200, {"choices": [{"message": {"role": "assistant", "content": text}}]})
        self._send(404, {"error": "unknown path"})


def start(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    s = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"Mock AI on http://127.0.0.1:{s.server_address[1]}/v1")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
