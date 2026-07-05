#!/usr/bin/env bash
# Restore the Cognee memory from ./memory_snapshot/ (undo a forget()/improve()/re-ingest).
# Kuzu is single-writer: the uvicorn server MUST be stopped first.
set -euo pipefail
cd "$(dirname "$0")"

if lsof -i:8000 >/dev/null 2>&1; then
  echo "ERROR: something is listening on :8000 — stop the uvicorn server before restoring." >&2
  exit 1
fi

COGNEE_DIR=$(venv/bin/python -c "import cognee,os;print(os.path.dirname(cognee.__file__))" 2>/dev/null)
SNAP=./memory_snapshot

for d in .cognee_system .data_storage; do
  if [ ! -d "$SNAP/$d" ]; then
    echo "ERROR: snapshot missing $SNAP/$d — run ./backup_memory.sh first." >&2
    exit 1
  fi
done

rm -rf "$COGNEE_DIR/.cognee_system" "$COGNEE_DIR/.data_storage"
cp -r "$SNAP/.cognee_system" "$COGNEE_DIR/.cognee_system"
cp -r "$SNAP/.data_storage"  "$COGNEE_DIR/.data_storage"

echo "Restored memory from $SNAP into $COGNEE_DIR"
