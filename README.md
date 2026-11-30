# FocusSync — Real-Time Collaborative Pomodoro Platform

Built by **Dipali Patil**.

FocusSync is a production-ready, real-time collaborative Pomodoro timer built for up to **5 simultaneous participants** per session. Participants on different devices and networks share one server-authoritative Pomodoro timer with instant Socket.IO synchronization, automatic break transitions, distraction-free running mode, real-time focus progress tracking, optional user accounts with personal dashboard/history, email/SMS password recovery, and light/dark themes.

---

## Hosted Website & Hosting Details

- **Live Hosted URL**: [https://focussync-real-time-collaborative.onrender.com/](https://focussync-real-time-collaborative.onrender.com/)
- **Source Repository**: [https://github.com/Dipali-Patil-11/FocusSync-Real-Time-Collaborative-Pomodoro.git](https://github.com/Dipali-Patil-11/FocusSync-Real-Time-Collaborative-Pomodoro.git)
- **Where It Is Hosted**:
  - **Web Application Server**: **Render Web Service** (Python + Gunicorn `gthread` worker, configured via `render.yaml` and `Procfile`, health check at `/api/health`)
  - **Production Database**: **Supabase PostgreSQL** (PostgreSQL 15+ connected over TLS via `psycopg[binary]`, auto-initialized and upgraded on startup via `database/schema.sql`)
  - **24/7 Keep-Alive (Free Tier)**: **UptimeRobot** HTTP monitor pinging `/api/health` every 5 minutes so the Render free instance stays awake without cold-start delays
  - **Search Indexing**: **Google Search Console** verified via `GOOGLE_SITE_VERIFICATION` HTML meta tag with `/sitemap.xml` submitted
  - **Local / Development Storage**: Automatic thread-safe **In-Memory Fallback** (`MemoryRepository`) when `DATABASE_HOST` is omitted in local dev (`FLASK_DEBUG=True`)

> **Hosting Note**: Render's free tier spins down services after 15 minutes of inactivity (showing `"SERVICE WAKING UP"`). Keeping an **UptimeRobot** 5-minute monitor on `/api/health` (with only this service on the Render account) keeps it responsive 24/7 within Render's 750 free hours/month. For larger traffic, upgrade to an always-on plan or Docker VPS behind Cloudflare with a custom domain (`PUBLIC_BASE_URL`).

---

## Table of Contents

1. [Features](#features)
2. [Tools, Software & Tech Stack](#tools-software--tech-stack)
3. [Project Structure (Which File Does What)](#project-structure-which-file-does-what)
4. [How to Start Locally](#how-to-start-locally)
5. [How to Run with Docker](#how-to-run-with-docker)
6. [How to Deploy to Production (Render + Supabase + SEO)](#how-to-deploy-to-production-render--supabase--seo)
7. [API Endpoints & Socket.IO Events](#api-endpoints--socketio-events)
8. [Automated Testing](#automated-testing)
9. [Environment Variables Reference](#environment-variables-reference)

---

## Features

- **Multi-Participant Sessions (Up to 5 People)**:
  - Dedicated 6-character session codes (`session_code`) and invite links (`https://<origin>/session/<code>`).
  - Automatic slot assignment (`1–5`) with slot recycling when participants leave.
  - Strict capacity enforcement (`409 FULL` / `session_capacity_reached` modal for a 6th joiner).
- **Server-Authoritative Real-Time Timer**:
  - Server stores master timestamps (`started_at`, `target_end_time`, `duration`, `remaining_seconds`).
  - Clients render smooth 60fps countdowns and SVG progress rings using server clock offset synchronization.
  - Duplicate `timer_complete` guard prevents multiple connected clients from double-completing the same run.
- **Smart Pomodoro Cycle & Direct Break Auto-Start**:
  - Automatically transitions `FOCUS` → `SHORT_BREAK`, and triggers `LONG_BREAK` after every `long_break_interval` focus sessions (default `4`, customizable `2–8` in Settings).
  - `auto_start` defaults to `True` so breaks start running directly after each focus session (can be toggled per session in Settings).
- **Distraction-Free Running Mode**:
  - When the timer enters `RUNNING`, the header navbar, notification pill, mode badge, session counter, Reset/Skip buttons, and side column cards automatically disappear, leaving only the centered countdown ring and **Pause** button. Everything restores immediately on Pause or Reset.
- **Focus Progress Tracker**:
  - Tracks live `total_focus_sessions`, `completed_sessions` in the current cycle, `total_focus_time_seconds`, and `total_completed_cycles`.
- **User Accounts, Personal Dashboard, History & Password Reset**:
  - Guests can join and collaborate immediately without signing up; registered users also get `/dashboard` (aggregate focus stats + recent sessions) and `/history` (paginated history table).
  - Optional mobile number (`phone_number`) on registration; login with **username, email, or mobile number**.
  - **Forgot / Reset Password** via 6-digit verification code sent by **Email (SMTP)** or **Mobile SMS (Twilio)** (15-minute expiry, hashed OTP storage, 5-attempt lockout, generic non-enumerating responses).
- **Notifications, Synthesized Audio & Theme System**:
  - Web Audio API synthesized tones (no external MP3 files) + Bootstrap toast notifications with `event_id` deduplication and per-user sound toggle.
  - Dark & Light theme switcher with anti-flash boot script and `localStorage` persistence.
- **Production Security & SEO**:
  - Double-submit cookie CSRF protection on mutating HTTP endpoints, sliding-window IP rate limiting, PBKDF2-SHA256 password hashing, security headers, `/robots.txt`, `/sitemap.xml`, canonical URLs, Open Graph/Twitter cards, `WebApplication` JSON-LD schema, and `noindex` on private/session routes.

---

## Tools, Software & Tech Stack

| Layer | Tools & Software |
| :--- | :--- |
| **Language & Runtime** | Python 3.10+ (3.11 in Docker) |
| **Web & Real-Time Framework** | Flask 3.0+, Flask-SocketIO 5.3+, `simple-websocket`, Werkzeug (`ProxyFix`, PBKDF2 hashing) |
| **Production WSGI Server** | Gunicorn 21.2+ (`gthread` worker on Linux/Render/Docker) |
| **Database & Driver** | PostgreSQL 15+ (Supabase in production), Psycopg 3 (`psycopg[binary]`), Thread-Safe `MemoryRepository` fallback |
| **Frontend UI** | HTML5 (Jinja2), Vanilla CSS3 (custom design tokens), Vanilla JavaScript, Bootstrap 5.3.2, Socket.IO JS Client 4.7.4, SVG Ring, Web Audio API |
| **Email & SMS Reset Delivery** | Python `smtplib` (SMTP TLS email), Twilio REST API (`urllib.request`, no extra SDK required) |
| **Containerization & Hosting** | Docker, Docker Compose (`postgres:15-alpine`), Render (`render.yaml`, `Procfile`), Supabase, UptimeRobot, Google Search Console |
| **Testing** | Pytest 8+, `requests`, `python-socketio` |

---

## Project Structure (Which File Does What)

```text
FocusSync/
├── run.py                                  # App entry point; creates WSGI `app` & runs local SocketIO dev server
├── requirements.txt                        # Python dependencies (Flask, SocketIO, Psycopg, Gunicorn on Linux, Pytest)
├── Procfile                                # Platform process command using Gunicorn (`gthread`, 1 worker, 16 threads)
├── render.yaml                             # Render Blueprint config (build/start commands, env vars, /api/health check)
├── Dockerfile                              # Python 3.11-slim container image running Gunicorn
├── docker-compose.yml                      # Local multi-container stack: `web` + `db` (postgres:15-alpine)
├── .env.example                            # Template for environment variables (DB, SMTP, Twilio, SEO, cookies)
├── .gitignore                              # Excludes venv, caches, .env, *.db
├── README.md                               # Project documentation
│
├── database/
│   ├── schema.sql                          # Idempotent PostgreSQL schema + safe ALTER/constraint upgrades for existing DBs
│   └── init_db.py                          # Connects to PostgreSQL/Supabase on startup and executes schema.sql
│
├── app/
│   ├── __init__.py                         # Flask app factory, ProxyFix, DB init, blueprints, SocketIO & security headers
│   ├── config.py                           # Loads env vars (DB, SECRET_KEY, cookies, SMTP, Twilio, CORS, SEO verification, defaults)
│   │
│   ├── models/
│   │   ├── session.py                      # `Session` dataclass & 6-character `generate_session_code()`
│   │   ├── participant.py                  # `Participant` dataclass (slot 1–5, token, sid, user_id, online status)
│   │   ├── timer.py                        # `TimerState` dataclass & server-authoritative remaining-time math
│   │   ├── settings.py                     # `SessionSettings` dataclass (durations, interval, auto_start=True, sound)
│   │   ├── user.py                         # `User` and `PasswordResetToken` dataclasses
│   │   └── history.py                      # `UserSessionHistory` dataclass (per-user session/cycle metrics)
│   │
│   ├── repositories/
│   │   ├── base.py                         # Abstract `BaseRepository` interface for storage backends
│   │   ├── memory_repo.py                  # Thread-safe in-memory repository (`RLock`) for local dev & tests
│   │   └── postgres_repo.py                # PostgreSQL / Supabase repository implementation via `psycopg`
│   │
│   ├── services/
│   │   ├── session_service.py              # Session creation, joining, reconnection, 5-seat capacity & slot recycling
│   │   ├── timer_service.py                # Shared class-locked timer lifecycle, Pomodoro cycle & tracker updates
│   │   ├── presence_service.py             # Online/offline participant presence tracking by token & socket SID
│   │   ├── settings_service.py             # Validates & persists session durations, intervals, and preferences
│   │   ├── auth_service.py                 # Registration, login (username/email/phone), forgot & reset password OTP logic
│   │   ├── reset_delivery_service.py       # Sends 6-digit password reset codes via SMTP Email or Twilio SMS
│   │   └── history_service.py              # Records user joins/leaves, credits focus runs, aggregates dashboard stats
│   │
│   ├── routes/
│   │   ├── main_routes.py                  # HTML pages (`/`, `/dashboard`, `/history`, `/session/<code>`) + `/robots.txt`, `/sitemap.xml`
│   │   └── api_routes.py                   # REST JSON APIs (`/api/health`, `/api/auth/*`, `/api/user/*`, `/api/sessions/*`), CSRF & rate limits
│   │
│   ├── sockets/
│   │   ├── session_events.py               # SocketIO handlers: `join_session`, `leave_session`, `request_sync`
│   │   ├── timer_events.py                 # SocketIO handlers: start, pause, resume, reset, skip, mode, complete, settings
│   │   └── presence_events.py              # SocketIO `connect` and `disconnect` offline presence broadcasts
│   │
│   ├── utilities/
│   │   ├── constants.py                    # `TimerMode`, `TimerStatus` enums & `MAX_PARTICIPANTS = 5`
│   │   ├── db.py                           # Selects PostgreSQL or In-Memory repository on startup (`get_repository`)
│   │   ├── logger.py                       # Structured stdout logger setup
│   │   ├── rate_limiter.py                 # Thread-safe sliding-window IP rate limiter decorator
│   │   └── validators.py                   # Input validators for username, email, mobile number, session code, durations
│   │
│   ├── templates/
│   │   ├── base.html                       # Shared HTML shell, anti-flash theme boot, SEO/OG/Google verification meta tags, CDN assets
│   │   ├── index.html                      # Landing page (Create/Join session, Login/Register/Forgot Password modals, FAQ, JSON-LD)
│   │   ├── session.html                    # Active session workspace (Timer ring, Focus Progress, Participants, Settings & Invite modals)
│   │   ├── dashboard.html                  # Authenticated user focus metrics & recent sessions summary
│   │   └── history.html                    # Authenticated user paginated session history table
│   │
│   └── static/
│       ├── css/
│       │   ├── style.css                   # Dark/Light CSS theme tokens, typography, core color/border utilities
│       │   ├── components.css              # Cards, timer ring, zen running mode styles, buttons, modals, toasts
│       │   └── responsive.css              # Breakpoints for desktop, tablet, mobile portrait & landscape
│       └── js/
│           ├── theme.js                    # Light/dark toggle & `localStorage` persistence
│           ├── notifications.js            # HTML escaping, Web Audio API tone synthesis, deduplicated Bootstrap toasts
│           ├── api.js                      # Fetch wrapper with automatic CSRF header injection & auth/session/user methods
│           ├── socket.js                   # Socket.IO client setup, reconnection & connection status pill
│           ├── timer.js                    # 60fps client timer loop, SVG ring progress, zen mode toggle, completion trigger
│           ├── modal.js                    # Settings counters/submit, Invite modal & clipboard copy actions
│           ├── session.js                  # Session lifecycle, participant cards, auth nav & SocketIO event bindings
│           └── main.js                     # Landing page create/join form handling & URL error alerts
│
└── tests/
    ├── test_models.py                      # Unit tests for Session, Participant, TimerState & SessionSettings
    ├── test_sessions.py                    # Session creation, joining & slot recycling tests
    ├── test_timer.py                       # Basic timer start/pause/mode/reset lifecycle tests
    ├── test_routes.py                      # Landing, health & session REST endpoint tests
    ├── test_sockets.py                     # Basic SocketIO join & timer start integration tests
    ├── test_phase2_pomodoro_cycle.py       # Long break interval, auto-start, skip & multi-client sync tests
    ├── test_phase3_multi_participant.py    # 5-participant capacity, 6th rejection, slot recycling & 5-client socket sync
    ├── test_phase4_focus_tracker.py        # Cumulative focus tracker metrics & mid-run settings change tests
    ├── test_phase5_auth_and_history.py     # Auth, CSRF protection, password hiding, cycle attribution & logout tests
    ├── test_password_reset_and_production.py # Mobile login, email/SMS reset OTPs, lockout, SEO routes, headers & rate limits
    ├── test_bugfixes_regression.py         # Duplicate `timer_complete` guard, SID clearing, >50 dashboard aggregation & zen UI checks
    ├── test_postgres_persistence.py        # Live Supabase/PostgreSQL schema & CRUD check (or fallback check if DB unset)
    └── test_e2e_two_browsers.py            # Live HTTP + two SocketIO client E2E verification script
```

---

## How to Start Locally

### 1. Prerequisites
- **Python 3.10+** installed (`python --version`)
- *(Optional)* A **Supabase PostgreSQL** project if you want persistent database storage locally (otherwise FocusSync automatically uses In-Memory storage in local dev).

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment (Optional for Local Dev)
Copy `.env.example` to `.env`:
```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```
- Leave `DATABASE_HOST` empty and set `FLASK_DEBUG=True` to run immediately with the in-memory store.
- Or fill in your Supabase PostgreSQL credentials (`DATABASE_HOST`, `DATABASE_PORT=5432`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_NAME=postgres`, `DATABASE_SSLMODE=require`).

### 4. Start the Server
```bash
python run.py
```

### 5. Open in Browser
- **App URL**: `http://localhost:5000`
- **Healthcheck**: `http://localhost:5000/api/health`

---

## How to Run with Docker

Requires **Docker Desktop** (or Docker Engine + Compose) running:

```bash
docker compose up --build
```

This starts:
- `db`: `postgres:15-alpine` on port `5432`, automatically initialized with `database/schema.sql`.
- `web`: Flask-SocketIO app served by Gunicorn on `http://localhost:5000`.

---

## How to Deploy to Production (Render + Supabase + SEO)

1. **Database (Supabase)**:
   - Create a PostgreSQL project on [Supabase](https://supabase.com) and copy your connection details (Host, Port `5432`, User, Password, Database `postgres`).
   - On first boot, `database/init_db.py` automatically runs `database/schema.sql` to create/upgrade all tables.
2. **Web Hosting (Render)**:
   - Connect this GitHub repository to a **Render Web Service** (or use `render.yaml` Blueprint).
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn --worker-class gthread --workers 1 --threads 16 --timeout 120 --bind 0.0.0.0:$PORT run:app`
   - **Health Check Path**: `/api/health`
   - *Keep `--workers 1`* so all WebSocket clients share the same Socket.IO room state and active focus-run attribution.
3. **Required Production Environment Variables**:
   - `FLASK_DEBUG=False`
   - `SECRET_KEY=<long-random-secret>`
   - `SESSION_COOKIE_SECURE=true`
   - `PUBLIC_BASE_URL=https://focussync-real-time-collaborative.onrender.com` *(or your custom domain)*
   - `SOCKETIO_CORS_ORIGINS=*` *(or your production origin)*
   - `GOOGLE_SITE_VERIFICATION=<html-tag-content-token-from-google-search-console>` *(optional, for Search Console verification)*
   - `DATABASE_HOST`, `DATABASE_PORT=5432`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_NAME=postgres`, `DATABASE_SSLMODE=require`
   - **For Email Password Reset**: `SMTP_HOST`, `SMTP_PORT=587`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS=True`
   - **For Mobile SMS Password Reset**: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`
4. **24/7 Keep-Alive (Free Tier)**:
   - Add an **UptimeRobot** HTTP(s) monitor pointing to `https://focussync-real-time-collaborative.onrender.com/api/health` every **5 minutes** to prevent Render free-tier sleep.
5. **Google Search Console Verification & Indexing**:
   - Open Google Search Console → **Add Property** → **URL prefix** (`https://focussync-real-time-collaborative.onrender.com/`).
   - Copy the token inside `content="..."` from the **HTML tag** option, set `GOOGLE_SITE_VERIFICATION` in Render, redeploy, and click **Verify**.
   - Under **Sitemaps**, submit `sitemap.xml`, then run **URL Inspection → Request Indexing** on the homepage.

---

## API Endpoints & Socket.IO Events

### HTTP & REST Endpoints
- **Pages & SEO**:
  - `GET /` — Landing page
  - `GET /session/<code>` — Active collaborative Pomodoro workspace
  - `GET /dashboard` — Personal focus dashboard (authenticated)
  - `GET /history` — Paginated user session history (authenticated)
  - `GET /robots.txt` & `GET /sitemap.xml` — Search engine crawler directives
- **Health**:
  - `GET /api/health` — Service status & active database mode
- **Authentication & Password Reset**:
  - `POST /api/auth/register` — Register with `username`, `email`, `password`, optional `phone_number`
  - `POST /api/auth/login` — Login with `username`, `email`, or `phone_number` + `password`
  - `POST /api/auth/logout` — Log out and clear active session attribution
  - `GET /api/auth/me` — Fetch current user & CSRF token
  - `POST /api/auth/forgot-password` — Request 6-digit reset OTP via Email or Mobile SMS
  - `POST /api/auth/reset-password` — Verify OTP and set a new password
- **User Stats & Sessions**:
  - `GET /api/user/dashboard` — Aggregate stats + 5 recent sessions
  - `GET /api/user/history?limit=20&offset=0` — Paginated history entries
  - `POST /api/sessions/create` — Create a new session
  - `POST /api/sessions/join` — Join an existing session (max 5 participants)
  - `GET /api/sessions/<code>` — Fetch current session state

### Socket.IO Events
- **Client → Server**: `join_session`, `leave_session`, `request_sync`, `timer_start`, `timer_pause`, `timer_resume`, `timer_reset`, `timer_skip`, `timer_change_mode`, `timer_complete`, `settings_updated`
- **Server → Client / Broadcast**: `session_state`, `participant_joined`, `participant_left`, `presence_update`, `timer_start`, `timer_pause`, `timer_resume`, `timer_reset`, `timer_skip`, `timer_mode_changed`, `timer_started_notification`, `timer_completed_notification`, `settings_updated`, `session_capacity_reached`, `session_error`

---

## Automated Testing

### 1. Full Pytest Suite (56 Tests)
```bash
python -m pytest -v
```

### 2. Live Two-Browser Socket E2E Script
Start the server in Terminal 1 (`python run.py`), then run in Terminal 2:
```bash
python tests/test_e2e_two_browsers.py
```

### 3. Live PostgreSQL / Supabase Persistence Check
With `DATABASE_*` configured in `.env`:
```bash
python tests/test_postgres_persistence.py
```

---

## Environment Variables Reference

See [.env.example](.env.example) for the full template:

```env
PORT=5000
FLASK_DEBUG=True
SECRET_KEY=
PUBLIC_BASE_URL=
GOOGLE_SITE_VERIFICATION=
SESSION_COOKIE_SECURE=False
SOCKETIO_CORS_ORIGINS=*

# PostgreSQL / Supabase Database Configuration
DATABASE_HOST=
DATABASE_PORT=5432
DATABASE_USER=
DATABASE_PASSWORD=
DATABASE_NAME=postgres
DATABASE_SSLMODE=require

# Optional Email (SMTP) for Forgot Password
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
SMTP_USE_TLS=True

# Optional Mobile SMS (Twilio) for Forgot Password
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_FROM_NUMBER=
```
