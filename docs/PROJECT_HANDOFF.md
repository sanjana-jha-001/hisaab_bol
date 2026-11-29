# Project handoff — current state and local environment

## Canonical project location
`E:\HisaabBol` on the user's Windows laptop. The generated ZIP should be extracted there after backing up any existing files. The previous copy at `E:\Projects\hisaab-bol` is a backup and should not be deleted.

## Local environment previously reported
- Windows + PowerShell + VS Code
- Python 3.12.13 installed via `uv`
- Virtual environment: `backend\.venv`
- Ollama 0.40.19 installed at `E:\Ollama`
- Ollama model directory: `E:\OllamaModels`
- Downloaded model: `qwen2.5:1.5b` (about 986 MB)
- Faster-Whisper 1.2.1 installed in the previous backend environment
- Whisper Small configured in prior `speech.py`; model cache should be checked on the laptop before downloading again
- NVIDIA RTX 3050 6 GB VRAM, 16 GB RAM

## Important implementation decision
The generated public MVP uses browser `SpeechRecognition` (`hi-IN`) and does not require Whisper or Ollama on the public server. This was chosen to target a ₹0 deployment. Browser speech availability, recognition quality, and the speech provider's data handling vary by browser and must be tested. The backend accepts the recognized transcript and performs rule-based extraction.

Qwen is not integrated into this MVP. Faster-Whisper is not wired into the generated API. Keep the old implementation backed up; do not delete local model files.

## Generated project status
- Backend: FastAPI, SQLAlchemy models, extraction draft endpoint, confirmed transaction endpoint, employer totals, weekly summary, delete endpoint.
- Frontend: React dashboard, browser voice input, manual text fallback, edit/confirm/cancel draft flow, employer ledger, transaction history.
- Docker: frontend and backend services in Compose; SQLite stored in a named Docker volume.
- Tests: focused extraction tests included.

## First run on Windows
From PowerShell:

```powershell
cd E:\HisaabBol\backend
uv venv --python 3.12 .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload
```

In a second PowerShell window:

```powershell
cd E:\HisaabBol\frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API docs: `http://localhost:8000/docs`.

## Docker
After installing Docker Desktop, from project root:

```powershell
cd E:\HisaabBol
docker compose up --build
```

Open `http://localhost:5173`.

## Do not assume
- Do not assume Docker Desktop is installed yet.
- Do not assume the current user's Whisper model cache path or download is complete.
- Do not assume Ollama/Qwen is part of the active application.
- Do not assume the app is production-ready for multiple users: authentication and user data isolation are not implemented.
