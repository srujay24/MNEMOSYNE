# Mnemosyne — Knowledge Decay Clock

Spaced repetition with decay modeling: recall probability, half-life, hallucination adjustment, and graph propagation.

## Architecture

- **API**: FastAPI
- **Data**: PostgreSQL (SQLAlchemy 2.x), Neo4j (concept graph), Redis (cache, Celery broker)
- **Engines**: Decay, Hallucination, Graph
- **Workers**: Celery (periodic decay recompute)
- **Frontend**: React + Vite (Student Dashboard)

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (for PostgreSQL, Neo4j, Redis)
- Node.js 18+ (for frontend)

### 1. Start infrastructure

```bash
pip install 'pydantic[email]'
python.exe -m pip install bcrypt
docker-compose up -d postgres neo4j redis
```

### 2. Run migrations

```bash
pip install -e .
alembic upgrade head
```

### 3. Start the API

```bash
uvicorn api.main:app --reload --port 8000
```

### 4. (Optional) Start Celery worker and beat

```bash
celery -A scheduler.celery_app worker --loglevel=info
celery -A scheduler.celery_app beat --loglevel=info
```

### 5. Start the frontend



```bash
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 6. Seed demo data (recommended for testing)

```bash
python scripts/seed.py
```

This creates:

- **admin@test.com** / **admin123** (admin)
- **student@test.com** / **student123** (student with sample study history)
- Sample concepts (Algebra Basics, Linear Equations, Quadratic Equations)
- Past interactions and decay state so the dashboard shows review session, “what will vanish next”, expiry clock, and priority heatmap

---

## Demo / How to test

**TL;DR:** `docker-compose up -d postgres neo4j redis` → `alembic upgrade head` → `python scripts/seed.py` → `uvicorn api.main:app --reload --port 8000` → in another terminal `cd frontend && npm run dev` → open **http://localhost:5173** → log in as **student@test.com** / **student123** → use the dashboard (Study next, What will vanish next, expiry clock, heatmap).

Follow **Quick Start** steps 1–5 above, then run the seed (step 6). Use the steps below to walk through the app.

### 1. Start infrastructure and app

```powershell
# Terminal 1: start Postgres, Neo4j, Redis
docker-compose up -d postgres neo4j redis

# Wait for DBs to be ready (~10–30 s), then:
pip install -e .
pip install "pydantic[email]" bcrypt
Copy-Item .env.example .env   # if you don't have .env yet
alembic upgrade head
python scripts/seed.py

# Start API
uvicorn api.main:app --reload --port 8000
```

```powershell
# Terminal 2: frontend
cd frontend
npm install
npm run dev
```

Optional (for periodic decay updates): in another terminal run Celery worker + beat (see step 4 in Quick Start).

### 2. Open the app

- Frontend: **http://localhost:5173**
- API docs: **http://localhost:8000/docs**

### 3. Log in

- Click **Login** and sign in with:
  - **student@test.com** / **student123** (recommended for demo), or
  - **admin@test.com** / **admin123**

**Sign-in not working?** Use the **at sign** `@` in the email (e.g. `student@test.com`), not a quote. If you already registered these emails with different passwords, run `python scripts/seed.py` again—it resets the demo passwords to **admin123** and **student123**. Ensure the API is running on port 8000 and the frontend is running (so `/api` is proxied to the backend).

### 4. Try the dashboard

After login you should see:

| Feature | What to do |
|--------|-------------|
| **Review session** | Green “Study next” banner at top; click it to start a review session from recommendations. |
| **What will vanish next** | List of concepts to review soon; use **Study** on a row to log a session. |
| **Concept expiry clock** | Recall % and half-life per concept (green / yellow / red). |
| **Priority heatmap** | Urgency scores; higher = review sooner. |
| **Your concepts** | Add concepts or click **Study** on any row to record practice. |

### 5. Record a study session

1. Click **Study** on any concept (e.g. “Algebra Basics”).
2. Choose how it went (e.g. “Got it right away”, “Struggled but got it”).
3. Click **Save & close**. The dashboard and recommendations will update.

### 6. Run a full review session

1. Click **Study next** in the green banner (or the “Start review” control if shown).
2. Go through the queue of recommended concepts and record each one.
3. Close the session when done; the list refreshes.

---

## Demo presentation: simulate time

To show decay and recall changes **without waiting for real time**, use `scripts/demo.py` to jump between states. Use **student@test.com** for the demo.

| Command | What it does |
|--------|---------------|
| `python scripts/demo.py setup` | Initial setup (or reset to default state). |
| `python scripts/demo.py decayed` | Forgotten state: last studied 7-3 days ago, low recall, high urgency. |
| `python scripts/demo.py fresh` | Just studied: last studied 2 days to 2 hours ago, high recall, low urgency. |
| `python scripts/demo.py age 5` | Simulate 5 days passing, recall drops. |
| `python scripts/demo.py age -2` | Simulate going back 2 days (undo aging). |

**Example demo flow:** Run `decayed` -> show low recall -> use Study to record sessions -> show update -> run `age 5` -> refresh -> show recall dropped again.

---

## Create a user and data manually (no seed)

1. Register at the app: **Login** → “Need an account? Register”.
2. Create concepts via API: `POST /concepts` (or add in the UI when available).
3. Log interactions: `POST /interactions` (or use **Study** in the UI).
4. View the dashboard (recommendations and expiry appear once you have study history).

## API Documentation

- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Environment

Copy `.env.example` to `.env` and adjust:

- `DATABASE_URL` — PostgreSQL connection
- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
- `REDIS_URL`
- `SECRET_KEY` — for JWT (change in production)

## License

MIT
