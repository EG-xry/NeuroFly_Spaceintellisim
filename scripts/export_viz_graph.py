#!/usr/bin/env python3
"""
export_viz_graph.py
===================
Export the real FlyWire v783 connectome subgraph (`data/connectome/walk_small.pt`/`.json`) as
**compact JSON for browser visualization** (`sis-pc/app/connectome_viz.json`), to replace
the hand-written simplified neuron graph in [`sis-pc/app/graph.js`](../sis-pc/app/graph.js).

What it does
------------
1. Group the subgraph neurons by **CX/MB functional module** (EPG/PEN/ER/KC/DAN/MBON/FB/PFL/DN
   + sensory/visual/motor interfaces), aligned with the 11 SpaceIntelliSim modules.
2. **Downsample** each module to a count suitable for visualization (to avoid thousands of nodes
   smearing into a blob), preferentially keeping neurons with **high inter-module connectivity**
   (information hubs) when downsampling.
3. Assign **canvas layout coordinates** to each module (following graph.js's biological placement:
   sensory→ER→EPG ring→PEN→[KC→DAN→MBON]→FB→PFL→DN→motor).
4. Preserve the **real root_id**, real cell_type, and real intra-/inter-module edges (signed weights).

Produced JSON structure (consumed directly by graph.js)
----------------------------------
{
  "meta": {...},
  "nodes": [{ "id":"EPG#0", "rootId":720..., "label":"EPG",
              "mod":"EPG", "type":"intr", "x":0.42, "y":0.40 }, ...],
  "edges": [[srcIdx, dstIdx, signWeight], ...],
  "modules": { "EPG":[idx...], "KC":[idx...], ... } # for batch-driving activation
}

Usage
----
    .venv/bin/python scripts/export_viz_graph.py
    .venv/bin/python scripts/export_viz_graph.py --per-module 14 --in data/connectome/walk_small.pt
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Backend: prefer torch to read .pt, otherwise read .json
try:
    import torch
    HAVE_TORCH = True
except Exception: # noqa: BLE001
    HAVE_TORCH = False

DEFAULT_IN = os.path.join("data", "connectome", "walk_small.pt")
DEFAULT_OUT = os.path.join("sis-pc", "app", "connectome_viz.json")

# module → (display label, node type aff/intr/eff/mem, canvas layout)
# layout aligned with graph.js: sensory/visual (left) → ER → EPG ring (center) → PEN → KC/DAN/MBON (bottom)
# → FB → PFL → DN → motor (right)
MODULE_LAYOUT = {
    "SEN": ("Sensory", "aff", (0.06, 0.42)),
    "VIS": ("Visual", "aff", (0.06, 0.66)),
    "ER": ("ER", "aff", (0.20, 0.30)),
    "EPG": ("E-PG", "intr", (0.42, 0.40)), # ring, special layout
    "PEN": ("P-EN", "intr", (0.40, 0.74)),
    "KC": ("KC", "mem", (0.20, 0.86)),
    "DAN": ("DAN", "mem", (0.34, 0.92)),
    "MBON": ("MBON", "mem", (0.48, 0.90)),
    "FB": ("FB·hΔ", "intr", (0.64, 0.56)),
    "PFL": ("PFL3", "eff", (0.76, 0.40)),
    "DN": ("DN", "eff", (0.88, 0.52)),
    "MOT": ("Motor", "eff", (0.94, 0.70)),
}
# upper limit on node count visually allotted per module (EPG fixed at 16 for the ring)
DEFAULT_QUOTA = {
    "SEN": 1, "VIS": 1, "ER": 10, "EPG": 16, "PEN": 8,
    "KC": 14, "DAN": 6, "MBON": 8, "FB": 12, "PFL": 8, "DN": 3, "MOT": 1,
}


def module_of(cell_type: str):
    """Real cell_type → functional module (prefix match). Returns None for non-spatial-core neurons."""
    t = (cell_type or "").upper().replace("-", "").replace("_", "").replace(" ", "")
    for seg in t.split(","):
        if not seg:
            continue
        if seg.startswith("EPG"):
            return "EPG"
        if seg.startswith(("PEN", "PEG")):
            return "PEN"
        if seg.startswith(("ER", "EXR")):
            return "ER"
        if seg.startswith("KC"):
            return "KC"
        if seg.startswith(("DAN", "PAM", "PPL1")):
            return "DAN"
        if seg.startswith("MBON"):
            return "MBON"
        if seg.startswith(("PFN", "HDELTA", "VDELTA", "FC", "FS", "TUBU")):
            return "FB"
        if seg.startswith("PFL"):
            return "PFL"
        if seg.startswith(("DNA01", "DNA02")):
            return "DN"
    return None


def superclass_module(sc: str):
    """Non-spatial-core neurons: assign to sensory/visual/motor interfaces by super_class."""
    sc = (sc or "").lower()
    if sc in ("sensory", "ascending"):
        return "SEN"
    if sc in ("optic", "visual_projection", "visual_centrifugal"):
        return "VIS"
    if sc in ("motor", "descending"):
        return "MOT"
    return None


def load_graph(path: str):
    if path.endswith(".pt"):
        if not HAVE_TORCH:
            sys.exit("torch is required to read .pt; or pass in a .json")
        g = torch.load(path, weights_only=False)
        return {
            "edge_index": [g["edge_index"][0].tolist(), g["edge_index"][1].tolist()],
            "edge_weight": g["edge_weight"].tolist(),
            "superclass": list(g.get("superclass", [])),
            "cell_type": list(g.get("cell_type", [])),
            "ids": list(g.get("ids", [])),
            "n_neurons": int(g["n_neurons"]), "meta": dict(g.get("meta", {})),
        }
    with open(path) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description="Export real connectome visualization subgraph JSON")
    ap.add_argument("--in", dest="inp", default=DEFAULT_IN)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--per-module", type=int, default=None,
                    help="uniformly override the per-module node limit (defaults to the built-in quota)")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    src_path = args.inp
    if not os.path.exists(src_path):
        alt = src_path.replace(".pt", ".json")
        if os.path.exists(alt):
            src_path = alt
        else:
            sys.exit(f"Input not found: {args.inp}")

    g = load_graph(src_path)
    N = g["n_neurons"]
    ct = g["cell_type"]
    sc = g["superclass"]
    ids = g["ids"] if g.get("ids") else list(range(N))
    src, dst = g["edge_index"]
    ew = g["edge_weight"]

    quota = dict(DEFAULT_QUOTA)
    if args.per_module:
        for k in quota:
            if k not in ("SEN", "VIS", "MOT", "EPG"):
                quota[k] = args.per_module

    # 1) each original neuron → module
    nmod = [None] * N
    for i in range(N):
        m = module_of(ct[i]) or superclass_module(sc[i])
        nmod[i] = m

    # 2) compute each neuron's "inter-module connectivity" (count of cross-module edges), used to preferentially keep hubs
    deg = [0] * N
    for k in range(len(src)):
        a, b = src[k], dst[k]
        if nmod[a] and nmod[b] and nmod[a] != nmod[b]:
            deg[a] += 1
            deg[b] += 1

    # 3) downsample each module by descending deg to pick representatives
    import random
    rng = random.Random(args.seed)
    by_mod = {}
    for i in range(N):
        if nmod[i] in quota:
            by_mod.setdefault(nmod[i], []).append(i)
    chosen = {} # mod -> [orig_idx...]
    for m, pool in by_mod.items():
        pool.sort(key=lambda i: (-deg[i], rng.random()))
        chosen[m] = pool[:quota[m]]

    # ensure interface modules have at least 1 placeholder (even if the subgraph has no corresponding neuron)
    for m in ("SEN", "VIS", "MOT"):
        if not chosen.get(m):
            chosen[m] = [-1] # virtual placeholder (rootId set to 0)

    # 4) build orig_idx -> viz node idx, and compute layout coordinates at the same time
    nodes = []
    orig2viz = {}
    modules = {}

    def layout_xy(mod, k, total):
        label, ntype, (bx, by) = MODULE_LAYOUT[mod]
        if mod == "EPG": # ring layout
            a = k / max(1, total) * 2 * math.pi - math.pi / 2
            return (0.42 + 0.09 * math.cos(a), 0.42 + 0.16 * math.sin(a))
        if total <= 1:
            return (bx, by)
        # other modules: scatter in a small cluster near the anchor point
        cols = math.ceil(math.sqrt(total))
        r = k // cols
        c = k % cols
        return (bx + (c - (cols - 1) / 2) * 0.035,
                by + (r - 0.5) * 0.045)

    for m in MODULE_LAYOUT:
        sel = chosen.get(m, [])
        modules[m] = []
        for k, oi in enumerate(sel):
            vidx = len(nodes)
            label, ntype, _ = MODULE_LAYOUT[m]
            x, y = layout_xy(m, k, len(sel))
            # root_id is an 18-digit integer that exceeds the JS safe integer (2^53), so it must be transmitted as a **string**,
            # otherwise JSON.parse will truncate precision (...194 → ...100), causing Codex links to point to the wrong neuron.
            root = str(int(ids[oi])) if oi >= 0 else "0"
            real_ct = ct[oi] if oi >= 0 else ""
            nodes.append({
                "id": f"{m}#{k}", "rootId": root, "mod": m,
                "label": label if (k == 0 or m == "EPG") else "",
                "cellType": real_ct, "type": ntype,
                "x": round(x, 4), "y": round(y, 4),
            })
            if oi >= 0:
                orig2viz[oi] = vidx
            modules[m].append(vidx)

    # 5) real edges (both endpoints selected) - aggregate signed weights, preserve direction
    sel_set = set(orig2viz)
    eagg = {}
    for k in range(len(src)):
        a, b = src[k], dst[k]
        if a in sel_set and b in sel_set:
            va, vb = orig2viz[a], orig2viz[b]
            if va == vb:
                continue
            eagg[(va, vb)] = eagg.get((va, vb), 0.0) + ew[k]

    # 6) add "interface→core" guide edges (to keep the sensory/visual/motor interfaces connected in the graph),
    # only when real edges don't cover it, add a few structural guide edges (weight marked 0 = structural)
    def ensure_edge(mod_a, mod_b):
        aidx = modules.get(mod_a, [])
        bidx = modules.get(mod_b, [])
        if not aidx or not bidx:
            return
        # skip if there is already a real edge between the two modules
        has = any((u in aidx and v in bidx) for (u, v) in eagg)
        if has:
            return
        eagg[(aidx[0], bidx[0])] = 0.0 # structural guide edge

    ensure_edge("SEN", "ER")
    ensure_edge("VIS", "ER")
    ensure_edge("VIS", "KC")
    ensure_edge("PFL", "DN")
    ensure_edge("DN", "MOT")
    ensure_edge("MBON", "FB")

    edges = [[u, v, round(w, 3)] for (u, v), w in eagg.items()]

    out = {
        "meta": {
            "source": os.path.basename(src_path),
            "version": g.get("meta", {}).get("version", "783"),
            "n_nodes": len(nodes), "n_edges": len(edges),
            "n_real_edges": sum(1 for e in edges if e[2] != 0.0),
            "note": "Real FlyWire v783 CX/MB spatial circuit subgraph (module downsampled, real root_id and connections preserved)",
        },
        "nodes": nodes,
        "edges": edges,
        "modules": modules,
    }

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(args.out, "w") as f:
        f.write(payload)

    # additionally produce a .js wrapper (under file:// fetch is restricted by CORS, injecting via <script> is most robust)
    js_path = os.path.splitext(args.out)[0] + "_data.js"
    with open(js_path, "w") as f:
        f.write("// Auto-generated by scripts/export_viz_graph.py - real FlyWire v783 CX/MB subgraph\n")
        f.write("// For graph.js to load (window.CONNECTOME). Do not edit by hand.\n")
        f.write("window.CONNECTOME = " + payload + ";\n")

    print(f"== Exported visualization subgraph → {args.out} ==")
    print(f" + JS wrapper → {js_path}")
    print(f" {len(nodes)} nodes, {len(edges)} edges "
          f"(real {out['meta']['n_real_edges']} / structural guide {len(edges)-out['meta']['n_real_edges']})")
    print(" node count per module:", {m: len(v) for m, v in modules.items() if v})


if __name__ == "__main__":
    main()
