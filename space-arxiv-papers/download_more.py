#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download additional, more targeted Drosophila/insect spatial-navigation papers to reach a total of 20."""
import os, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET

PROXY = "http://127.0.0.1:7897"
OUT = os.path.dirname(os.path.abspath(__file__))
opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
opener.addheaders = [("User-Agent", "Mozilla/5.0 (arxiv-fetch)")]
NS = {"a": "http://www.w3.org/2005/Atom"}

# More focused queries on "spatial / navigation / heading / attractor"
QUERIES = [
    'abs:"central complex" AND abs:navigation',
    'abs:"ring attractor" AND abs:fly',
    'abs:insect AND abs:"path integration"',
    'abs:"head direction" AND abs:attractor',
    'abs:drosophila AND abs:"spatial" AND abs:orientation',
    'abs:insect AND abs:navigation AND abs:connectome',
    'abs:"ellipsoid body" AND abs:heading',
    'abs:bee AND abs:navigation AND abs:neural',
    'abs:"vector navigation" AND abs:insect',
    'abs:drosophila AND abs:"visual place"',
]

def existing_ids():
    ids = set()
    for f in os.listdir(OUT):
        m = re.search(r"_([0-9]+\.[0-9]+)_", f)
        if m:
            ids.add(m.group(1))
    return ids

def search(query, n=6):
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
        m = re.search(r"abs/([0-9]+\.[0-9]+)", e.find("a:id", NS).text)
        if not m:
            continue
        out.append({"id": m.group(1),
                    "title": " ".join(e.find("a:title", NS).text.split()),
                    "year": e.find("a:published", NS).text[:4]})
    return out

def sanitize(s, n=80):
    return re.sub(r"\s+", "_", re.sub(r"[^\w\s-]", "", s).strip())[:n]

def download_pdf(aid, fname):
    path = os.path.join(OUT, fname)
    try:
        data = opener.open(f"https://arxiv.org/pdf/{aid}", timeout=90).read()
        if data[:4] != b"%PDF":
            return False
        open(path, "wb").write(data)
        print(f" {fname} ({len(data)//1024} KB)")
        return True
    except Exception as e:
        print(f" ! failed {aid}: {e}")
        return False

def main():
    have = existing_ids()
    need = 20 - len([f for f in os.listdir(OUT) if f.endswith(".pdf")])
    print(f"already have {len(have)} papers; need {need} more\n")
    cands = []
    seen = set(have)
    for q in QUERIES:
        print(f"search: {q}")
        for p in search(q):
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            cands.append(p)
        time.sleep(3)
    added = 0
    for p in cands:
        if added >= need:
            break
        fname = f"{p['year']}_{p['id']}_{sanitize(p['title'])}.pdf"
        if download_pdf(p["id"], fname):
            added += 1
        time.sleep(2)
    print(f"\nAdded {added} papers; current total "
          f"{len([f for f in os.listdir(OUT) if f.endswith('.pdf')])} papers")

if __name__ == "__main__":
    main()
