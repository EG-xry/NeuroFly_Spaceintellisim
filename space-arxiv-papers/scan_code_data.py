#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan the PDFs under space/, extracting code repository / data repository / availability-statement links."""
import os, re, glob
from pdfminer.high_level import extract_text

OUT = os.path.dirname(os.path.abspath(__file__))

# Link/platform regexes
PATTERNS = {
    "GitHub": r"github\.com/[\w.\-]+/[\w.\-]+",
    "GitLab": r"gitlab\.com/[\w.\-/]+",
    "Bitbucket": r"bitbucket\.org/[\w.\-/]+",
    "Zenodo": r"zenodo\.org/[\w./\-]+|10\.5281/zenodo\.\d+",
    "OSF": r"osf\.io/[\w]+",
    "Figshare": r"figshare\.com/[\w./\-]+|10\.6084/m9\.figshare\.\d+",
    "Dryad": r"datadryad\.org/[\w./\-]+|10\.5061/dryad\.[\w]+",
    "GoogleDrive": r"drive\.google\.com/[\w./\-?=&]+",
    "HuggingFace": r"huggingface\.co/[\w./\-]+",
    "Colab": r"colab\.research\.google\.com/[\w./\-?=&]+",
}

# Key phrases for availability statements
AVAIL = [
    "code is available", "code will be available", "code and data",
    "data availability", "code availability", "available at",
    "available online", "open source", "publicly available",
    "source code", "our code", "reproduce", "repository",
]

def scan(path):
    try:
        text = extract_text(path) or ""
    except Exception as e:
        return {"error": str(e)}
    low = text.lower()
    hits = {}
    for name, pat in PATTERNS.items():
        found = sorted(set(re.findall(pat, text, flags=re.I)))
        if found:
            hits[name] = found[:5]
    avail = [a for a in AVAIL if a in low]
    return {"links": hits, "avail": avail}

def main():
    pdfs = sorted(glob.glob(os.path.join(OUT, "*.pdf")))
    lines = ["# Code and Data Availability Scan Results\n"]
    summary = []
    for p in pdfs:
        name = os.path.basename(p)
        aid = re.search(r"_([0-9]+\.[0-9]+)_", name)
        aid = aid.group(1) if aid else "?"
        r = scan(p)
        print(f"\n=== {name} ===")
        if r.get("error"):
            print(" parse failed:", r["error"]);
            lines.append(f"\n## {aid}\n- parse failed\n")
            continue
        has_code = any(k in r["links"] for k in
                       ["GitHub","GitLab","Bitbucket","Colab","HuggingFace"])
        has_data = any(k in r["links"] for k in
                       ["Zenodo","OSF","Figshare","Dryad","GoogleDrive"])
        tag = []
        if has_code: tag.append("code")
        if has_data: tag.append("data")
        tagstr = "+".join(tag) if tag else "(no link detected in main text)"
        summary.append((aid, tagstr, r["links"]))
        print(" open:", tagstr)
        for k, v in r["links"].items():
            print(f" - {k}: {v}")
        lines.append(f"\n## {aid} [{tagstr}]\n")
        if r["links"]:
            for k, v in r["links"].items():
                for u in v:
                    lines.append(f"- **{k}**: `{u}`")
        else:
            lines.append("- No explicit code/data repository link detected in the main text")
        if r["avail"]:
            lines.append(f"- Availability-statement phrases: {', '.join(r['avail'][:6])}")

    # Summary table
    head = ["\n---\n\n# Summary Table\n",
            "| arXiv | Availability | Main link |", "|---|---|---|"]
    for aid, tagstr, links in summary:
        first = ""
        for k, v in links.items():
            if v: first = f"{k}: {v[0]}"; break
        head.append(f"| {aid} | {tagstr} | {first} |")
    with open(os.path.join(OUT, "code_data_availability.md"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(head) + "\n" + "\n".join(lines))
    print("\n\nResults written to code_data_availability.md")

if __name__ == "__main__":
    main()
