#!/bin/zsh
# Start FastAPI (8000) and Streamlit (8501). Run from the project folder: ./start.sh
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate || exit 1
mkdir -p .run

for port in 8000 8501; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use. Run ./stop.sh first (or check: lsof -nP -iTCP:$port -sTCP:LISTEN)."
    exit 1
  fi
done

python check_config.py || { echo "Fix the FAIL lines above, then run ./start.sh again."; exit 1; }

nohup uvicorn api:app --host 127.0.0.1 --port 8000 > .run/api.log 2>&1 &
echo $! > .run/api.pid
nohup streamlit run frontend.py --server.port 8501 --server.headless true > .run/ui.log 2>&1 &
echo $! > .run/ui.pid
sleep 4
curl -s http://127.0.0.1:8000/health; echo
echo "Open http://localhost:8501   (logs in .run/api.log and .run/ui.log)"
