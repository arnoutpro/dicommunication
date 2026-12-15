#!/bin/bash
# Rebuilds every video from a clean demo each time. usage: build_all.sh
cd "$(dirname "$0")/.."
export NODE_PATH="$(npm root -g)"
DATA=/tmp/claude-0/s/436087868667/scratchpad/data
for v in 00_introduction 01_connect_first_pacs 02_find_studies 03_store_images 04_anonymize 05_router 06_cleaner 07_dicom_send 08_dicom_import; do
  echo "== $v"
  if [ "$v" = 01_connect_first_pacs ]; then NOSEED=1 bash videos/demo/start.sh $DATA >/dev/null 2>&1 </dev/null; else bash videos/demo/start.sh $DATA >/dev/null 2>&1 </dev/null; fi
  [ "$v" = 00_introduction ] && node videos/demo/enable_health.js && sleep 75
  python3 videos/build.py $v 2>&1 | tail -3
done
pkill -f "uvicorn app.main"
echo BUILT
python3 videos/add_intro.py 2>&1 | tail -12
echo ALLDONE
