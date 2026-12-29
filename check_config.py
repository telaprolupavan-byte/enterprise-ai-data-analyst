"""Read-only connection diagnostic. Never prints secret values.

Usage:  python check_config.py
"""
import os
import socket

import settings

OK, BAD = "OK  ", "FAIL"
failures = 0


def report(ok, label, detail=""):
    global failures
    if not ok:
        failures += 1
    print(f"[{OK if ok else BAD}] {label}" + (f": {detail}" if detail else ""))


def port_open(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


print(f".env file: {settings.ENV_PATH} (exists: {settings.ENV_PATH.exists()})")

required = ["GROQ_API_KEY", "GROQ_MODEL", "WALMART_DB_PASSWORD", "ANALYTICS_API_KEY"]
for name in required:
    value = os.getenv(name)
    report(bool(value), f"{name}", f"set ({len(value)} chars)" if value else "MISSING")

tracing = os.getenv("LANGSMITH_TRACING", "").lower() == "true"
report(tracing, "LANGSMITH_TRACING", "true" if tracing else "not 'true' (no traces will be sent)")
report(bool(os.getenv("LANGSMITH_API_KEY")), "LANGSMITH_API_KEY")
print(f"       LANGSMITH_ENDPOINT = {os.getenv('LANGSMITH_ENDPOINT')}")
print(f"       agent address      = {os.getenv('LANGSMITH_AGENT_ID')} / {os.getenv('LANGSMITH_AGENT_ENVIRONMENT')}")
report(not os.getenv("LANGSMITH_PROJECT"), "No LANGSMITH_PROJECT set", "(it would conflict with the agent address)")

# PostgreSQL (read-only user, simple count)
try:
    import psycopg
    from db_config import DB_NAME, DB_USER, DB_SCHEMA, ALLOWED_TABLE

    with psycopg.connect(
        dbname=DB_NAME, user=DB_USER,  # same defaults as the app (no host/port)
        password=os.getenv("WALMART_DB_PASSWORD"), connect_timeout=5,
    ) as conn:
        total = conn.execute(
            f"SELECT SUM(weekly_sales) FROM {DB_SCHEMA}.{ALLOWED_TABLE}"
        ).fetchone()[0]
    report(True, "PostgreSQL", f"connected as {DB_USER}; SUM(weekly_sales) = {total}")
except Exception as e:
    report(False, "PostgreSQL", f"{type(e).__name__}: {str(e).splitlines()[0][:150]}")

# LLM
try:
    from llm import llm
    reply = llm.invoke("Reply with the single word: pong").content
    report(True, "LLM (Groq)", f"model {os.getenv('GROQ_MODEL')} replied")
except Exception as e:
    report(False, "LLM (Groq)", f"{type(e).__name__}: {str(e).splitlines()[0][:150]}")

# LangSmith auth
try:
    from langsmith import Client
    next(iter(Client().list_projects(limit=1)), None)
    report(True, "LangSmith auth", "API key accepted by " + os.getenv("LANGSMITH_ENDPOINT", ""))
except Exception as e:
    report(False, "LangSmith auth", f"{type(e).__name__}: {str(e).splitlines()[0][:150]}")

# Ports (informational: apps may simply not be running yet)
for port, name in ((8000, "FastAPI"), (8501, "Streamlit")):
    print(f"[info] port {port} ({name}): {'in use' if port_open(port) else 'free'}")

print("\nAll checks passed." if not failures else f"\n{failures} check(s) failed.")
raise SystemExit(1 if failures else 0)
