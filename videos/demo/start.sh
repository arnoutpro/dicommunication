#!/bin/bash
# Starts the fake PACS nodes and the app on a clean data folder, and seeds the demo nodes.
# usage: start.sh [data_dir]
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$HERE/../.."
DATA="${1:-/tmp/dicommunication-demo-data}"
pkill -f "pacs.py" || true; pkill -f "mllp.py" || true; pkill -f "uvicorn app.main" || true; sleep 1
rm -rf "$DATA"
for a in "ORTHANC 4242" "CT01 4244"; do (cd "$HERE" && ECHO_ONLY="$NOSEED" nohup python3 pacs.py $a >/dev/null 2>&1 &); done
(cd "$HERE" && EMPTY=1 nohup python3 pacs.py ARCHIVE 4243 >/dev/null 2>&1 &)
(cd "$ROOT" && DICOMM_DATA_DIR="$DATA" nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8080 >/dev/null 2>&1 &)
(cd "$HERE" && nohup python3 mllp.py 2575 >/dev/null 2>&1 &)
sleep 7
[ -z "$NOSEED" ] && NODE_PATH="$(npm root -g)" node "$HERE/seed.js" >/dev/null
true; echo "demo up"
