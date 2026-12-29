#!/bin/zsh
# Stop only the processes start.sh launched (by saved PID).
cd "$(dirname "$0")" || exit 1
for name in api ui; do
  if [ -f .run/$name.pid ]; then
    kill "$(cat .run/$name.pid)" 2>/dev/null && echo "Stopped $name"
    rm -f .run/$name.pid
  fi
done
