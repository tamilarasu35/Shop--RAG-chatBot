import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

AUTH_MODE = os.getenv("AUTH_MODE", "demo")
LLM_MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
TOOL_LOOP_LIMIT = int(os.getenv("TOOL_LOOP_LIMIT", "5"))

RATE_LIMIT_PER_USER_PER_MIN = int(os.getenv("RATE_LIMIT_PER_USER_PER_MIN", "20"))
RATE_LIMIT_PER_IP_PER_MIN = int(os.getenv("RATE_LIMIT_PER_IP_PER_MIN", "60"))

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip() and origin.strip() != "*"
]
CORS_ALLOW_CREDENTIALS = os.getenv("CORS_ALLOW_CREDENTIALS", "false").lower() == "true"
