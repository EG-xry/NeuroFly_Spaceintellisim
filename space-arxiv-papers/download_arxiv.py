#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Search for and download Drosophila spatial-cognition arXiv papers into the space folder."""
import os, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET

PROXY = "http://127.0.0.1:7897"
OUT = os.path.dirname(os.path.abspath(__file__))
opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (arxiv-fetch)")]

NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

# Multiple query sets targeting the Drosophila "spatial cognition / navigation" topic
QUERIES = [
    'all:drosophila AND all:"central complex"',
    'all:drosophila AND all:navigation',
    'all:drosophila AND all:"head direction"',
    'all:drosophila AND all:"ring attractor"',
    'all:drosophila AND all:"path integration"',
    'all:fly AND all:"ellipsoid body"',
    'all:drosophila AND all:"spatial memory"',
    'all:connectome AND all:drosophila AND all:navigation',
    'all:fly AND all:"compass" AND all:neural',
    'all:drosophila AND all:"fan-shaped body"',
    'all:insect AND all:navigation AND all:"neural network"',
    'all:drosophila AND all:"goal-directed" AND all:steering',
]

def search(query, n=8):
    url = ("https://export.arxiv.org/api/query?"
           + urllib.parse.urlencode({
               "search_query": query, "start": 0, "max_results": n,
               "sortBy": "relevance", "sortOrder": "descending"}))
    try:
        data = opener.open(url, timeout=40).read()
    except Exception as e:
        print(f" ! query failed: {e}")
        return []
    root = ET.fromstring(data)
    out = []
    for e in root.findall("a:entry", NS):
        aid = e.find("a:id", NS).text.strip()
        m = re.search(r"abs/([0-9]+\.[0-9]+)", aid)
        if not m:
            continue
        arxiv_id = m.group(1)
        title = " ".join(e.find("a:title", NS).text.split())
        pub = e.find("a:published", NS).text[:4]
        out.append({"id": arxiv_id, "title": title, "year": pub})
    return out

def sanitize(s, n=80):
    s = re.sub(r"[^\w\s-]", "", s).strip()
    s = re.sub(r"\s+", "_", s)
    return s[:n]

def download_pdf(arxiv_id, fname):
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    path = os.path.join(OUT, fname)
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        print(f" = already exists: {fname}")
        return True
    try:
        data = opener.open(url, timeout=90).read()
        if data[:4] != b"%PDF":
            print(f" ! not a PDF: {arxiv_id}")
            return False
        with open(path, "wb") as f:
            f.write(data)
        print(f" {fname} ({len(data)//1024} KB)")
        return True
    except Exception as e:
        print(f" ! download failed {arxiv_id}: {e}")
        return False

def main():
    seen, papers = set(), []
    for q in QUERIES:
        print(f"search: {q}")
        for p in search(q, 8):
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            papers.append(p)
        time.sleep(3)
        if len(papers) >= 35:
            break

    print(f"\n{len(papers)} candidate papers; starting download of the target 20...\n")
    saved = []
    for p in papers:
        if len(saved) >= 20:
            break
        fname = f"{p['year']}_{p['id']}_{sanitize(p['title'])}.pdf"
        if download_pdf(p["id"], fname):
            saved.append({**p, "file": fname})
        time.sleep(2)

    # Write the list
    with open(os.path.join(OUT, "papers_list.md"), "w", encoding="utf-8") as f:
        f.write("# Drosophila Spatial-Related arXiv Paper List\n\n")
        f.write(f"{len(saved)} papers downloaded.\n\n")
        f.write("| # | Year | arXiv ID | Title | File |\n|---|---|---|---|---|\n")
        for i, p in enumerate(saved, 1):
            f.write(f"| {i} | {p['year']} | [{p['id']}](https://arxiv.org/abs/{p['id']}) | {p['title']} | `{p['file']}` |\n")
    print(f"\nDone: downloaded {len(saved)} papers; see papers_list.md for the list")

if __name__ == "__main__":
    main()
