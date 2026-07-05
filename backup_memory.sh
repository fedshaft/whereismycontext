#!/usr/bin/env bash
# Snapshot the Cognee memory (Kuzu graph + LanceDB vectors + SQLite metadata + raw text)
# into ./memory_snapshot/ so forget()/re-ingest rehearsals are free to undo.
# Kuzu is single-writer: the uvicorn server MUST be stopped first.
set -euo pipefail
cd "$(dirname "$0")"

if lsof -i:8000 >/dev/null 2>&1; then
  echo "ERROR: something is listening on :8000 — stop the uvicorn server before backing up." >&2
  exit 1
fi

# Resolve the cognee package dir that holds .cognee_system / .data_storage.
COGNEE_DIR=$(venv/bin/python -c "import cognee,os;print(os.path.dirname(cognee.__file__))" 2>/dev/null)
SNAP=./memory_snapshot

for d in .cognee_system .data_storage; do
  if [ ! -d "$COGNEE_DIR/$d" ]; then
    echo "ERROR: expected data dir missing: $COGNEE_DIR/$d" >&2
    exit 1
  fi
done

rm -rf "$SNAP"
mkdir -p "$SNAP"
cp -r "$COGNEE_DIR/.cognee_system" "$SNAP/.cognee_system"
cp -r "$COGNEE_DIR/.data_storage"  "$SNAP/.data_storage"

echo "Backed up to $SNAP:"
du -sh "$SNAP/.cognee_system" "$SNAP/.data_storage"
