import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

DB_PATH = BASE_DIR / "coldos.db"

AUDIT_LOG_PATH = LOG_DIR / "audit.log"

KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge_base"
KNOWLEDGE_BASE_DIR.mkdir(exist_ok=True)

RULES_CONFIG_PATH = BASE_DIR / "config" / "rules.yaml"
RULES_CONFIG_PATH.parent.mkdir(exist_ok=True)

SECRET_KEY = os.getenv("SECRET_KEY", "coldos-secret-key-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 60

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-large-zh")
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")

ALLOWED_FILE_PATHS = [
    str(BASE_DIR),
    str(Path.home() / "reports"),
]

BLOCKED_PATHS = [
    "/system",
    "/etc",
    "/var/log",
    str(Path.home() / ".config"),
]