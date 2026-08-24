#!/usr/bin/env python3
"""
Fetch the last N papers from arXiv matching a search query.
Outputs JSON in the same shape as mypapers.json: [{ source, title, url, date }]

Usage:
    python fetch_papers.py -t "nickelate superconductivity"
    python fetch_papers.py -a "Savrasov" -n 20
    python fetch_papers.py -t "superconductivity" -a "Heier"
    python fetch_papers.py -t "strange metal" -n 5 > papers.json
"""

import json
import argparse
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

ATOM_NS = "http://www.w3.org/2005/Atom"
CATEGORY = "cond-mat"


def build_query(title: str | None, author: str | None) -> str:
    parts = []
    if title:
        title_parts = " AND ".join(f"ti:{term}" for term in title.split())
        abs_parts = " AND ".join(f"abs:{term}" for term in title.split())
        parts.append(f"({title_parts} OR {abs_parts})")
    if author:
        parts.append(f"au:{author}")
    parts.append(f"cat:{CATEGORY}*")
    return " AND ".join(parts) if parts else f"cat:{CATEGORY}*"


def fetch_papers(query: str, n: int) -> list[dict]:
    params = urllib.parse.urlencode({
        "search_query": query,
        "start": 0,
        "max_results": n,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    url = f"https://export.arxiv.org/api/query?{params}"

    with urllib.request.urlopen(url) as response:
        xml = response.read()

    root = ET.fromstring(xml)
    papers = []

    for entry in root.findall(f"{{{ATOM_NS}}}entry"):
        title = entry.findtext(f"{{{ATOM_NS}}}title", "").strip().replace("\n", " ")
        url = ""
        for link in entry.findall(f"{{{ATOM_NS}}}link"):
            if link.get("rel") == "alternate" or link.get("type") == "text/html":
                url = link.get("href", "")
                break
        if not url:
            url = entry.findtext(f"{{{ATOM_NS}}}id", "").strip()

        authors = [a.findtext(f"{{{ATOM_NS}}}name", "").strip()
                   for a in entry.findall(f"{{{ATOM_NS}}}author")]
        first_author = authors[0] if authors else ""
        last_author = authors[-1] if len(authors) > 1 else ""

        published = entry.findtext(f"{{{ATOM_NS}}}published", "").strip()
        date = published[:10] if published else ""

        papers.append({
            "source": "arXiv",
            "title": title,
            "url": url,
            "date": date,
            "first_author": first_author,
            "last_author": last_author,
        })

    return papers


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch papers from arXiv")
    parser.add_argument("-t", "--title", help="Search terms in title")
    parser.add_argument("-a", "--author", help="Author name")
    parser.add_argument("-n", "--number", type=int, default=10, help="Number of results (default: 10)")
    args = parser.parse_args()

    query = build_query(args.title, args.author)
    import sys
    print(f"Query: {query}", file=sys.stderr)
    papers = fetch_papers(query, args.number)
    print(json.dumps(papers, indent=2, ensure_ascii=False))
