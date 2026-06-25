#!/usr/bin/env python3
"""
export_mb_dynamics.py
=====================
Following P1 (CX) - make the **mushroom-body (MB) spatial memory** also driven by the
real v783 connectome.

Extract the MB memory circuit (KC / MBON / DAN / APL) from
`data/connectome/walk_small.pt`, and export the real **KC→MBON weight matrix** and
polarity groupings to `sis-pc/app/mb_dynamics_data.js`, so the browser can perform a real
"sparse memory readout + dopamine-modulated plasticity".

Real connectivity (measured on walk_small):
  KC→MBON 21438 (main sparse memory-readout pathway) KC↔APL 5177/5162 (APL GABA global inhibition → sparsification)
  KC→DAN 2053, MBON→DAN 356 (reward/punishment signals) MBON transmitters: ACH51 (excitatory) / GABA17+GLUT23 (inhibitory)

Design
------
* 5177 KC is too many → stratified **downsampling** by subtype to ~per_kc representatives, keeping their real KC→MBON edges.
* MBON polarity split by transmitter:
    - **approach channel**: inhibitory MBON (GABA/GLUT) - biologically tend to drive approach
    - **avoid channel**: excitatory MBON (ACH)
  (This is a common approximation; the real behavioral polarity varies by compartment, so here we use transmitter as a first-order mapping and annotate it.)
* Export the KC→MBON adjacency (sampled KC index → MBON index, real synaptic weights) + the polarity channel of each MBON.

Output JSON (consumed by ConnectomeMemory in core.js)
-----------------------------------------------------
{
  "meta": {...},
  "nKC": <number of sampled KC>, "nMBON": <number of MBON>,
  "mbonChannel": [+1/-1,...], # each MBON: +1 approach / -1 avoid
  "kc2mbon": [[kcIdx, mbonIdx, w], ...], # real KC→MBON synaptic weights
}

Usage: .venv/bin/python scripts/export_mb_dynamics.py
"""
from __future__ import annotations

import json
import os
import random
import sys

try:
    import torch
    HAVE_TORCH = True
except Exception: # noqa: BLE001
    HAVE_TORCH = False

DEFAULT_IN = os.path.join("data", "connectome", "walk_small.pt")
OUT_JS = os.path.join("sis-pc", "app", "mb_dynamics_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "mb_dynamics.json")

RAW_NEURONS = os.path.join("data", "connectome", "raw", "neurons.csv")


def mb_module(t):
    t = (t or "").upper().replace("-", "").replace("_", "").replace(" ", "")
    for s in t.split(","):
        if s.startswith("KC"):
            return "KC"
        if s.startswith("MBON"):
            return "MBON"
        if s.startswith(("DAN", "PAM", "PPL1")):
            return "DAN"
        if s.startswith("APL"):
            return "APL"
    return None


def main(per_kc=120, seed=0):
    if not HAVE_TORCH:
        sys.exit("torch is required (run inside .venv)")
    g = torch.load(DEFAULT_IN, weights_only=False)
    ct = g["cell_type"]; ids = g["ids"]; N = g["n_neurons"]
    src = g["edge_index"][0].tolist(); dst = g["edge_index"][1].tolist()
    ew = g["edge_weight"].tolist()

    # neuron-level transmitter (to determine MBON polarity)
    import csv
    nt = {}
    if os.path.exists(RAW_NEURONS):
        for r in csv.DictReader(open(RAW_NEURONS)):
            nt[r["root_id"]] = (r.get("nt_type") or "").strip().upper()

    mod = [mb_module(t) for t in ct]
    kc_all = [i for i in range(N) if mod[i] == "KC"]
    mbon = [i for i in range(N) if mod[i] == "MBON"]

    # stratified downsampling of KC (sampled uniformly by subtype prefix)
    rng = random.Random(seed)
    by_sub = {}
    for i in kc_all:
        sub = (ct[i] or "KC").split(",")[0]
        by_sub.setdefault(sub, []).append(i)
    kc_keep = []
    subs = list(by_sub)
    # per-subtype quota ∝ its proportion, totaling ~per_kc
    for sub, members in by_sub.items():
        q = max(1, round(per_kc * len(members) / len(kc_all)))
        rng.shuffle(members)
        kc_keep += members[:q]
    kc_keep = kc_keep[:per_kc] if len(kc_keep) > per_kc else kc_keep

    kc2new = {oi: k for k, oi in enumerate(kc_keep)}
    mbon2new = {oi: k for k, oi in enumerate(mbon)}

    # MBON polarity: inhibitory (GABA/GLUT)=+1 approach; excitatory (ACH)=-1 avoid
    def channel(oi):
        n = nt.get(str(ids[oi]), "")
        if n in ("GABA", "GLUT", "GLU"):
            return 1 # approach
        return -1 # avoid (ACH or unknown)
    mbonChannel = [channel(oi) for oi in mbon]

    # real KC→MBON edges (both endpoints in the sampled set)
    kcset = set(kc_keep); mbset = set(mbon)
    kc2mbon = []
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in kcset and b in mbset:
            kc2mbon.append([kc2new[a], mbon2new[b], round(float(ew[e]), 2)])

    n_app = sum(1 for c in mbonChannel if c > 0)
    n_avo = sum(1 for c in mbonChannel if c < 0)
    out = {
        "meta": {
            "source": "walk_small.pt", "version": "783",
            "note": "Real v783 MB memory circuit: KC→MBON weights + MBON polarity (transmitter split). "
                    "approach=inhibitory MBON (GABA/GLUT), avoid=excitatory MBON (ACH).",
            "nKC_total": len(kc_all), "nKC_sampled": len(kc_keep),
            "nMBON": len(mbon), "n_kc2mbon": len(kc2mbon),
            "mbon_approach": n_app, "mbon_avoid": n_avo,
        },
        "nKC": len(kc_keep), "nMBON": len(mbon),
        "mbonChannel": mbonChannel,
        "kc2mbon": kc2mbon,
    }

    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_mb_dynamics.py - real v783 MB memory circuit\n")
        f.write("// For ConnectomeMemory in core.js to perform real KC→MBON readout. Do not edit by hand.\n")
        f.write("window.MB_DYNAMICS = " + payload + ";\n")

    print(f"== Export real MB memory circuit → {OUT_JS} ==")
    print(f" KC sampled {len(kc_keep)}/{len(kc_all)}, MBON {len(mbon)} (approach {n_app}/avoid {n_avo})")
    print(f" {len(kc2mbon)} real KC→MBON edges")


if __name__ == "__main__":
    main()
