#!/usr/bin/env python3
"""
Merge a batch of fetched papers (JSON array on stdin, in fetch_papers.py /
fetch_new.py's output shape) into results.json, tagging each with the given
--special value and skipping any paper whose title is already in the file.

Usage:
    python3 fetch_papers.py -a "Savrasov" | python3 merge_results.py --special "Savrasov" --output results.json
"""

import argparse
import json
import sys
from pathlib import Path


def transform(paper: dict, special: str) -> dict:
    authors = [a for a in (paper.get("first_author", ""), paper.get("last_author", "")) if a]
    return {
        "paper": paper.get("url", ""),
        "title": paper.get("title", ""),
        "authors": authors,
        "date": paper.get("date", ""),
        "special": special,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge fetched papers into results.json")
    parser.add_argument("--special", default="", help="Value for the special field")
    parser.add_argument("--output", required=True, help="Path to results.json")
    args = parser.parse_args()

    new_papers = json.load(sys.stdin)

    output_path = Path(args.output)
    existing = json.loads(output_path.read_text()) if output_path.exists() else []
    seen_titles = {entry["title"] for entry in existing}

    added = 0
    for paper in new_papers:
        entry = transform(paper, args.special)
        if entry["title"] in seen_titles:
            continue
        seen_titles.add(entry["title"])
        existing.append(entry)
        added += 1

    output_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n")
    print(f"Merged {added} new paper(s) into {output_path.name} ({len(existing)} total).", file=sys.stderr)


if __name__ == "__main__":
    main()
