# My Brain 🧠

Personal AI assistant and life manager: finances, plans & goals, schedule, reminders, notes & ideas, wishlist, courses and reports. Chat with it in English or Egyptian Arabic and it does the work for you.

- **Frontend:** React + Vite + Tailwind (hosted on GitHub Pages)
- **Backend:** FastAPI + SQLAlchemy (hosted on Render free)
- **Database:** SQLite locally, Supabase Postgres in production
- **AI:** Groq (free) with function calling, ~20 tools
- **Reminders:** ntfy push notifications (free; Pushover optional)
- **Scheduler:** built-in locally, GitHub Actions cron in production
- **Timezone:** Africa/Cairo, week = Saturday → Friday

Setup and going online (no coding needed): see **[DEPLOY.md](DEPLOY.md)**.

---

## Run it locally

**Easiest (no setup):** double-click `start-windows.bat` (Windows) or `start-mac.command` (Mac).
It installs everything itself, asks for a password, keeps private files in `~/MyBrain-data` (outside the project), and opens http://localhost:8000. See [DEPLOY.md](DEPLOY.md) Part 1.

**Developer mode** (hot reload). You need Python 3.12 and Node 18+.

### 1. Backend (terminal 1)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # then edit .env (see below)
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Fill these in `backend/.env`:

| Variable | Where to get it |
|---|---|
| `GROQ_API_KEY` | https://console.groq.com/keys → Create API Key |
| `NTFY_TOPIC` | Any long random name, e.g. `python3 -c "import secrets; print('mybrain-' + secrets.token_hex(12))"`. Subscribe to it in the ntfy phone app. |
| `APP_PASSWORD` | Any password you want for logging in |

### 2. Frontend (terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and log in with `APP_PASSWORD`.

### 3. Tests

```bash
cd backend && .venv/bin/python -m pytest -q
```

---

## Try the assistant

- `I spent 350 EGP on Uber today`
- `صرفت 120 جنيه غدا امبارح`
- `Remind me to study Odoo tomorrow at 8 PM`
- `How much did I spend this month?`
- `Organize my schedule for today`
- `Create a big plan for learning AI automation and divide it into smaller plans`
- `Add a new laptop to my wishlist`
- `My salary arrives on the 25th of every month` (it remembers this)

Every action shows a ✓ card in the chat with an **Undo** button.

---

## How it works

```
frontend/src/pages/        one page per section
frontend/src/components/   layout, chat panel, charts, UI kit
backend/app/services/      ALL business logic (used by both the REST API and the AI)
backend/app/routers/       thin REST endpoints
backend/app/ai/            agent loop, system prompt, tools
backend/app/jobs/tick.py   reminders + weekly/monthly reports (idempotent)
.github/workflows/         Pages deploy, 10-min cron tick, daily encrypted backup
scripts/run_local.py       first-run setup + local server (used by the start files)
scripts/make_zip.py        builds the website and creates my-brain.zip to hand over
scripts/deploy_github.py   advanced: deploy to a GitHub repo with a token instead of GitHub Desktop
```

**Data & memory**
1. Postgres/SQLite is the single source of truth. The AI never adds up money itself; it calls `finance_summary`, which runs SQL.
2. Times are stored in UTC and shown in Cairo time.
3. Assistant memory: last 16 chat messages + long-term facts (`memory_facts`, editable in Settings) + `global_search` across all your data.

**Automation**
- Reminders → ntfy push notification when due.
- Weekly report every Friday 21:00 (Sat–Fri week), monthly report on the 1st at 09:00. Both get an AI summary and a push notification.
- Daily encrypted backup (production).
