import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Settings:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip('"').strip("'")

    CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip('"').strip("'")
    CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "").strip('"').strip("'")
    CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "").strip('"').strip("'")

    ADMIN_EMAILS = [e.strip().strip('"').strip("'").lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]

    PORT = int(os.getenv("PORT", "5000"))
    HOST = os.getenv("HOST", "0.0.0.0")


settings = Settings()