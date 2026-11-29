# Hisaab Bol

**A voice-first personal wage ledger for daily-wage workers.** Speak in Hindi/Hinglish, review the extracted transaction, confirm it, and keep employer-wise wage records.

## Current MVP capabilities

- Browser speech input using Web Speech API (`hi-IN`) where supported.
- Manual text entry fallback.
- Rule-based Hindi/Hinglish transaction extraction.
- Review/edit before saving; nothing is saved automatically from a transcript.
- Employer-wise earned, received and outstanding totals.
- Transaction history and a seven-day summary API.
- FastAPI backend, SQLAlchemy persistence, SQLite by default.
- Docker Compose setup for local reproducibility.

## Important limitations

- Browser speech recognition is not universally supported. Chrome/Edge are the preferred demo browsers. Speech recognition may use the browser vendor's remote service; do not enter sensitive personal data without considering that privacy implication.
- The current parser is an MVP, not a general Hindi understanding model. It should be tested with real speakers and expanded carefully. Review every transaction before saving.
- Weekly summary is based on transactions in the selected seven-day window. Employer outstanding balances are lifetime totals.
- This is a single-user demo. Authentication, multi-user isolation, employer dispute workflows, backups, and production security hardening are not implemented.
- Ollama/Qwen and Faster-Whisper are not required by the public MVP. Qwen was installed locally in the developer environment but is not integrated into the active parser.

## Run locally without Docker

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

The frontend expects the API at `http://localhost:8000` by default. Set `VITE_API_BASE_URL` if needed.

## Run with Docker Compose

Install Docker Desktop, then from the repository root:

```bash
docker compose up --build
```

Open http://localhost:5173. API docs: http://localhost:8000/docs.

To stop:

```bash
docker compose down
```

To remove the local database volume too (this permanently deletes its data):

```bash
docker compose down -v
```

## Environment variables

Backend:
- `DATABASE_URL` — defaults to local SQLite.
- `FRONTEND_ORIGIN` — frontend origin allowed by CORS.

Frontend:
- `VITE_API_BASE_URL` — public backend URL. For a Vercel deployment, configure this as a build-time environment variable.

## Public zero-budget deployment direction

Suggested separation:
1. Frontend: Vercel or Cloudflare Pages free tier.
2. Backend: a free container-capable host only if its current free-tier RAM, sleep, request-duration and persistence limits fit the app.
3. Database: managed PostgreSQL free tier (configure `DATABASE_URL`).

**Do not assume a free backend is always-on.** Many free services sleep, have resource quotas, or change terms. Verify current provider limits before publishing the URL. The Docker Compose requirement is fulfilled separately by the local reproducible setup; Docker itself does not provide public hosting.

For a production-quality public deployment, add authentication, rate limiting, database backups, HTTPS, privacy notice, and per-user data isolation before real workers store financial records.

## API overview

- `GET /health`
- `POST /api/extract` — `{ "text": "..." }`; returns an editable draft, does not save.
- `POST /api/transactions` — saves a user-confirmed transaction.
- `GET /api/transactions`
- `GET /api/employers`
- `GET /api/summary/weekly`
- `DELETE /api/transactions/{id}`

## Accounting rule

`Outstanding = Total work wages earned - Total payments received`

Both regular payments and advances are recorded as received money and reduce the outstanding balance. The server computes all totals from stored transactions; it never trusts an LLM to calculate balances.

## Project structure

```text
backend/     FastAPI, extraction, database and tests
frontend/    React mobile-first web app
docs/        architecture and demo notes
docker-compose.yml
```

## Running tests

Backend (from the `backend` folder, with the virtual environment active):

```
python -m pytest -v
```

The API tests use a temporary database, so your real `hisaab_bol.db` is never touched.

Frontend (from the `frontend` folder):

```
npm test
```
