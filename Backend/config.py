
import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))

FRONTEND_FOLDER = os.path.join(PROJECT_ROOT, "frontend")

load_dotenv(os.path.join(BASE_DIR, ".env"))

IS_PRODUCTION = os.getenv("FLASK_ENV", "development").lower() == "production"

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if IS_PRODUCTION:
        raise RuntimeError("SECRET_KEY must be set in production")
    SECRET_KEY = "development-only-change-this-key"

required_db_vars = ["DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME"]

if IS_PRODUCTION:
    missing = [key for key in required_db_vars if not os.getenv(key)]
    if missing:
        raise RuntimeError("Missing database environment variables: " + ", ".join(missing))

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "smart_investment"),
}