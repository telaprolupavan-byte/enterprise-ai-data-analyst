"""Single place that loads configuration.

Every entry point (api.py, frontend.py, llm.py, check_config.py) imports this
module first. It loads the .env that sits NEXT TO THIS FILE (not whatever
directory you happened to start the app from) and lets it override any stale
variable exported in the shell. Result: one source of truth, no mismatches
between restarts.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH, override=True)

# LangSmith's regional endpoint (AWS). Used only if .env doesn't set one.
os.environ.setdefault("LANGSMITH_ENDPOINT", "https://aws.api.smith.langchain.com")
