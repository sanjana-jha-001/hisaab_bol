# Hisaab Bol — Architecture

```text
User (Chrome / Edge)
  | microphone / typed Hindi-Hinglish text
  v
React + Vite frontend
  | POST /api/extract (draft only)
  v
FastAPI backend
  | conservative rule-based extraction + Pydantic validation
  v
Confirmation UI (user can edit / cancel)
  | POST /api/transactions only after confirmation
  v
SQLAlchemy -> SQLite (local) / PostgreSQL (hosted)
  |
  +--> employer-wise totals
  +--> transaction history
  +--> weekly summary
```

## Trust boundaries

- Browser speech recognition is a browser capability and may send audio to a vendor speech service. The app backend receives the recognized text, not raw microphone audio in this MVP.
- Extraction creates a draft only. It must never write to the database.
- The user confirms or edits the draft before the create-transaction endpoint is called.
- Financial arithmetic is deterministic server-side aggregation.
- Do not use an LLM as the source of truth for money balances.

## Local vs public deployment

Docker Compose starts the frontend and backend locally. Public hosting requires a separate frontend host, backend host and persistent database. A Docker image is a packaging format, not a hosting provider.
