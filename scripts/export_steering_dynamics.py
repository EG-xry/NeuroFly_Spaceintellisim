#!/usr/bin/env python3
"""
export_steering_dynamics.py
===========================
Following CX (compass) + MB (memory) - make the **steering output circuit** also driven
by the real v783 connectome.

Real connectivity (measured on walk_small):
  hΔ→PFL3 251, hΔ→PFL2 126, PFL3→DNa02 24 (steering descending)
  PFL3 left/right groups: side right 12 / left 12 (basis of the left/right groups for PFL3 sin(Δθ) steering)

Mechanism (PFL3 steering):
  The E-PG heading signal projects through the PB to the PFL3 left/right groups, with the
  two groups phase-shifted by ±δ; the FB (hΔ) carries the goal vector; PFL3 compares
  heading against goal → left/right group activity difference → DNa02 net turn ∝ sin(Δθ).

This script exports:
  - PFL3 left/right group indices + each PFL3's preferred-heading phase (via spectral embedding or side+ordinal)
  - real hΔ→PFL3 weights (goal-vector input)
  - real PFL3→DNa02 weights (steering output)

Output (consumed by ConnectomeSteering in core.js)
--------------------------------------------------
{
  "meta": {...},
  "nPFL3": <count>, "phase": [...], "side": [+1/-1,...], # +1 right group, -1 left group
  "dna02": [idx...], # DNa02 neurons (steering executors)
  "pfl3_to_dna": [[pfl3,dnaLocal,w],...], # real PFL3→DNa02 edges
}

Usage: .venv/bin/python scripts/export_steering_dynamics.py
"""
from __future__ import annotations

import json
import math
import os
import sys

try:
    import torch
    HAVE_TORCH = True
except Exception: # noqa: BLE001
    HAVE_TORCH = False

DEFAULT_IN = os.path.join("data", "connectome", "walk_small.pt")
OUT_JS = os.path.join("sis-pc", "app", "steering_dynamics_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "steering_dynamics.json")
RAW_CLASS = os.path.join("data", "connectome", "raw", "classification.csv")


def steer_module(t):
    t = (t or "").upper().replace("-", "").replace("_", "").replace(" ", "")
    for s in t.split(","):
        if s.startswith("PFL3"):
            return "PFL3"
        if s.startswith("DNA02"):
            return "DNa02"
        if s.startswith("HDELTA"):
            return "hD"
    return None


def main():
    if not HAVE_TORCH:
        sys.exit("torch is required (.venv)")
    g = torch.load(DEFAULT_IN, weights_only=False)
    ct = g["cell_type"]; ids = g["ids"]; N = g["n_neurons"]
    src = g["edge_index"][0].tolist(); dst = g["edge_index"][1].tolist()
    ew = g["edge_weight"].tolist()

    # side information (left/right groups)
    import csv
    side_map = {}
    if os.path.exists(RAW_CLASS):
        for r in csv.DictReader(open(RAW_CLASS)):
            side_map[r["root_id"]] = (r.get("side") or "").strip().lower()

    mod = [steer_module(t) for t in ct]
    pfl3 = [i for i in range(N) if mod[i] == "PFL3"]
    dna02 = [i for i in range(N) if mod[i] == "DNa02"]

    pfl3_new = {oi: k for k, oi in enumerate(pfl3)}
    dna_new = {oi: k for k, oi in enumerate(dna02)}

    # side: right=+1, left=-1 (left/right groups)
    side = []
    for oi in pfl3:
        s = side_map.get(str(ids[oi]), "")
        side.append(1 if s == "right" else -1)

    # preferred-heading phase: each of the left/right groups is distributed uniformly over
    # [0,2π) by ordinal, with the two groups phase-shifted by ±δ
    # (the real PFL3 PB glomerulus position encodes heading; here approximated by side
    # grouping + within-group ordinal)
    delta = 0.4 # left/right group phase offset (rad), aligned with the δ of the hand-written steer
    phase = []
    rcount = {1: 0, -1: 0}
    rtot = {1: sum(1 for s in side if s > 0), -1: sum(1 for s in side if s < 0)}
    for s in side:
        L = max(1, rtot[s])
        base = (rcount[s] / L) * 2 * math.pi
        phase.append((base + (delta if s > 0 else -delta)) % (2 * math.pi))
        rcount[s] += 1

    # real PFL3→DNa02 edges
    p3set = set(pfl3); dnset = set(dna02)
    pfl3_to_dna = []
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in p3set and b in dnset:
            pfl3_to_dna.append([pfl3_new[a], dna_new[b], round(float(ew[e]), 2)])

    # M5 FB/hΔ vector-planning layer: hΔ carries the goal vector → real hΔ→PFL3
    # each hΔ's preferred-direction phase = circular mean of the phases of the PFL3 it
    # projects to (with the side offset removed).
    # A goal vector in direction φ → activates the hΔ with phase ≈φ → drives PFL3 via the
    # real hΔ→PFL3 weights.
    hd = [i for i in range(N) if mod[i] == "hD"]
    hd_new = {oi: k for k, oi in enumerate(hd)}
    hdset = set(hd)
    # PFL3 base phase (with the ±δ side offset removed, restoring the heading)
    pfl3_base = {}
    for k, oi in enumerate(pfl3):
        pfl3_base[oi] = (phase[k] - (delta if side[k] > 0 else -delta)) % (2 * math.pi)
    # real hΔ→PFL3 edges + back out the hΔ phase
    hd_to_pfl3 = []
    hd_targets = {k: [] for k in range(len(hd))}
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in hdset and b in p3set:
            w = float(ew[e])
            hd_to_pfl3.append([hd_new[a], pfl3_new[b], round(w, 2)])
            hd_targets[hd_new[a]].append((pfl3_base[b], abs(w)))
    hd_phase = []
    for k in range(len(hd)):
        tg = hd_targets[k]
        if tg:
            x = sum(w * math.cos(p) for p, w in tg)
            y = sum(w * math.sin(p) for p, w in tg)
            hd_phase.append(round((math.atan2(y, x) + 2 * math.pi) % (2 * math.pi), 4))
        else:
            hd_phase.append(0.0)

    out = {
        "meta": {
            "source": "walk_small.pt", "version": "783",
            "note": "Real v783 steering circuit: PFL3 left/right groups + PFL3→DNa02. "
                    "net turn ∝ left/right group activity difference ∝ sin(Δθ) (E-PG heading vs FB goal vector).",
            "nPFL3": len(pfl3), "nDNa02": len(dna02),
            "n_pfl3_to_dna": len(pfl3_to_dna),
            "side_right": sum(1 for s in side if s > 0),
            "side_left": sum(1 for s in side if s < 0),
            "delta": delta,
            "n_hD": len(hd), "n_hd_to_pfl3": len(hd_to_pfl3),
        },
        "nPFL3": len(pfl3),
        "phase": [round(p, 4) for p in phase],
        "side": side,
        "dna02": list(range(len(dna02))),
        "pfl3_to_dna": pfl3_to_dna,
        # M5 FB/hΔ vector-planning layer
        "nHD": len(hd),
        "hdPhase": hd_phase,
        "hd_to_pfl3": hd_to_pfl3,
    }

    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_steering_dynamics.py - real v783 steering circuit\n")
        f.write("// For ConnectomeSteering in core.js to perform real PFL3 sin(Δθ) steering. Do not edit by hand.\n")
        f.write("window.STEERING_DYNAMICS = " + payload + ";\n")

    print(f"== Export steering circuit → {OUT_JS} ==")
    print(f" PFL3 {len(pfl3)} (right group {out['meta']['side_right']}/left group {out['meta']['side_left']}), "
          f"DNa02 {len(dna02)}")
    print(f" {len(pfl3_to_dna)} real PFL3→DNa02 edges")
    print(f" M5 FB/hΔ vector layer: {len(hd)} hΔ, {len(hd_to_pfl3)} real hΔ→PFL3 edges")


if __name__ == "__main__":
    main()
