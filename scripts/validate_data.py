#!/usr/bin/env python3
"""
validate_data.py
================
L1 acceptance -- verify whether the connectome graph artifact meets all the exit
criteria of the data pipeline doc §3.2 / local-execution-plan L1:

  [1] edge_index shape [2, E], edge_weight length = E
  [2] V_a / V_i / V_e all three classes **non-empty**
  [3] the three classes are **mutually exclusive and complete** (union = all nodes, no overlap)
  [4] signed weights have **both positive and negative edges** (neurotransmitter polarity took effect)
  [5] (spatial-project specific) the subgraph contains CX/MB spatial-seed neurons (EPG/PFL3/KC/MBON...)

Supports both .pt (torch) and .json (degraded) artifacts, auto-detected.

Usage
-----
    python3 scripts/validate_data.py # validate the default small artifact
    python3 scripts/validate_data.py data/connectome/walk_small.json
    python3 scripts/validate_data.py data/connectome/walk_full.pt
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cx_mb_seed_ids import is_spatial_seed # noqa: E402

OUT_DIR = os.path.join("data", "connectome")


def load_graph(path: str) -> dict:
    """Load .pt or .json, normalized into a python-list view."""
    if path.endswith(".pt"):
        import torch
        g = torch.load(path, weights_only=False)
        return {
            "edge_index": g["edge_index"].tolist(),
            "edge_weight": g["edge_weight"].tolist(),
            "V_a": g["V_a"].tolist(), "V_i": g["V_i"].tolist(),
            "V_e": g["V_e"].tolist(),
            "superclass": list(g.get("superclass", [])),
            "cell_type": list(g.get("cell_type", [])),
            "n_neurons": int(g["n_neurons"]), "meta": dict(g.get("meta", {})),
        }
    with open(path) as f:
        return json.load(f)


class Checker:
    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, cond: bool, label: str, detail: str = ""):
        mark = "" if cond else ""
        line = f" {mark} {label}"
        if detail:
            line += f" ({detail})"
        print(line)
        if cond:
            self.passed += 1
        else:
            self.failed += 1
        return cond


def validate_graph(path: str, expect_baseline: bool = False) -> bool:
    print(f"\n── validating {path} ──")
    g = load_graph(path)
    c = Checker()

    ei = g["edge_index"]
    ew = g["edge_weight"]
    N = g["n_neurons"]
    meta = g.get("meta", {})

    # [1] Shape
    c.check(len(ei) == 2, "edge_index shape is [2, E]", f"got {len(ei)} rows")
    E = len(ei[0]) if ei else 0
    c.check(len(ew) == E, "edge_weight length == E", f"E={E}, |w|={len(ew)}")
    c.check(E == len(ei[1]), "src/dst equal length", f"{len(ei[0])} vs {len(ei[1])}")

    # Index range valid
    if E:
        mx = max(max(ei[0]), max(ei[1]))
        mn = min(min(ei[0]), min(ei[1]))
        c.check(0 <= mn and mx < N, "node indices within [0,N)", f"min={mn} max={mx} N={N}")

    # [2][3] Three-way partition
    Va, Vi, Ve = set(g["V_a"]), set(g["V_i"]), set(g["V_e"])
    c.check(len(Va) > 0, "V_a (afferent) non-empty", f"|V_a|={len(Va)}")
    c.check(len(Vi) > 0, "V_i (intrinsic) non-empty", f"|V_i|={len(Vi)}")
    c.check(len(Ve) > 0, "V_e (efferent) non-empty", f"|V_e|={len(Ve)}")
    overlap = (Va & Vi) | (Va & Ve) | (Vi & Ve)
    c.check(len(overlap) == 0, "three classes mutually exclusive (no overlap)", f"{len(overlap)} overlapping")
    union = Va | Vi | Ve
    c.check(len(union) == N, "three classes complete (union=all)", f"|∪|={len(union)} N={N}")

    # [4] Signed weights (baseline graphs are unweighted, skip)
    if expect_baseline:
        c.check(all(w == 1.0 for w in ew) if ew else True,
                "baseline graph is unit weight (unit strength)", "baseline")
    else:
        n_pos = sum(1 for w in ew if w > 0)
        n_neg = sum(1 for w in ew if w < 0)
        c.check(n_pos > 0, "positive edges present (excitatory)", f"+{n_pos}")
        c.check(n_neg > 0, "negative edges present (inhibitory)", f"-{n_neg}")
        # Consistent with the meta record
        if "n_pos" in meta:
            c.check(meta["n_pos"] == n_pos and meta["n_neg"] == n_neg,
                    "meta positive/negative edge counts match actual",
                    f"meta(+{meta.get('n_pos')}/-{meta.get('n_neg')})")

    # [5] Spatial-seed coverage (only for real / cell_type-bearing graphs; baselines skipped)
    cts = g.get("cell_type", [])
    if cts and not expect_baseline:
        n_seed = sum(1 for t in cts if t and is_spatial_seed(t))
        c.check(n_seed > 0, "contains CX/MB spatial-seed neurons", f"{n_seed} found")
        # Spot-check key types
        joined = " ".join(t.upper() for t in cts if t)
        for key in ["EPG", "PFL", "KC", "MBON"]:
            present = key in joined
            c.check(present, f"contains key type {key}", "hit" if present else "missing")

    print(f" subtotal: {c.passed} passed / {c.failed} failed")
    return c.failed == 0


def main():
    args = sys.argv[1:]
    targets = []
    if args:
        targets = args
    else:
        # By default validate all walk_* main artifacts + baselines
        for pat in ["walk_small", "walk_full", "rewired_small", "er_small", "rewired_full", "er_full"]:
            for ext in (".pt", ".json"):
                p = os.path.join(OUT_DIR, pat + ext)
                if os.path.exists(p):
                    targets.append(p)
        if not targets:
            print("No graph artifacts found. Please run build_connectome.py first.", file=sys.stderr)
            sys.exit(1)

    all_ok = True
    for t in targets:
        is_baseline = os.path.basename(t).startswith(("rewired", "er_"))
        ok = validate_graph(t, expect_baseline=is_baseline)
        all_ok = all_ok and ok

    print("\n" + "=" * 50)
    if all_ok:
        print("L1 acceptance passed: all graph artifacts meet the exit criteria")
        sys.exit(0)
    else:
        print("L1 acceptance failed: there are failed validation items (see above)")
        sys.exit(1)


if __name__ == "__main__":
    main()
