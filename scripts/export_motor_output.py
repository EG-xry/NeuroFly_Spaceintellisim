#!/usr/bin/env python3
"""
export_motor_output.py
======================
M10 MotorOutput -- DNa02 descending motor output network.

Biological basis
----------------
PFL3→DNa02 turning commands spread through the descending neuron network to premotor/motor neuron groups:

  PFL3 left/right groups → DNa02 (left/right, 2 of them)
                      ↓ DNa02→DN* true synapses (30 edges)
  DNa06/DNg04/DNge026/DNge033/DNa16/DNb02/... (premotor DN network)
                      ↓ (further spread to motor neurons)
  MOT (motor execution)

This script extracts:
  - DNa02, 1 node each on left and right (side: left/right)
  - DNa02→DN_downstream, 30 true weighted edges
  - downstream DN subclasses (16 kinds such as DNa06/DNg04/DNge026/DNge033/DNa16/DNb02)

Output (consumed by core.js ConnectomeMotorOutput)
------------------------------------------
{
  "meta": {...},
  "nDNA": 2,
  "dnaPhase": [+1.0, -1.0], # +1 = right (strong during counterclockwise net turn) / -1 = left
  "dnaSide": [+1, -1], # +1 right / -1 left
  "dna2dn": [[dnaLocal, dnLocal, w], ...], # DNa02→downstream DN true edges
  "nDN": <downstream DN count>,
  "dnTypes": ["DNa06","DNg04",...], # cell_type of each downstream DN
}

Usage: .venv/bin/python scripts/export_motor_output.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import csv

try:
    import torch
    HAVE_TORCH = True
except Exception: # noqa: BLE001
    HAVE_TORCH = False

DEFAULT_IN = os.path.join("data", "connectome", "walk_small.pt")
OUT_JS = os.path.join("sis-pc", "app", "motor_output_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "motor_output.json")
RAW_CLASS = os.path.join("data", "connectome", "raw", "classification.csv")


def up(t: str) -> str:
    return (t or "").upper().replace("-", "").replace("_", "").replace(" ", "")


def main():
    if not HAVE_TORCH:
        sys.exit("torch is required (.venv)")

    g = torch.load(DEFAULT_IN, weights_only=False)
    ct = g["cell_type"]
    ids = g["ids"]
    N = g["n_neurons"]
    src = g["edge_index"][0].tolist()
    dst = g["edge_index"][1].tolist()
    ew = g["edge_weight"].tolist()

    # ── 1. Side information ───────────────────────────────────────────────────────
    side_map: dict[str, str] = {}
    if os.path.exists(RAW_CLASS):
        for row in csv.DictReader(open(RAW_CLASS)):
            side_map[row["root_id"]] = (row.get("side") or "").strip().lower()

    # ── 2. Find DNa02 neurons ───────────────────────────────────────────────
    dna_idx = [i for i in range(N) if up(ct[i]).startswith("DNA02")]
    if not dna_idx:
        sys.exit("!! No DNa02 neurons found")

    dna_old2new = {oi: k for k, oi in enumerate(dna_idx)}
    dna_set = set(dna_idx)

    dna_side = []
    for i in dna_idx:
        rid = str(ids[i])
        s = side_map.get(rid, "")
        dna_side.append(-1 if "left" in s else +1)
    print(f" DNa02: {len(dna_idx)} (right={sum(1 for s in dna_side if s>0)}, left={sum(1 for s in dna_side if s<0)})")

    # ── 3. Find DNa02's direct downstream DN neurons ─────────────────────────────────
    # Downstream condition: src ∈ dna_set, dst is a DN* class neuron (descending neuron; excluding DNa02 itself)
    downstream_set: set[int] = set()
    for e in range(len(src)):
        if src[e] in dna_set and dst[e] not in dna_set:
            t = up(ct[dst[e]])
            if t.startswith("DN") or t.startswith("CB"): # CB = coordination hub
                downstream_set.add(dst[e])

    dn_list = sorted(downstream_set)
    dn_old2new = {oi: k for k, oi in enumerate(dn_list)}
    dn_types = [ct[i] for i in dn_list]
    print(f" Downstream DN neurons: {len(dn_list)}, types: {sorted(set(ct[i] for i in dn_list))}")

    # ── 4. Extract DNa02→downstream-DN true edges ───────────────────────────────────────
    dna2dn = []
    wmax = 1e-6
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in dna_set and b in downstream_set:
            w = float(ew[e])
            dna2dn.append([dna_old2new[a], dn_old2new[b], round(w, 2)])
            wmax = max(wmax, abs(w))

    print(f" DNa02→downstream-DN edges: {len(dna2dn)} (wmax={wmax:.1f})")

    # ── 5. Downstream DN one layer further (optional, shows motor-spread depth) ────────────────────
    dn_set = set(dn_list)
    dn2mot_count = 0
    for e in range(len(src)):
        if src[e] in dn_set:
            dn2mot_count += 1
    print(f" Total downstream-DN out-edges (→motor layer): {dn2mot_count}")

    # ── 6. Assemble output ───────────────────────────────────────────────────────
    # DNa02 "phase": right = +π/4 (clockwise command), left = -π/4 (counterclockwise command)
    dna_phase = [math.pi/4 if s > 0 else -math.pi/4 for s in dna_side]

    out = {
        "meta": {
            "source": "walk_small.pt",
            "version": "783",
            "note": "M10 MotorOutput: PFL3→DNa02→DN downstream motor output network (real v783 connectome)",
            "nDNA": len(dna_idx),
            "nDN": len(dn_list),
            "n_dna2dn": len(dna2dn),
            "dn_types": sorted(set(ct[i] for i in dn_list)),
        },
        "nDNA": len(dna_idx),
        "dnaPhase": [round(p, 4) for p in dna_phase],
        "dnaSide": dna_side,
        "dna2dn": dna2dn,
        "nDN": len(dn_list),
        "dnTypes": dn_types,
    }

    os.makedirs(os.path.dirname(OUT_JS) or ".", exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_motor_output.py - real v783 DNa02 motor output network\n")
        f.write("// For core.js ConnectomeMotorOutput to do PFL3→DNa02→DN downstream spread. Do not edit by hand.\n")
        f.write("window.MOTOR_OUTPUT = " + payload + ";\n")

    print(f"\n== Exported M10 motor output → {OUT_JS} ==")
    print(f" DNa02: {len(dna_idx)} (right={sum(1 for s in dna_side if s>0)}/left={sum(1 for s in dna_side if s<0)})")
    print(f" Downstream DN: {len(dn_list)} | DNa02→DN edges: {len(dna2dn)}")
    print(f" DN types: {sorted(set(ct[i] for i in dn_list))}")


if __name__ == "__main__":
    main()
