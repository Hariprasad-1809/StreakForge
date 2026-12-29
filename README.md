# StreakForge

StreakForge is a full-stack web application that helps developers stay consistent with daily LeetCode practice. It checks accepted LeetCode submissions in each user's local timezone and sends an automated email reminder after `20:00` local time when no accepted submission is recorded for the day.

- **Live App**: https://streak-forge-33fu.vercel.app

---

## Features

- **JWT Authentication**: User signup, login, protected dashboard, and automatic `401` token-expiry logout.
- **Dashboard**: Today's accepted submission status, last accepted timestamp in local timezone, reminder status, and permanent account deletion.
- **Timezone-Aware Reminder Engine**: Singleton `APScheduler` checks users every 30 minutes UTC and sends at most one reminder per local calendar day after `20:00` in the user's configured timezone.
- **Transactional Emails**: Brevo REST API for daily coding reminders and 6-digit password reset codes (10-minute expiry).
- **Support Queries**: In-app support form persisted to the database.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19 (Create React App), React Router v7, Axios, Custom CSS (`Rim` dark design system) |
| **Backend** | FastAPI, SQLAlchemy ORM, Pydantic v2, Python-Jose (JWT), Passlib (`bcrypt`) |
| **Scheduler** | APScheduler (`BackgroundScheduler`, FastAPI `lifespan` managed) |
| **Database** | PostgreSQL (Supabase via `psycopg[binary]`) / SQLite (local dev) |
| **Email Service** | Brevo Transactional Email REST API (`v3/smtp/email`) |
| **External API** | LeetCode GraphQL API |
| **Deployment** | Vercel (Frontend), Render (Backend), Supabase (PostgreSQL) |

---

## System Architecture

```mermaid
flowchart LR
    User["Developer Browser"] -->|"HTTPS"| FE["React Frontend (Vercel)"]
    FE -->|"Axios + Bearer JWT"| API["FastAPI Backend (Render)"]
    API -->|"SQLAlchemy + psycopg[binary]"| DB[("PostgreSQL (Supabase) / SQLite")]
    API -->|"GraphQL POST"| LC["LeetCode GraphQL API"]
    API -->|"REST v3/smtp/email"| Brevo["Brevo Email API"]
    SCH["APScheduler (:20, :50 UTC)"] -->|"Per-user short-lived session"| DB
    SCH -->|"Check solved today"| LC
    SCH -->|"Send reminder (>20:00 local)"| Brevo
```

---

## End-to-End Workflow

### 1. Authentication & Onboarding
1. A user signs up (`POST /signup`) with email, password (`>= 6` chars), LeetCode username, and IANA timezone (`pytz` validated).
2. Logging in (`POST /login`) issues an HS256 JWT stored in `localStorage` and attached to requests by Axios interceptors.
3. Any `401` response clears the token and logs the user out cleanly.

### 2. Dashboard Submission Check
1. Visiting `/dashboard` queries LeetCode's `recentSubmissionList` for the user's latest `Accepted` submission and converts its UTC timestamp to `user.timezone`.
2. Returns today's completion status, formatted last accepted submission timestamp, and whether a reminder email was sent today.

### 3. Automated Reminder Flow
1. FastAPI `lifespan` starts the singleton `BackgroundScheduler` once and shuts it down gracefully on exit alongside `engine.dispose()`.
2. At `:20` and `:50` UTC (`14:50 UTC` = `20:20 IST`), `check_users()` fetches user IDs, opens a short-lived DB session per user, and closes the read session before external calls.
3. If the user's local hour is `>= 20` (`8:00 PM`), no accepted submission is recorded for today, and `last_reminder_sent` is not today in their local timezone, Brevo sends the reminder email and `last_reminder_sent` is updated.

---

## Project Structure

```text
StreakForge/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py            # Auth, /dashboard, /support-query, password reset
│   │   ├── core/
│   │   │   ├── config.py            # Environment, DB pool, and CORS settings
│   │   │   ├── logging_config.py    # Privacy-safe structured logging
│   │   │   └── security.py          # Bcrypt hashing & JWT verification
│   │   ├── db/
│   │   │   └── database.py          # SQLAlchemy engine, pooling, and SessionLocal
│   │   ├── models/
│   │   │   └── models.py            # User, SupportQuery, PasswordResetCode
│   │   ├── schemas/
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── email_utils.py       # Brevo REST API email sender
│   │   │   ├── leetcode_checker.py  # LeetCode GraphQL client
│   │   │   └── scheduler.py         # Singleton APScheduler reminder job
│   │   └── main.py                  # FastAPI app & lifespan initialization
│   ├── tests/
│   │   ├── test_email_brevo.py
│   │   └── test_lifecycle_performance.py
│   ├── main.py                      # Uvicorn entrypoint
│   ├── requirements.txt
│   └── start.sh                     # Render startup script
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/axios.js             # Axios instance + auth & 401 interceptors
│   │   ├── components/
│   │   │   ├── Navbar.js
│   │   │   └── ProtectedRoute.js
│   │   ├── context/AuthContext.js
│   │   ├── pages/
│   │   │   ├── About.js
│   │   │   ├── Dashboard.js
│   │   │   ├── ForgotPassword.js
│   │   │   ├── Home.js
│   │   │   ├── Login.js
│   │   │   ├── Signup.js
│   │   │   └── Support.js
│   │   ├── styles/
│   │   │   ├── base.css
│   │   │   └── tokens.css
│   │   ├── App.css
│   │   ├── App.js
│   │   └── index.js
│   ├── .env.example
│   └── package.json
├── .env.example                     # Root backend environment template
├── .gitignore
└── README.md
```

---

## Local Setup

### 1. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example ..\.env
```

Configure `.env` at the project root (`DATABASE_URL`, `SECRET_KEY`, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME`), then start the server from `backend/`:

```powershell
python -m uvicorn main:app --reload
```

Run backend unit tests from the project root:

```powershell
python -m unittest discover -s backend\tests -v
```

### 2. Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm start
```

---

## API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Service health check |
| `POST` | `/api/run-daily-job` | `X-Cron-Secret` | Trigger daily reminder job from external cron |
| `POST` | `/signup` | No | Register a new user |
| `POST` | `/login` | No | Authenticate and receive JWT |
| `GET` | `/me` | Bearer | Current user profile |
| `GET` | `/dashboard` | Bearer | Today's LeetCode status & reminder state |
| `POST` | `/forgot-password` | No | Send 6-digit password reset code |
| `POST` | `/reset-password` | No | Reset password using code |
| `POST` | `/support-query` | No | Submit a support message |
| `DELETE` | `/delete-account` | Bearer | Permanently delete user account & data |

---

## Render Deployment & Brevo Setup

Set these environment variables in your Render backend service:

- `DATABASE_URL` — Supabase PostgreSQL connection string (`postgresql+psycopg://...`)
- `AUTO_CREATE_TABLES` — `true` on initial deploy, then `false` once tables exist
- `DB_CONNECT_TIMEOUT` — `5`
- `SECRET_KEY` — Long random JWT signing secret
- `ACCESS_TOKEN_EXPIRE_MINUTES` — `60`
- `LOG_LEVEL` — `INFO`
- `BREVO_API_KEY` — Your Brevo v3 API key (`xkeysib-...`)
- `BREVO_SENDER_EMAIL` — Verified sender email address in Brevo
- `BREVO_SENDER_NAME` — Sender display name (e.g. `StreakForge`)
- `CRON_SECRET` — Secret token for `X-Cron-Secret` header on `POST /api/run-daily-job`
- `CORS_ORIGINS` — Comma-separated allowed frontend origins

### Brevo Sender Setup
1. In Brevo, go to **Senders, Domains & Dedicated IPs → Senders** and verify `BREVO_SENDER_EMAIL`.
2. Generate a v3 API key under **SMTP & API → API Keys** (`xkeysib-...`) and set it as `BREVO_API_KEY` on Render.

---

## GitHub Actions Wake-Up Workflow

Render free-tier web services spin down after periods of inactivity. StreakForge includes [`.github/workflows/wake-render.yml`](.github/workflows/wake-render.yml) to wake the backend before the evening reminder window (it does **not** guarantee 24/7 uptime or replace APScheduler).

- **How it works**: Runs daily at **`14:44 UTC`** (**`8:14 PM IST / Asia/Kolkata`**) and sends `GET https://streakforge-backend.onrender.com/health`. It retries up to **12 times** at **15-second intervals** (20s request timeout) until it receives HTTP `200` with `{"status":"alive"}`.
- **Manual trigger**: In GitHub, open **Actions → Wake StreakForge Render Backend → Run workflow**.
- **Inspect logs**: Click any workflow run under **Actions → Wake StreakForge Render Backend** and open the **Wake Render Backend** job step to see per-attempt HTTP status codes and responses.
- **Change schedule**: Edit the UTC `cron` expression under `on.schedule` in `.github/workflows/wake-render.yml` (GitHub Actions schedules always use UTC; subtract `05:30` from IST).
