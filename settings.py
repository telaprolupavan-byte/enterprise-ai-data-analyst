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

# LangSmith: regional endpoint (AWS) and agent addressing, used only if .env
# doesn't set them.
os.environ.setdefault("LANGSMITH_ENDPOINT", "https://aws.api.smith.langchain.com")
os.environ.setdefault("LANGSMITH_AGENT_ID", "enterprise-ai-data-analyst")
os.environ.setdefault("LANGSMITH_AGENT_ENVIRONMENT", "LOCAL")

# Traces are addressed to an AGENT (id + environment). LangSmith refuses to
# trace when a project name is ALSO set, so drop any project variable that a
# shell or old .env may export. Result: same behaviour from any terminal.
for _name in ("LANGSMITH_PROJECT", "LANGCHAIN_PROJECT", "LANGSMITH_PROJECT_NAME", "LANGCHAIN_SESSION"):
    os.environ.pop(_name, None)
