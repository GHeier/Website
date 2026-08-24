#!/usr/bin/env python3
"""
Fetch arXiv papers in given categories published since the last time this
script was run. Tracks the last-run timestamp per category set in
last_run.json (next to this file) and appends one line per run to
run_log.txt. On the very first run (no prior state), "since" defaults to
the start of the current month.

Usage:
    python3 fetch_new.py
    python3 fetch_new.py -c cond-mat.str-el -c cond-mat.supr-con
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ATOM_NS = "http://www.w3.org/2005/Atom"
SCRIPT_DIR = Path(__file__).resolve().parent
STATE_FILE = SCRIPT_DIR / "last_run.json"
LOG_FILE = SCRIPT_DIR / "run_log.txt"
DEFAULT_CATEGORIES = ["cond-mat.str-el", "cond-mat.supr-con"]
PAGE_SIZE = 100
MAX_PAGES = 10  # safety cap: 1000 papers per run
API_DELAY_SECONDS = 3  # arXiv asks for no more than one request per 3s


def state_key(categories: list[str]) -> str:
    return ",".join(sorted(categories))


def load_last_run(categories: list[str]) -> str | None:
    if not STATE_FILE.exists():
        return None
    state = json.loads(STATE_FILE.read_text())
    return state.get(state_key(categories))


def save_last_run(categories: list[str], when: str) -> None:
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    state[state_key(categories)] = when
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n")


def log_run(categories: list[str], since: str, found: int) -> None:
    line = (f"{datetime.now(timezone.utc).isoformat()}  "
            f"categories={','.join(categories)}  since={since}  new={found}\n")
    with LOG_FILE.open("a") as f:
        f.write(line)


def month_start_utc() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


def parse_entries(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    papers = []
    for entry in root.findall(f"{{{ATOM_NS}}}entry"):
        title = entry.findtext(f"{{{ATOM_NS}}}title", "").strip().replace("\n", " ")
        link = ""
        for l in entry.findall(f"{{{ATOM_NS}}}link"):
            if l.get("rel") == "alternate" or l.get("type") == "text/html":
                link = l.get("href", "")
                break
        if not link:
            link = entry.findtext(f"{{{ATOM_NS}}}id", "").strip()

        authors = [a.findtext(f"{{{ATOM_NS}}}name", "").strip()
                   for a in entry.findall(f"{{{ATOM_NS}}}author")]
        published = entry.findtext(f"{{{ATOM_NS}}}published", "").strip()

        papers.append({
            "source": "arXiv",
            "title": title,
            "url": link,
            "date": published[:10] if published else "",
            "published": published,
            "first_author": authors[0] if authors else "",
            "last_author": authors[-1] if len(authors) > 1 else "",
        })
    return papers


def fetch_page(query: str, start: int, n: int) -> list[dict]:
    params = urllib.parse.urlencode({
        "search_query": query,
        "start": start,
        "max_results": n,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    url = f"https://export.arxiv.org/api/query?{params}"
    with urllib.request.urlopen(url) as response:
        xml_bytes = response.read()
    return parse_entries(xml_bytes)


def fetch_since(categories: list[str], since: str) -> list[dict]:
    query = "(" + " OR ".join(f"cat:{c}" for c in categories) + ")"
    since_dt = datetime.fromisoformat(since.replace("Z", "+00:00"))

    results = []
    start = 0
    for page_num in range(MAX_PAGES):
        if page_num > 0:
            time.sleep(API_DELAY_SECONDS)
        page = fetch_page(query, start, PAGE_SIZE)
        if not page:
            break

        reached_cutoff = False
        for paper in page:
            pub_dt = datetime.fromisoformat(paper["published"].replace("Z", "+00:00"))
            if pub_dt <= since_dt:
                reached_cutoff = True
                break
            results.append(paper)

        if reached_cutoff or len(page) < PAGE_SIZE:
            break
        start += PAGE_SIZE

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Fetch arXiv papers in given categories published since the last run")
    parser.add_argument("-c", "--category", action="append",
                         help="arXiv category (repeatable). "
                              "Default: cond-mat.str-el, cond-mat.supr-con")
    args = parser.parse_args()

    categories = args.category or DEFAULT_CATEGORIES
    since = load_last_run(categories) or month_start_utc()
    run_time = datetime.now(timezone.utc).isoformat()

    print(f"Categories: {', '.join(categories)}", file=sys.stderr)
    print(f"Since: {since}", file=sys.stderr)

    papers = fetch_since(categories, since)
    for p in papers:
        del p["published"]  # keep output shape consistent with fetch_papers.py

    print(json.dumps(papers, indent=2, ensure_ascii=False))

    log_run(categories, since, len(papers))
    save_last_run(categories, run_time)

    print(f"Found {len(papers)} new paper(s). Logged to {LOG_FILE.name}.", file=sys.stderr)
