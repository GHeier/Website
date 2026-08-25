#!/usr/bin/env bash
# Runs each query in queries.json through fetch_papers.py, then fetches new
# arXiv papers (Strongly Correlated Electrons + Superconductivity) published
# since the last time this script ran. Logs each run to
# arxivreader/run_log.txt and tracks the cutoff in arxivreader/last_run.json.
# Every fetched paper is merged into results.json (deduped by title); papers
# from a queries.json entry are tagged with that entry's title/author in
# "special", papers from the new-since-last-run fetch get special="".
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
QUERIES="$SCRIPT_DIR/queries.json"
FETCHER="$SCRIPT_DIR/arxivreader/fetch_papers.py"
MERGER="$SCRIPT_DIR/arxivreader/merge_results.py"
RESULTS="$SCRIPT_DIR/results.json"

length=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(len(data))")

for i in $(seq 0 $((length - 1))); do
    title=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('title',''))")
    author=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('author',''))")
    number=$(python3 -c "import json; data=json.load(open('$QUERIES')); print(data[$i].get('number', 10))")

    args="-n $number"
    [ -n "$title" ] && args="$args -t \"$title\""
    [ -n "$author" ] && args="$args -a \"$author\""

    special="$title"
    [ -z "$special" ] && special="$author"

    echo "--- Query $((i+1)): title='$title' author='$author' n=$number ---" >&2
    eval python3 "$FETCHER" $args | python3 "$MERGER" --special "$special" --output "$RESULTS"
done

python3 "$SCRIPT_DIR/arxivreader/fetch_new.py" "$@" | python3 "$MERGER" --special "" --output "$RESULTS"
