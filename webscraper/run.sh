#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
QUERIES="$SCRIPT_DIR/queries.json"
FETCHER="$SCRIPT_DIR/arxivreader/fetch_papers.py"

length=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(len(data))")

for i in $(seq 0 $((length - 1))); do
    title=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('title',''))")
    author=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('author',''))")
    number=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('number', 10))")

    args="-n $number"
    [ -n "$title" ] && args="$args -t \"$title\""
    [ -n "$author" ] && args="$args -a \"$author\""

    echo "--- Query $((i+1)): title='$title' author='$author' n=$number ---" >&2
    eval python3 "$FETCHER" $args
done
