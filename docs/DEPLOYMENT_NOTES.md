# Deployment notes — zero-budget target

The public MVP uses browser speech recognition to avoid hosting a speech model. This means there is no server-side Whisper or Ollama requirement for the public web demo. It also means recognition support and privacy depend on the visitor's browser/vendor.

Recommended deployment shape:
- Static React frontend on Vercel/Cloudflare Pages.
- FastAPI backend in a Docker-capable host.
- PostgreSQL free tier for persistent hosted data.

Before choosing a free backend, verify current limits: RAM, CPU, sleep/cold-start, monthly hours, outbound bandwidth, request timeout and persistent storage. Do not put SQLite on an ephemeral filesystem for public user data.

Configure:
- Backend `DATABASE_URL` with the provider's PostgreSQL connection string.
- Backend `FRONTEND_ORIGIN` with the exact deployed frontend origin.
- Frontend `VITE_API_BASE_URL` with the deployed backend HTTPS URL.

CORS and HTTPS must be checked after deployment. Keep secrets out of Git. Add authentication and user-level isolation before real public use; this MVP is not a multi-tenant production system.
