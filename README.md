# enterprise-ai-data-analyst

Business user → Streamlit → FastAPI → LangGraph → Groq LLM → PostgreSQL (read-only) → insights, traced in LangSmith.

## One-time setup (macOS, zsh)
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # then edit .env with your real values (never commit it)
```
All configuration is read from `.env` by `settings.py`; `.env` wins over anything exported in your shell.

## Start / stop
1. Open Postgres.app and make sure the server is running.
2. `./start.sh` – checks config, then starts FastAPI on :8000 and Streamlit on :8501.
3. Open http://localhost:8501
4. `./stop.sh` – stops only what start.sh started.

## Troubleshooting
`python check_config.py` tests each connection (env vars, Postgres, Groq, LangSmith) without printing secrets.
Logs: `.run/api.log`, `.run/ui.log`.

## LangSmith traces
Traces use agent addressing (`LANGSMITH_AGENT_ID` + `LANGSMITH_AGENT_ENVIRONMENT`) on the AWS endpoint `https://aws.api.smith.langchain.com`.
`settings.py` removes any `LANGSMITH_PROJECT`, because LangSmith skips tracing when both a project and an agent address are set.
Find them in LangSmith (AWS region) under Agents -> enterprise-ai-data-analyst -> LOCAL. Inputs/outputs are hidden by `LANGSMITH_HIDE_INPUTS/OUTPUTS=true`.
