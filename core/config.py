"""Configuration loaded from environment variables and an optional .env file."""
import os
import secrets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv():
    """Tiny .env reader (python-dotenv is used when installed)."""
    path = os.path.join(ROOT, ".env")
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(path)
        return
    except ImportError:
        pass
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool(name, default):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _secret_key():
    key = os.environ.get("SECRET_KEY", "").strip()
    if key:
        return key
    # Generate once and keep it in instance/ so sessions survive restarts.
    inst = os.path.join(ROOT, "instance")
    os.makedirs(inst, exist_ok=True)
    path = os.path.join(inst, "secret_key")
    if os.path.exists(path):
        with open(path) as fh:
            return fh.read().strip()
    key = secrets.token_hex(32)
    with open(path, "w") as fh:
        fh.write(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


class Config:
    VERSION = "5.0"
    DATABASE = os.environ.get("DATABASE_PATH", os.path.join(ROOT, "inclulearn.db"))
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(ROOT, "uploads"))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "12")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "pptx"}
    SECRET_KEY = _secret_key()
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    SEED_DEMO_DATA = _bool("SEED_DEMO_DATA", True)
    DEFAULT_LANGUAGE = os.environ.get("DEFAULT_LANGUAGE", "kk")

    # AI configuration (server side only — never sent to the browser)
    AI_MODE = os.environ.get("AI_MODE", "auto").strip().lower()
    AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
    AI_MODEL = os.environ.get("AI_MODEL", "").strip()
    AI_PROVIDER = os.environ.get("AI_PROVIDER", "openai").strip().lower()
    AI_BASE_URL = os.environ.get("AI_BASE_URL", "").strip().rstrip("/")
    AI_TIMEOUT = int(os.environ.get("AI_TIMEOUT", "60"))
    AI_MAX_INPUT_CHARS = int(os.environ.get("AI_MAX_INPUT_CHARS", "12000"))
    AI_RATE_LIMIT_PER_MIN = int(os.environ.get("AI_RATE_LIMIT_PER_MIN", "20"))
