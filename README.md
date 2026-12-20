# DealHunter

A multi-agent shopping intelligence platform. Describe what you need in plain language; a LangGraph pipeline plans the research, gathers listings, compares them, checks the evidence, applies your preferences and returns a verified, explainable recommendation. It then tracks prices and alerts you.

It runs fully offline in **demo mode** with clearly labelled fictional data. No API keys are needed.

## Features

- Natural-language requests parsed into budget, mandatory and preferred specifications, editable before research
- Live agent progress from real execution events (Server-Sent Events)
- Provider adapters, specification normalisation and duplicate merging
- Hard requirements enforced separately from scoring; unverified specs never count as met
- Deterministic 0–100 deal score with component breakdown and confidence
- "Why A over B" head-to-head, excluded products with reasons, and stretch options
- Side-by-side comparison of up to four products
- Review themes, trust indicators, price history, watchlist, target and percentage-drop alerts
- Explicit, editable and deletable preferences
- JWT auth, per-user data isolation, rate limiting

## Architecture

```mermaid
flowchart LR
  UI[React + Vite] -->|REST + SSE| API[FastAPI]
  API --> WF[LangGraph workflow]
  API --> DB[(SQLite / PostgreSQL)]
  WF --> DB
  WF --> P{{Providers: demo, SerpApi, partner feed}}
  WF -. optional .-> LLM[Ollama]
  SCH[APScheduler] --> P
  SCH --> DB
```

## Multi-agent workflow

```mermaid
flowchart TD
  S([START]) --> A[1 Planner]
  A -->|needs clarification| Z[Save results]
  A --> B[2 Product research]
  B -->|nothing found / failed| Z
  B --> N[Normalise and de-duplicate]
  N --> C[3 Comparison: constraints and specs]
  C --> D[4 Review intelligence]
  D --> E[5 Trust and reliability]
  E --> F[6 User preferences]
  F --> G[7 Decision and verification]
  G --> Z
  Z --> X([END])
```

| Agent | File | Input → verifiable output |
|---|---|---|
| Planner | `agents/planner.py` | query → `ResearchPlan` (Pydantic) |
| Research | `agents/researcher.py` | requirements → raw listings; bounded retries |
| Comparison | `agents/comparator.py` | specs → pass/fail/unverified checks, pros, cons |
| Review | `agents/review_agent.py` | review text → themes, sufficiency flag |
| Trust | `agents/trust_agent.py` | listing → indicators, missing data, warnings |
| Preference | `agents/preference_agent.py` | saved preferences → preference score |
| Decision | `agents/decision_agent.py` | all of the above → ranked, re-verified, explained |

**Where the LLM is used.** Only to (1) fill in use cases and suggest a category when the rules cannot find one (you are asked to confirm it), and (2) write an optional plain-language summary, which is discarded if it contains a number not present in the facts. Requirements, filtering, scoring and ranking are plain Python. The agents are pipeline stages with distinct responsibilities, not independent chatbots. Without Ollama everything still works.

### Deal score

| Component | Base weight | Basis |
|---|---|---|
| Specification match | 35% | category-specific spec tiers + preferred specs |
| Value for money | 25% | performance per rupee vs the category median, plus budget headroom |
| Preference match | 15% | explicit preferences and feedback |
| Review evidence | 15% | rating adjusted for sample size, minus recurring reliability complaints |
| Seller/source reliability | 10% | warranty, freshness, completeness, consistency |

- Missing evidence scores 35 (below average) and lowers confidence.
- If no preference applies to any product, that weight is shared among the others.
- Price / performance / reliability sliders (0–3×) re-weight the components.
- Tune tiers and weights in `backend/app/scoring/config.py`. CPU/GPU tiers are rough estimates, not benchmarks.

## Tech stack

**Backend:** Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, APScheduler, LangGraph, langchain-ollama, bcrypt, PyJWT.
**Frontend:** React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Query, React Router, Recharts, Lucide. Accessible components are written in-house on native elements instead of shadcn/ui.
**Data:** SQLite by default, PostgreSQL optional; Redis optional.

## Folder structure

```
dealhunter/
├── backend/
│   ├── app/            agents/ workflows/ providers/ scoring/ services/ api/ models/ schemas/ scheduler/ utils/
│   ├── alembic/        migrations
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/src/       pages/ components/ layouts/ hooks/ context/ services/ types/ utils/ test/
├── data/               demo dataset and its generator
├── docs/               PROVIDERS.md
└── docker-compose.yml
```

## Prerequisites

- Windows 10/11, PowerShell
- Python 3.12+
- Node.js 22+
- Optional: [Ollama](https://ollama.com), Docker Desktop (for PostgreSQL/Redis)

## Run it (demo mode)

### Terminal 1: backend

```powershell
cd dealhunter\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Set a random JWT secret in .env
$secret = python -c "import secrets;print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^JWT_SECRET=.*', "JWT_SECRET=$secret" | Set-Content .env -Encoding ascii
alembic upgrade head
uvicorn app.main:app --port 8000
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first. Skip `Copy-Item` if you already have a `.env`.

### Terminal 2: frontend

```powershell
cd dealhunter\frontend
npm install
npm run dev
```

Open <http://localhost:5173>, register (password: 8+ characters with a letter and a number) and press one of the example requests.

### Five-minute demo script

1. **Search** → pick the laptop example → *Analyse request* → show the extracted requirements → *Start research*.
2. Watch the agents, then read **Why this is the recommendation**, the head-to-head and **Excluded products**.
3. Select two cards → **Compare**.
4. Open the top product → price history, review analysis, trust evidence → *Watch*.
5. In **Watchlist** set a target just below the current price → back on the product press **Simulate 10% price drop** → the bell shows a `[DEMO]` alert.
6. In **Settings** add a preferred brand and run the search again; the preference component now counts.

## Environment setup

`backend/.env.example` lists every variable with comments. `frontend/.env.example` has the only frontend one (`VITE_API_URL`, normally empty).

## Ollama (optional)

```powershell
ollama pull llama3.2:3b
```

Ollama normally runs in the background on Windows. Change the model with `OLLAMA_MODEL`, or set `LLM_ENABLED=false`. The first call after a cold start can take several seconds.

## Database

**SQLite (default):** nothing to install; the file is `backend/dealhunter.db`.

**PostgreSQL:** start Docker Desktop, then:

```powershell
cd dealhunter
docker compose up -d postgres
# in backend\.env uncomment:
# DATABASE_URL=postgresql+psycopg://dealhunter:dealhunter@localhost:5432/dealhunter
cd backend
alembic upgrade head
```

## Tests

```powershell
cd dealhunter\backend;  .\.venv\Scripts\python -m pytest
cd ..\frontend;         npm test;  npm run build
```

Tests use an in-memory database, mocked HTTP and no LLM.

## API

Interactive documentation: <http://localhost:8000/docs>. All endpoints except register, login and health need `Authorization: Bearer <token>`.

| Method and path | Purpose |
|---|---|
| `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` | Accounts |
| `POST /api/shopping/parse` | Planner only, for editing requirements |
| `POST /api/shopping/search` | Start research (202) |
| `GET /api/shopping/search/{id}`, `GET /api/shopping/history` | Results, history |
| `GET /api/agents/status/{id}`, `GET /api/agents/events/{id}` | Status snapshot, SSE stream |
| `GET /api/products`, `/{id}`, `/compare?ids=1,2`, `/{id}/price-history` | Catalogue |
| `POST /api/products/{id}/simulate-price-drop` | Demo mode only |
| `GET/PUT/DELETE /api/preferences`, `POST /api/preferences/feedback` | Preferences |
| `GET/POST /api/watchlist`, `DELETE /api/watchlist/{id}`, `PUT /api/watchlist/{id}/alert`, `POST /api/watchlist/check` | Watchlist and alerts |
| `GET /api/notifications`, `PATCH /api/notifications/{id}/read` | Notifications |
| `GET /api/health` | Health, mode, providers, LLM |

## Demo mode

`DEMO_MODE=true` (default) uses 29 invented products (laptops, smartphones, headphones, monitors) with fictional brands, sellers, prices, reviews and **simulated** price history. The UI shows a permanent banner. Demo listings have no product links. Regenerate with `python data\generate_demo_data.py`.

The simulate-drop button changes the shared sample price, so every local account sees it. To reset, stop the backend, delete `backend\dealhunter.db*` and run `alembic upgrade head`.

## Supported data providers

Demo, SerpApi Google Shopping and a documented JSON partner feed. See [docs/PROVIDERS.md](docs/PROVIDERS.md). **The two live adapters have only been tested against mocked responses.**

## Known limitations

- Live adapters are unverified against real services; there is no direct marketplace integration.
- Live shopping results rarely state warranty or full specs and carry no review text.
- The request parser is English and rule-based, built for the four categories; unusual phrasing can be missed, so check the extracted requirements.
- Review themes come from keyword matching and can misread sarcasm or negation.
- The trust score is a heuristic, not an authenticity check.
- Alerts are in-app only. Scheduled checks run only while the backend is running; in demo mode no external prices change.
- Rate limiting and background workers are per process; run a single backend instance.
- Tokens are kept in `localStorage` and cannot be revoked before expiry. Use HTTPS, HttpOnly cookies and a shared limiter before any public deployment.
- Prices are INR only.
- PostgreSQL support: migrations generate valid DDL offline, but the app has not been run against a live PostgreSQL server yet.

## Future improvements

Real provider validation and more adapters, email/push notifications, benchmark-based CPU/GPU scores, token revocation, a task queue for multiple instances, more categories and currencies.
