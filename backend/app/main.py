from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import APP_NAME, FRONTEND_ORIGIN
from app.db.session import Base, engine
from app.models import transaction  # noqa: F401 - register ORM models
from app.api.routes import router

Base.metadata.create_all(bind=engine)
app=FastAPI(title=APP_NAME,version="1.0.0",description="Voice-first personal wage ledger for daily-wage workers.")
app.add_middleware(CORSMiddleware,allow_origins=[FRONTEND_ORIGIN,"http://localhost:5173"],allow_credentials=False,allow_methods=["*"],allow_headers=["*"])
app.include_router(router)

@app.get("/")
def root(): return {"message":"Hisaab Bol API is running","docs":"/docs"}

@app.get("/health")
def health(): return {"status":"ok","app":"hisaab-bol"}
