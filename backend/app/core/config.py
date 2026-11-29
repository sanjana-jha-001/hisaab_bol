import os

APP_NAME = "Hisaab Bol API"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hisaab_bol.db")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
