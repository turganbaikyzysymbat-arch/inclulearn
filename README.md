# IncluLearn AI 5.0

Green edition: forest-green sidebar, lime highlights, Montserrat headings + Inter text (both support Kazakh letters).

**Learning Without Limits.** · *Әр оқушыға қолжетімді білім.*

An inclusive education platform for teachers and students: **TEACH** (teacher tools), **LEARN** (student learning) and **AYLA AI** (educational assistant). Interface in Kazakh, Russian and English.

---

## 0. Fastest start (macOS, double-click)

1. **`Start_IncluLearn.command`** — double-click. The first time it installs everything (1–2 min) and opens the site in the browser. If macOS says the file is from an unidentified developer: right-click → **Open** → **Open**.
2. **`AI_Kilt_Kosu.command`** — double-click, choose the provider (1 = Gemini), paste the API key. Then close the first window and double-click `Start_IncluLearn.command` again.
3. The terminal window shows **`AI: ✓ ЖҰМЫС ІСТЕЙДІ / OK`** if the key works, or the exact error.

Windows: `start_windows.bat` and `set_ai_key_windows.bat`.

## 1. Quick start (macOS)

```bash
unzip IncluLearn_AI_5.0.zip
cd IncluLearn_AI_5.0
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Open **http://127.0.0.1:5000** in your browser.

**Port 5000 is busy?** On macOS, AirPlay Receiver often uses port 5000. Start on another port:

```bash
PORT=5050 python3 app.py      # then open http://127.0.0.1:5050
```

(Or turn off *System Settings → General → AirDrop & Handoff → AirPlay Receiver*.)

Stop the server with `Ctrl + C`.

## 2. Demo accounts

On first start the app creates sample data (one teacher, six students, two classes, tasks and results) so every page has content. On the login page, "Quick login" fills in an account.

| Role | Email | Password |
|---|---|---|
| Teacher | teacher@inclulearn.local | Demo123! |
| Student | student@inclulearn.local | Demo123! |
| Administrator | admin@inclulearn.local | Admin123! |

Change the admin password after the first login (Profile → Change password). Before using the platform with real classes, the administrator can remove all sample data in one click (Dashboard → System → Remove sample data); sample rows are marked `is_demo=1` in the database. Set `SEED_DEMO_DATA=false` in `.env` to never create it.

## 3. DEMO MODE and LIVE AI MODE

The app checks for an API key at start:

* **No key → DEMO MODE.** No "DEMO" labels are shown in the interface (by request); the mode is visible only in Settings and on the admin dashboard, and every result is stored with `mode=demo` in the database. AI features work with:
  * **15 complete adaptation examples**: 12 in English (Maths ×2, Informatics ×2, Biology ×2, History, Geography, Physics, Chemistry, English, Natural Science), 2 in Kazakh, 1 in Russian. Each has prepared text for all 10 support options, so different combinations give different results.
  * **Local rule-based adaptation** for your own text or uploaded files: headings detected, long sentences split, difficult words replaced with plain words in English, Russian and Kazakh, key terms extracted, an offline dictionary of 75+ school terms (KK/RU/EN). It is labelled "local rules — not AI".
  * **11 Ayla AI scenarios** with full answers in Kazakh, Russian and English. Matching understands word endings ("алгоритмдер", "дробями") and Ayla answers in the language you wrote in. Unknown questions get an honest "this is a demo" reply with suggestions.
  * **15 prepared quizzes** (7 subjects; 2 in Kazakh, 1 in Russian — the interface language is preferred).
  * Uploaded files are never sent outside.
* **Key present → LIVE AI MODE.** The same pages call a real model. No redesign is needed.

### Enable LIVE AI later

1. Copy the settings file: `cp .env.example .env`
2. Open `.env` and fill in two lines (examples):

| Provider | `AI_PROVIDER` | `AI_MODEL` (optional) |
|---|---|---|
| OpenAI | `openai` | `gpt-4o-mini` |
| Google Gemini | `gemini` | `gemini-2.5-flash` |
| Anthropic Claude | `anthropic` | `claude-haiku-5-5` |
| DeepSeek | `deepseek` | `deepseek-chat` |
| OpenRouter | `openrouter` | `openai/gpt-4o-mini` |
| Any OpenAI-compatible server | `compatible` + `AI_BASE_URL` | your model |

```
AI_MODE=auto
AI_PROVIDER=openai
AI_API_KEY=your-key-here
```

3. Restart `python3 app.py`. A green **LIVE AI** badge appears.
4. Open **Settings → Test AI connection** (or Admin dashboard). It sends one tiny request and shows the provider, model and response time.

**What changes in LIVE mode (same pages, no redesign):**
* Adaptation Studio: the model returns structured sections (goal, main text, steps, diagram, examples, KK/RU/EN glossary, challenge tasks, audio script…). The server validates every section before showing it, so the comparison view, "What changed / Why", editing, saving and assigning all work the same way. The adapted text keeps the language of the original.
* Ayla AI answers any question in the user's language, keeps the conversation history and suggests 3 follow-up questions.
* Quiz Generator: the server checks every question (multiple-choice answer must be one of the options, true/false normalised, broken questions dropped).

**If the AI fails** (wrong key, wrong model name, no internet, timeout, provider limit, invalid answer) the page shows a clear message, and a button **"Show the demo version instead"** gives the labelled demo result. Temporary provider errors are retried once automatically; invalid JSON gets one automatic repair attempt.

**Test LIVE mode without a key:** `tests/mock_ai_server.py` is a fake provider.
```
python3 tests/mock_ai_server.py 8765
AI_PROVIDER=compatible AI_BASE_URL=http://127.0.0.1:8765/v1 AI_API_KEY=test python3 app.py
```

## 4. Features

**Teacher:** dashboard with real statistics · My Classes (create/edit/delete, join codes, add/remove students, progress) · My Materials (upload PDF/DOCX/TXT/PPTX, preview, edit, delete, download, version history and compare) · **AI Adaptation Studio** · AI Quiz Generator (preview, edit, delete questions, save, assign, results) · Assignments (material / quiz / homework, whole class or one student, due date, criteria) · Assessment (grade + feedback) · Analytics · Ayla AI · Profile · Settings.

**AI Adaptation Studio:** upload with local text extraction and review, text editor, gallery of 12 examples, "My materials" source, subject/grade/topic/objective, 10 support cards (Simplified Language, Shorter Text, Step-by-Step, Visual Structure, Additional Examples, Focus Support, Language Support, Slower Pace, Advanced Difficulty, Audio Support) with counter and "recommended" marks, loading animation, side-by-side Original vs Adapted with highlighted terms, statistics (words, words per sentence), **What changed? / Why? / Which options?**, and buttons: Preview, Edit, Copy, Download TXT, Download PDF, Compare Versions (word diff), Listen, Save Material, Assign to Student, Assign to Class.

**Student:** dashboard (greeting, avatar, today's tasks, subjects, progress ring, points, streak, 6 badges, recommendations) · join classes by code · read materials (listen, focus mode, PDF) · homework answers · quizzes with automatic scoring and explanations · grades and teacher feedback · progress charts · Ayla AI.

**Administrator:** statistics from the database · user management (create, change role, disable, reset password, delete) · all classes · feedback management (new/resolved/delete) · platform analytics (activity by role, last 14 days) · remove/add demo data.

**Accessibility (WCAG 2.2 AA principles):** panel on every page (button with the accessibility icon or `Alt + A`): text size, high contrast, reduced motion (also follows the system setting), reading-friendly font, extra line spacing, read page aloud. Skip link, visible focus rings, labelled forms, keyboard-operable tabs/cards/dialogs, `aria-live` notifications, responsive layout.

**Languages:** Kazakh (default), Russian, English for all interface text. Demo content is in English with Kazakh/Russian glossaries and summaries; several Ayla answers are fully in Kazakh/Russian.

## 5. Security

Password hashing (Werkzeug scrypt) · CSRF tokens on every form and API call · role-based access on every route (students see only their own classes and assignments; teachers only their own classes, materials and submissions) · session fixation protection, HttpOnly + SameSite cookies, auto-generated secret key in `instance/` · upload checks: extension, file signature, 12 MB limit, random file names · login and AI rate limits (stored in the database, so they survive restarts) · parameterised SQL only · API key only in `.env`.

## 6. Database and migrations

SQLite file `inclulearn.db`. Migrations are SQL files in `migrations/` and run automatically at start:

* `0001_base_v4.sql` — the 4.1 schema (recognises old databases)
* `0002_v5_schema.sql` — new tables (classes, quizzes, lesson plans, Ayla history, activity log, versions) and new columns
* `0003_rate_limit.sql` — rate-limit table

**Upgrading from 4.1:** copy your old `inclulearn.db` into the new folder before the first start. Before migrating a database that has data, the app writes a backup to `backups/inclulearn.db.<date>.bak`. Existing users, materials and submissions are kept. Database files are never deleted. As requested, the ready-made `textbooks` table is removed (teacher uploads in `materials` are kept). Old 4.1 assignments had no class, so they stay visible to their teacher but not to students until re-assigned to a class.

The project uses Python's built-in `sqlite3` with a small helper layer (no SQLAlchemy) to keep the 4.1 structure and avoid extra dependencies.

## 7. Project structure

```
app.py                  Flask app factory, run entry
core/                   config, db + migrations, security (CSRF, RBAC, uploads), i18n + translations, icons, seed, helpers
blueprints/             auth, main, classes, materials, studio, quizzes, lessons, assignments, analytics, ayla, admin
services/
  ai_service.py         chooses DEMO or LIVE (single entry point for all AI features)
  demo_service.py       demo implementation (no network)
  live_ai_service.py    OpenAI-compatible implementation
  adaptation_service.py support options, prepared + rule-based adaptation
  quiz_service.py       quiz selection and scoring
  extraction_service.py local PDF/DOCX/TXT/PPTX text extraction
demo_data/              12 adaptation examples, 11 Ayla scenarios, 15 quizzes
migrations/             SQL migrations
templates/ static/      UI (CSS design system, vanilla JS, SVG icons, DejaVu fonts for PDF)
tests/                  pytest suite
```

## 8. Tests

```bash
python3 -m pytest -q
```

37 tests. `tests/test_app.py` covers authentication, password hashing, CSRF, role permissions and student isolation, every page for all roles, three languages, all 15 examples with different option combinations, all 10 support options, file extraction and fake-file rejection, save/assign, all Ayla scenarios, quiz generate → assign → take → score, submissions and grading, classes, admin users and safe migration of a 4.1 database. `tests/test_live_mode.py` runs LIVE mode against the mock provider (OpenAI-compatible **and** Anthropic formats): connection test, structured adaptation, quiz answer validation, Ayla history and follow-ups, and error cases (wrong key, invalid answer, timeout) with the demo fallback.

## 9. Production

```bash
waitress-serve --host=0.0.0.0 --port=8000 app:app
```

Set `SECRET_KEY` and `SESSION_COOKIE_SECURE=true` behind HTTPS.

## Notes

* Text-to-speech uses the browser's built-in voices. If the computer has no Kazakh voice, a Russian voice reads the text and a message explains how to add a voice (Mac: System Settings → Accessibility → Spoken Content).
* Scanned PDFs (images only) contain no text and there is no OCR; the app says so clearly. Use a scanner app's "text recognition" first, or paste the text.
* Uploaded PDFs can be previewed inside the material page.
* Old 4.1 assignments without a class are marked "no class"; open one and attach a class so students can see it.
* The Plus Jakarta Sans font loads from Google Fonts when online; offline, the system font is used.

## Render-ге жариялау (Deploy to Render)

1. Жобаны GitHub репозиторийіне салыңыз (`.env`, `inclulearn.db` салынбайды — `.gitignore`).
2. render.com → **New → Blueprint** → репозиторийді таңдаңыз. `render.yaml` бәрін өзі баптайды.
3. Сұралғанда **AI_API_KEY** өрісіне кілтті енгізіңіз (Anthropic `sk-ant-...`). Басқа провайдер болса, Environment-те `AI_PROVIDER` өзгертіңіз (gemini / openai / deepseek / openrouter).
4. **Apply** → 3–5 минуттан кейін сайт `https://inclulearn-ai.onrender.com` сияқты сілтемеде ашылады.

Ескерту: тегін жоспарда (Free) сайт 15 минут қолданылмаса ұйықтайды (алғашқы ашылуы ~1 минут), ал қайта іске қосылғанда SQLite деректері (жаңа материалдар, тапсырмалар) өшеді — демо аккаунттар мен мысалдар өздігінен қайта жасалады. Деректер сақталуы үшін ақылы жоспарда Disk қосып, `DATABASE_PATH=/var/data/inclulearn.db`, `UPLOAD_FOLDER=/var/data/uploads` қойыңыз.
