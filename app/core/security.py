import secrets
from pathlib import Path


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_urlsafe(12)}"


def safe_upload_path(filename: str) -> tuple[str, Path]:
    from app.core.config import settings, ROOT_DIR

    upload_dir = ROOT_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    server_name = f"{new_id('resume')}.pdf"
    return server_name, upload_dir / server_name

