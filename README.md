# TicketHub: Event Ticket Booking System

A full-stack event ticket booking app. Users browse and search upcoming events and book or cancel tickets. Admins manage events and seats.

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite (file-based), JWT auth, pytest
- **Frontend:** React (Vite), Tailwind CSS, HTML5/CSS3

## Features

- Register and log in (JWT). Roles: `user` and `admin`
- Events: create, update, delete (admin), list upcoming, search by name, venue, category, date range and price range
- Booking: choose number of tickets, seats decrease, total price is locked at booking time
- Cancel a booking (owner only, before the event starts, seats are returned, no double cancel)
- Admin can add seats to an event
- Business rules enforced in the API: unique event code, ticket count is a whole number between 1 and seats available, no booking of past events, an event with bookings cannot be deleted

## Project structure

```
backend/    FastAPI app (app/), tests (tests/)
frontend/   React + Tailwind app
prompts/    AI chat history
```

## Setup

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed_admin admin@example.com StrongPass123
uvicorn app.main:app --reload
```

API runs at http://localhost:8000 and docs at http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App runs at http://localhost:5173 (the backend must be running).

### Demo logins

- Admin: `admin@example.com` / `StrongPass123` (created by the seed command above)
- User: use "Create an account" on the login page

Admins cannot be created from public sign-up (to prevent privilege escalation), so the seed command is needed.

## API overview

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | Public |
| GET | /api/auth/me | Logged in |
| POST | /api/events | Admin |
| GET | /api/events, /api/events/search | Logged in |
| PUT, DELETE | /api/events/{id} | Admin |
| POST | /api/events/{id}/book | Logged in |
| POST | /api/events/{id}/add-seats | Admin |
| GET | /api/bookings/me | Logged in |
| POST | /api/bookings/{id}/cancel | Owner only |

## Tests

```bash
cd backend
pytest --cov=app --cov-report=term-missing
```

Result: **74 passed, 93% coverage.** All routers and business logic are at 100%. The uncovered lines are the seed script, the real `get_db` and app startup (tests replace the database with a temporary SQLite file per test).

| Test file | Tests | Covers |
|---|---|---|
| test_auth.py | 17 | register, login, JWT, protected routes, admin guard |
| test_events.py | 27 | CRUD, unique code, upcoming list, search filters |
| test_bookings.py | 30 | booking rules, my bookings, cancel rules, add-seats, delete with bookings |

Full output: [test_report.txt](test_report.txt)

## Screenshots

| | |
|---|---|
| Login | ![login](docs/screenshots/login.png) |
| Events | ![events](docs/screenshots/events.png) |
| Book modal | ![book](docs/screenshots/book.png) |
| My bookings | ![bookings](docs/screenshots/bookings.png) |
| Admin panel | ![admin](docs/screenshots/admin.png) |
| API docs | ![docs](docs/screenshots/swagger.png) |

## My AI Usage

**Tool:** Claude (Anthropic), through the claude.ai chat. No other AI tool was used. <edit if untrue>

**How I used it:**
- Asked Claude to explain the assessment and plan the steps.
- Had Claude write the backend code (FastAPI, SQLAlchemy, JWT auth), the pytest tests, and the React + Tailwind frontend including the UI design.
- Used it to debug errors (a missing import, a pytest fixture problem, Python environment and PyCharm setup).
- Asked it to explain each part of the code so I could understand it.

**What I did myself:** set up the environment, ran every test, fixed the errors I hit, ran and tested the app manually in the browser and Swagger, and reviewed the code.

**Process note (honest):** For the backend I followed test-first order: I added the tests, ran them and saw them fail, then added the implementation and saw them pass. But I committed the work at the end, grouped by feature, so the git history does not show a live Red-Green-Refactor flow. <edit if you committed differently>

**Reflection:** AI made boilerplate, test writing and UI work much faster, and it explained concepts as I went. It also made small mistakes, such as missing imports, which I only caught by running the code, so I learned to run tests after every change. The main cost was that I had to read and understand the generated code to be able to explain and defend it.

**Chat history:** see the `prompts/` folder.

## Live demo

<optional: add link if deployed>
