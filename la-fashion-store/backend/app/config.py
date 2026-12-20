"""Application configuration and shared paths."""
from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    root: Path = PROJECT_ROOT
    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: int = int(os.getenv("DB_PORT", "3307"))
    db_name: str = os.getenv("DB_NAME", "la_fashion_store")
    db_user: str = os.getenv("DB_USER", "root")
    db_password: str = os.getenv("DB_PASSWORD", "")
    upload_dir: Path = Path(os.getenv("STORE_UPLOAD_DIR", Path(__file__).resolve().parents[2] / "data" / "uploads" / "products"))
    model_path: Path = Path(os.getenv("MODEL_PATH", Path(__file__).resolve().parents[2] / "ai" / "artifacts" / "fashion_cnn.pt"))
    max_image_bytes: int = 8 * 1024 * 1024
    auth_secret: bytes = os.getenv("AUTH_SECRET", "local-demo-only-change-this-secret").encode()
    cors_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip())
    cors_origin_regex: str = r"^https?://(?:(?:localhost|127(?:\.\d{1,3}){3}|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?::\d+)?|[\w.-]+\.local(?::\d+)?)$"


settings = Settings()
