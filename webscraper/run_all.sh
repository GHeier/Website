#!/usr/bin/env bash
# Fetch arXiv papers (Strongly Correlated Electrons + Superconductivity)
# published since the last time this script ran. Logs each run to
# arxivreader/run_log.txt and tracks the cutoff in arxivreader/last_run.json.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/arxivreader/fetch_new.py" "$@"
