#!/usr/bin/env python3
"""
build_connectome.py
===================
L1 core -- parses `data/connectome/raw/{neurons,connections}.csv` into a connectome
graph artifact that can be fed directly to FlyGM / SpaceIntelliSim:

    {edge_index, edge_weight, V_a, V_i, V_e, superclass, ids, n_neurons, meta}

Implements all steps of the data pipeline doc §1.5-1.8:
  Step1 load and field standardization Step4 three-way node partition (afferent/intrinsic/efferent)
  Step2 cleaning (drop unannotated/weak edges) Step5 signed weights W (EXC +, INH −, modulatory 0)
  Step3 ID↔index mapping Step6 COO edge_index [src,dst]
  §1.6 subgraph sampling (motor backbone priority + CX/MB spatial-seed priority + per-class stratified quotas)
  §1.8 baseline graphs (DP-Rewiring / ER)

Dual backend (graceful degradation)
-----------------------------------
* If numpy/scipy/torch are installed → output the standard `walk_*.pt` (torch.save).
* Otherwise → standard library produces an equivalent `walk_*.json` (edge_index/weight/partition/meta),
  so the entire L1 pipeline can verify logical correctness even on **bare Python**.
  (the .json artifact can be converted to .pt in one shot via json_to_pt() once the environment is installed)

Usage
-----
    python3 scripts/build_connectome.py --scale small
    python3 scripts/build_connectome.py --scale full
    python3 scripts/build_connectome.py --scale small --baselines
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys

# Make `import cx_mb_seed_ids` work from any cwd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cx_mb_seed_ids import is_spatial_seed # noqa: E402

RAW_DIR = os.path.join("data", "connectome", "raw")
OUT_DIR = os.path.join("data", "connectome")

# --- Neurotransmitter polarity (data pipeline doc Step5) ---
EXC = {"ACH", "ACETYLCHOLINE", "GLUT", "GLU", "ASP", "HIS"}
INH = {"GABA", "GLY"}
# The rest (modulatory: SER/DA/OCT, etc.) → 0

# --- Subgraph quotas (§1.6 QUOTA_SMALL) ---
QUOTA_SMALL = {
    "motor": 50, "descending": 100, "ascending": 80, "central": 300,
    "sensory": 200, "optic": 200, "visual_projection": 60,
    "visual_centrifugal": 60, "endocrine": 30,
}

# Backend detection
try:
    import numpy as np # noqa: F401
    import scipy.sparse as sp # noqa: F401
    import torch # noqa: F401
    HAVE_SCI = True
except Exception: # noqa: BLE001
    HAVE_SCI = False


# ===========================================================================
# Read + standardize + clean
# ===========================================================================
def _norm_key(d: dict, *cands, default=None):
    """Get a value from a row dict by candidate column names (case-insensitive)."""
    low = {k.lower(): k for k in d}
    for c in cands:
        if c.lower() in low:
            return d[low[c.lower()]]
    return default


def load_neurons(path: str):
    """→ list[dict(id, superclass, flow, cell_type, nt)] (unannotated rows already cleaned out)."""
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rid = _norm_key(r, "root_id", "id", "pt_root_id")
            sc = _norm_key(r, "super_class", "superclass", "class")
            flow = _norm_key(r, "flow", "flow_type")
            ct = _norm_key(r, "cell_type", "type", "hemibrain_type", default="")
            nt = _norm_key(r, "nt_type", "nt", "top_nt", default="")
            if not rid or not sc or not flow:
                continue # drop unannotated
            rows.append({
                "id": int(rid), "superclass": str(sc).strip().lower(),
                "flow": str(flow).strip().lower(),
                "cell_type": (ct or "").strip(),
                "nt": (nt or "").strip().upper(),
            })
    return rows


def load_connections(path: str):
    """→ list[(pre, post, syn, nt)]."""
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            pre = _norm_key(r, "pre_root_id", "pre", "pre_pt_root_id")
            post = _norm_key(r, "post_root_id", "post", "post_pt_root_id")
            syn = _norm_key(r, "syn_count", "syn", "count", default="1")
            nt = _norm_key(r, "nt_type", "nt", default="")
            if not pre or not post:
                continue
            try:
                rows.append((int(pre), int(post), int(float(syn)),
                             (nt or "").strip().upper()))
            except ValueError:
                continue
    return rows


def signed(nt: str, syn: int) -> float:
    if nt in EXC:
        return float(syn)
    if nt in INH:
        return -float(syn)
    return 0.0 # modulatory does not count toward the sign


# ===========================================================================
# Subgraph sampling (§1.6)
# ===========================================================================
def select_subgraph(neurons, quota, seed=0):
    """Return the set of retained neuron ids.

    Priority:
      1. Motor backbone (descending/motor) retained in full
      2. CX/MB spatial seeds (cell_type hit) retained in full ← this project's spatial-cognition core
      3. The rest sampled randomly by super_class stratified quota
    """
    rng = random.Random(seed)
    keep = set()
    # 1) Motor backbone
    for n in neurons:
        if n["superclass"] in ("motor", "descending"):
            keep.add(n["id"])
    # 2) CX/MB spatial seeds
    n_seed = 0
    for n in neurons:
        if n["cell_type"] and is_spatial_seed(n["cell_type"]):
            keep.add(n["id"])
            n_seed += 1
    # 3) Stratified quota
    by_sc: dict[str, list] = {}
    for n in neurons:
        by_sc.setdefault(n["superclass"], []).append(n["id"])
    for sc, q in quota.items():
        pool = [i for i in by_sc.get(sc, []) if i not in keep]
        rng.shuffle(pool)
        for i in pool[:max(0, q)]:
            keep.add(i)
    print(f"[subgraph] motor backbone + spatial seeds({n_seed}) + stratified quota → retained {len(keep)} neurons")
    return keep


# ===========================================================================
# Graph-construction core (backend-agnostic: first compute edge_index/weight/partition, then persist per backend)
# ===========================================================================
def build_graph(neurons, conns, keep_ids=None, version="783"):
    if keep_ids is not None:
        neurons = [n for n in neurons if n["id"] in keep_ids]
    valid = {n["id"] for n in neurons}

    # ID↔index (Step3)
    ids = [n["id"] for n in neurons]
    id2idx = {rid: i for i, rid in enumerate(ids)}
    N = len(ids)
    superclass = [n["superclass"] for n in neurons]
    cell_type = [n["cell_type"] for n in neurons]
    flow = [n["flow"] for n in neurons]

    # Three-way partition (Step4)
    V_a = [i for i in range(N) if flow[i] == "afferent"]
    V_i = [i for i in range(N) if flow[i] == "intrinsic"]
    V_e = [i for i in range(N) if flow[i] == "efferent"]

    # Signed-weight aggregation (Step5): W[post, pre] = Σ signed(nt)*syn, aggregated by (pre,post)
    agg: dict[tuple[int, int], float] = {}
    n_drop_invalid = 0
    n_mod = 0
    for pre, post, syn, nt in conns:
        if pre not in valid or post not in valid or pre == post:
            n_drop_invalid += 1
            continue
        w = signed(nt, syn)
        if w == 0.0:
            n_mod += 1
            continue
        key = (id2idx[pre], id2idx[post])
        agg[key] = agg.get(key, 0.0) + w
    agg = {k: v for k, v in agg.items() if v != 0.0}

    # COO edge_index [src=pre, dst=post] (Step6)
    src = [u for (u, v) in agg]
    dst = [v for (u, v) in agg]
    ew = [agg[(u, v)] for (u, v) in agg]

    n_pos = sum(1 for w in ew if w > 0)
    n_neg = sum(1 for w in ew if w < 0)

    graph = {
        "edge_index": [src, dst], # [2, E]
        "edge_weight": ew, # [E]
        "V_a": V_a, "V_i": V_i, "V_e": V_e,
        "superclass": superclass,
        "cell_type": cell_type,
        "ids": ids,
        "n_neurons": N,
        "meta": {
            "version": version, "n_edges": len(ew),
            "n_pos": n_pos, "n_neg": n_neg,
            "n_drop_invalid_edge": n_drop_invalid,
            "n_modulatory_zeroed": n_mod,
            "n_Va": len(V_a), "n_Vi": len(V_i), "n_Ve": len(V_e),
        },
    }
    return graph


# ===========================================================================
# Baseline graphs (§1.8): DP-Rewiring (degree-preserving) / ER (matching N,E)
# ===========================================================================
def baseline_rewire(graph, seed=0):
    """Degree-preserving random rewiring (unweighted, unit strength). Standard-library configuration model."""
    rng = random.Random(seed)
    N = graph["n_neurons"]
    src, dst = graph["edge_index"]
    # out/in degree sequence
    out_stubs, in_stubs = [], []
    for u in src:
        out_stubs.append(u)
    for v in dst:
        in_stubs.append(v)
    rng.shuffle(out_stubs)
    rng.shuffle(in_stubs)
    new_edges = set()
    for u, v in zip(out_stubs, in_stubs):
        if u != v:
            new_edges.add((u, v))
    nsrc = [u for (u, v) in new_edges]
    ndst = [v for (u, v) in new_edges]
    g = dict(graph)
    g["edge_index"] = [nsrc, ndst]
    g["edge_weight"] = [1.0] * len(nsrc) # unit weight
    g["meta"] = dict(graph["meta"])
    g["meta"].update({"baseline": "dp_rewire", "n_edges": len(nsrc),
                      "n_pos": len(nsrc), "n_neg": 0})
    return g


def baseline_er(graph, seed=0):
    """Erdős-Rényi: random directed graph matching node/edge counts (unweighted)."""
    rng = random.Random(seed + 1)
    N = graph["n_neurons"]
    E = len(graph["edge_weight"])
    edges = set()
    guard = 0
    while len(edges) < E and guard < E * 20:
        u = rng.randrange(N)
        v = rng.randrange(N)
        if u != v:
            edges.add((u, v))
        guard += 1
    nsrc = [u for (u, v) in edges]
    ndst = [v for (u, v) in edges]
    g = dict(graph)
    g["edge_index"] = [nsrc, ndst]
    g["edge_weight"] = [1.0] * len(nsrc)
    g["meta"] = dict(graph["meta"])
    g["meta"].update({"baseline": "er", "n_edges": len(nsrc),
                      "n_pos": len(nsrc), "n_neg": 0})
    return g


# ===========================================================================
# Persistence (dual backend)
# ===========================================================================
def save_graph(graph, out_base: str):
    """Save as .pt (if torch is available) or .json (degraded). Returns the actual path."""
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    if HAVE_SCI:
        path = out_base + ".pt"
        obj = {
            "edge_index": torch.tensor(graph["edge_index"], dtype=torch.long),
            "edge_weight": torch.tensor(graph["edge_weight"], dtype=torch.float32),
            "V_a": torch.tensor(graph["V_a"], dtype=torch.long),
            "V_i": torch.tensor(graph["V_i"], dtype=torch.long),
            "V_e": torch.tensor(graph["V_e"], dtype=torch.long),
            "superclass": graph["superclass"],
            "cell_type": graph["cell_type"],
            "ids": graph["ids"],
            "n_neurons": graph["n_neurons"],
            "meta": graph["meta"],
        }
        torch.save(obj, path)
    else:
        path = out_base + ".json"
        with open(path, "w") as f:
            json.dump(graph, f)
    return path


def json_to_pt(json_path: str):
    """Once the scientific environment is installed, convert the degraded .json output to a standard .pt."""
    if not HAVE_SCI:
        print("numpy/scipy/torch are required to convert to .pt", file=sys.stderr)
        return None
    with open(json_path) as f:
        g = json.load(f)
    out_base = json_path[:-5] if json_path.endswith(".json") else json_path
    return save_graph(g, out_base)


# ===========================================================================
def print_stats(graph, title):
    m = graph["meta"]
    print(f"\n=== {title} ===")
    print(f" N={graph['n_neurons']} E={m['n_edges']} "
          f"(+{m['n_pos']} / -{m['n_neg']})")
    print(f" partition: V_a={m['n_Va']} V_i={m['n_Vi']} V_e={m['n_Ve']}")
    print(f" dropped invalid edges={m['n_drop_invalid_edge']} modulatory zeroed={m['n_modulatory_zeroed']}")
    # superclass counts
    from collections import Counter
    c = Counter(graph["superclass"])
    print(" superclass:", dict(c))


def main():
    ap = argparse.ArgumentParser(description="Build the FlyWire v783 connectome graph artifact")
    ap.add_argument("--scale", choices=["small", "full"], default="small")
    ap.add_argument("--version", default="783")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--neurons", default=os.path.join(RAW_DIR, "neurons.csv"))
    ap.add_argument("--connections", default=os.path.join(RAW_DIR, "connections.csv"))
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--baselines", action="store_true",
                    help="additionally generate DP-Rewiring / ER baseline graphs")
    ap.add_argument("--to-pt", default=None,
                    help="convert an existing .json artifact to .pt (requires the scientific environment)")
    args = ap.parse_args()

    if args.to_pt:
        out = json_to_pt(args.to_pt)
        print("conversion done →", out)
        return

    if not os.path.exists(args.neurons) or not os.path.exists(args.connections):
        print(f"[error] missing raw data: {args.neurons} / {args.connections}\n"
              f"please run first: python3 scripts/download_connectome.py --source mock",
              file=sys.stderr)
        sys.exit(1)

    backend = "torch/.pt" if HAVE_SCI else "standard library/.json (degraded)"
    print(f"== build_connectome scale={args.scale} backend={backend} ==")

    neurons = load_neurons(args.neurons)
    conns = load_connections(args.connections)
    print(f"[load] neurons={len(neurons)} connections(raw)={len(conns)}")

    keep = None
    if args.scale == "small":
        keep = select_subgraph(neurons, QUOTA_SMALL, seed=args.seed)

    graph = build_graph(neurons, conns, keep_ids=keep, version=args.version)
    print_stats(graph, f"walk_{args.scale}")

    out_base = os.path.join(args.out_dir, f"walk_{args.scale}")
    path = save_graph(graph, out_base)
    print(f"\n[save] → {path}")

    if args.baselines:
        rw = baseline_rewire(graph, seed=args.seed)
        er = baseline_er(graph, seed=args.seed)
        p1 = save_graph(rw, os.path.join(args.out_dir, f"rewired_{args.scale}"))
        p2 = save_graph(er, os.path.join(args.out_dir, f"er_{args.scale}"))
        print(f"[save] baseline → {p1}")
        print(f"[save] baseline → {p2}")

    print("\n== done ==")


if __name__ == "__main__":
    main()
