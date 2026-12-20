# 🚀 StreakForge

StreakForge is a full-stack web application that helps developers stay consistent with daily LeetCode problem solving. It tracks accepted LeetCode submissions in each user's local timezone and sends automated email reminders when no accepted submission is found for the day.

Website: https://streak-forge-33fu.vercel.app

---

## ✨ Features

- 🔐 **JWT Authentication** — Signup, Login, Protected Dashboard, and auto-logout on expired tokens
- 📊 **Live LeetCode Dashboard** — Tracks today's accepted submission status, last accepted submission time, and reminder status
- ⏰ **Timezone-Aware Reminder Engine** — APScheduler checks users after `20:00` local time and sends one reminder per day if unsolved
- 📧 **Transactional Emails** — Powered by Brevo REST API for daily reminders and password reset codes
- 🔑 **Password Reset Flow** — 6-digit expiring reset codes via email
- 📩 **Support Queries** — In-app support form stored in the database
- ❌ **Account Deletion** — Permanent deletion of user profile, reset codes, and support queries

---

## 🛠 Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19 (Create React App), React Router v7, Axios, Custom CSS |
| **Backend** | FastAPI, SQLAlchemy ORM, Pydantic v2, Python-Jose (JWT), Passlib (bcrypt) |
| **Scheduler** | APScheduler (`BackgroundScheduler`) |
| **Database** | PostgreSQL (Supabase) / SQLite |
| **Email Service** | Brevo Transactional Email REST API |
| **External API** | LeetCode GraphQL API |
| **Deployment** | Vercel (Frontend), Render (Backend), Supabase (Database) |

---

## 📁 Project Structure

```text
StreakForge/
├── backend/
│   ├── app.db                       # Local SQLite database (when using SQLite)
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py            # FastAPI endpoints
│   │   ├── core/
│   │   │   ├── config.py            # Environment & CORS configuration
│   │   │   └── security.py          # Password hashing & JWT auth
│   │   ├── db/
│   │   │   └── database.py          # SQLAlchemy engine & session setup
│   │   ├── models/
│   │   │   └── models.py            # ORM models (User, SupportQuery, PasswordResetCode)
│   │   ├── schemas/
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── email_utils.py       # Brevo REST API email sender
│   │   │   ├── leetcode_checker.py  # LeetCode GraphQL submission checker
│   │   │   └── scheduler.py         # APScheduler reminder job
│   │   └── main.py                  # FastAPI app & lifespan initialization
│   ├── main.py                      # Uvicorn entrypoint (re-exports app)
│   ├── requirements.txt
│   └── start.sh
├── .env.example                     # Root backend environment template
├── frontend/
│   ├── public/
│   └── src/
│       ├── api/
│       │   └── axios.js             # Axios instance + auth/401 interceptors
│       ├── components/
│       │   ├── Navbar.js
│       │   └── ProtectedRoute.js
│       ├── context/
│       │   └── AuthContext.js       # Auth state provider
│       ├── pages/
│       │   ├── About.js
│       │   ├── Dashboard.js
│       │   ├── ForgotPassword.js
│       │   ├── Home.js
│       │   ├── Login.js
│       │   ├── Signup.js
│       │   └── Support.js
│       ├── App.css
│       ├── App.js
│       ├── App.test.js
│       └── index.js
│   ├── package.json
│   └── .env.example
└── README.md
```

---

## ⚙️ Local Setup

### 1. Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

- **Windows**: `venv\Scripts\activate`
- **Linux / macOS**: `source venv/bin/activate`

Install dependencies and configure environment variables (at the project root `.env`):

```bash
pip install -r requirements.txt
cp ../.env.example ../.env
```

Edit `.env` at the project root with your `DATABASE_URL`, `SECRET_KEY`, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, and `BREVO_SENDER_NAME`, then run from `backend/`:

```bash
uvicorn main:app --reload
```

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm start
```

---

## 📡 API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Health check |
| `POST` | `/signup` | No | Register a new user |
| `POST` | `/login` | No | Authenticate and receive JWT |
| `GET` | `/me` | Bearer | Current user profile |
| `GET` | `/dashboard` | Bearer | Today's LeetCode status & reminder state |
| `POST` | `/forgot-password` | No | Send 6-digit password reset code |
| `POST` | `/reset-password` | No | Reset password using code |
| `POST` | `/support-query` | No | Submit a support message |
| `DELETE` | `/delete-account` | Bearer | Permanently delete user account |

---

## 🚀 Render Deployment & Brevo Setup

Set these environment variables in your Render backend service:

- `DATABASE_URL` — PostgreSQL (Supabase) connection string
- `SECRET_KEY` — Long random JWT signing secret
- `ACCESS_TOKEN_EXPIRE_MINUTES` — `60`
- `LOG_LEVEL` — `INFO`
- `BREVO_API_KEY` — Your Brevo API key
- `BREVO_SENDER_EMAIL` — Verified sender email address in Brevo
- `BREVO_SENDER_NAME` — Sender display name (e.g. `StreakForge`)
- `CORS_ORIGINS` — Comma-separated allowed frontend origins

### Brevo Sender Setup
1. In Brevo, go to **Senders, Domains & Dedicated IPs → Senders** and verify your `BREVO_SENDER_EMAIL` address.
2. Generate an API key under **SMTP & API → API Keys** and set it as `BREVO_API_KEY` on Render.
