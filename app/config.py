import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

AUTH_MODE = os.getenv("AUTH_MODE", "demo")
LLM_MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
TOOL_LOOP_LIMIT = int(os.getenv("TOOL_LOOP_LIMIT", "5"))
