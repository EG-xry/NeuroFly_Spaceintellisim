#!/usr/bin/env python3
"""
export_cx_dynamics.py
=====================
P1 - make the real connectome "run".

Extract the **real signed-weight connectivity matrix W** of the **central complex (CX)
compass / path-integration core circuit** (EPG / PEN / PEG / Δ7) from
`data/connectome/walk_small.pt`, and export it as a compact JSON
(`sis-pc/app/cx_dynamics_data.js`) that lets the browser directly perform real message
passing `M = W·H`.

This upgrades the demo from "real topology + hand-written dynamics" to
"real topology + real connectivity-driven dynamics".

Key biological correction
--------------------------
The Δ7 (Delta7 / PB18-glomerulus) neuron is annotated in FlyWire with the
transmitter **GLUT (glutamate)**, but in the Drosophila central complex glutamate acts
through the **GluClα chloride channel** to **inhibit** EPG/PEN
(Δ7 provides the global inhibition needed for the ring attractor, maintaining a single
bump). The generic build_connectome records GLUT as excitatory (+); for the CX circuit
this script **forces the Δ7 output to inhibitory (−)**, so the exported W can genuinely
support ring-attractor dynamics.

References: Turner-Evans et al. 2020; Pisokas et al. 2020 (CX ring attractor);
      ../FAFB783/spatial-neurons-and-mechanisms.md

Output JSON structure (consumed by ConnectomeDynamics in core.js)
-----------------------------------------------------------------
{
  "meta": {...},
  "n": <number of CX neurons>,
  "types": ["EPG","EPG",...,"PEN",...], # the module of each neuron
  "phase": [0.0, 0.39, ...], # the PB/EB angular phase of each neuron [0,2π)
  "edges": [[src, dst, w], ...], # real signed weights (Δ7 already corrected to inhibitory)
  "groups": { "EPG":[idx...], "PEN":[idx...], ... }
}

Usage
-----
    .venv/bin/python scripts/export_cx_dynamics.py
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
DEFAULT_OUT = os.path.join("sis-pc", "app", "cx_dynamics_data.js")
DEFAULT_OUT_JSON = os.path.join("sis-pc", "app", "cx_dynamics.json")

# CX core module prefixes
def cx_module(cell_type: str):
    t = (cell_type or "").upper().replace("-", "").replace("_", "").replace(" ", "")
    for seg in t.split(","):
        if seg.startswith("EPG"):
            return "EPG"
        if seg.startswith("PEN"):
            return "PEN"
        if seg.startswith("PEG"):
            return "PEG"
        if seg.startswith("DELTA"): # Delta7
            return "D7"
    return None


def load(path):
    if not path.endswith(".pt") or not HAVE_TORCH:
        sys.exit("torch is required to read walk_small.pt (run inside .venv)")
    g = torch.load(path, weights_only=False)
    return {
        "edge_index": [g["edge_index"][0].tolist(), g["edge_index"][1].tolist()],
        "edge_weight": g["edge_weight"].tolist(),
        "cell_type": list(g.get("cell_type", [])),
        "ids": list(g.get("ids", [])),
        "n_neurons": int(g["n_neurons"]),
    }


def edges_for_phase(src, dst, ew, cxset, old2new, mod):
    """Collect the **excitatory** connections within the CX (used for phase embedding;
    inhibitory / Δ7 connections do not participate in the ring structure).
    Returns the symmetrized adjacency under the new indexing (list of (i,j,|w|))."""
    out = []
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in cxset and b in cxset and a != b and mod[a] != "D7":
            w = ew[e]
            if w > 0:
                out.append((old2new[a], old2new[b], float(w)))
    return out


def _spectral_ring_phase(n, exc_edges):
    """Perform a spectral embedding on the symmetrized adjacency of the excitatory
    connections, recovering the ring phase via the Fiedler pair.

    Requires numpy/scipy; falls back to sequential uniform phases when unavailable.
    """
    try:
        import numpy as np
        from scipy.sparse import csr_matrix
        from scipy.sparse.linalg import eigsh
    except Exception: # noqa: BLE001
        return [(i / max(1, n)) * 2 * math.pi for i in range(n)]

    # symmetrized adjacency A
    A = np.zeros((n, n), dtype=np.float64)
    for i, j, w in exc_edges:
        A[i, j] += w
        A[j, i] += w
    deg = A.sum(axis=1)
    deg[deg == 0] = 1e-9
    # normalized Laplacian L = I - D^{-1/2} A D^{-1/2}
    dinv = 1.0 / np.sqrt(deg)
    L = np.eye(n) - (A * dinv[:, None]) * dinv[None, :]
    try:
        # deterministic: fix the ARPACK initial vector v0 (otherwise the Fiedler
        # vector's sign/rotation is random and not reproducible)
        v0 = np.ones(n) / np.sqrt(n)
        vals, vecs = eigsh(csr_matrix(L), k=min(3, n - 1), which="SM",
                           v0=v0, maxiter=5000, tol=0)
        order = np.argsort(vals)
        v1 = vecs[:, order[1]].copy()
        v2 = vecs[:, order[2]].copy()
        # sign normalization: make the component with the largest absolute value
        # positive in each eigenvector (resolving the ±v ambiguity)
        for v in (v1, v2):
            j = int(np.argmax(np.abs(v)))
            if v[j] < 0:
                v *= -1
        ph = np.arctan2(v2, v1) # ring angle
        return [float((p + 2 * math.pi) % (2 * math.pi)) for p in ph]
    except Exception: # noqa: BLE001
        return [(i / max(1, n)) * 2 * math.pi for i in range(n)]


def main():
    g = load(DEFAULT_IN)
    N = g["n_neurons"]
    ct = g["cell_type"]
    src, dst = g["edge_index"]
    ew = g["edge_weight"]

    # 1) select the CX core neurons
    mod = [cx_module(t) for t in ct]
    cx_idx = [i for i in range(N) if mod[i]]
    old2new = {oi: k for k, oi in enumerate(cx_idx)}
    cxset = set(cx_idx)
    n = len(cx_idx)
    types = [mod[i] for i in cx_idx]

    groups = {}
    for k, oi in enumerate(cx_idx):
        groups.setdefault(mod[oi], []).append(k)

    # 2) recover each neuron's EB ring phase by **spectral embedding** of the real
    # connectivity matrix. For a ring-attractor connectivity graph, the two
    # subdominant eigenvectors of the symmetrized adjacency (the Fiedler pair) lay
    # the neurons out as a **ring** in the 2D plane, and atan2 gives the real angular phase.
    # This is more self-consistent than "distributing uniformly by order of appearance":
    # the phase is determined by the topology of W itself.
    phase = _spectral_ring_phase(n, edges_for_phase(src, dst, ew, cxset, old2new, mod))

    # 3) extract the real intra-CX edges and correct the Δ7 output to inhibitory
    cxset = set(cx_idx)
    edges = []
    n_d7_flip = 0
    n_pos = n_neg = 0
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in cxset and b in cxset and a != b:
            w = ew[e]
            # Δ7 output → force inhibitory (glutamate GluClα inhibition)
            if mod[a] == "D7":
                w = -abs(w)
                if ew[e] > 0:
                    n_d7_flip += 1
            edges.append([old2new[a], old2new[b], round(float(w), 2)])
            if w > 0:
                n_pos += 1
            elif w < 0:
                n_neg += 1

    # 4) ER visual-anchoring layer (auxiliary, not part of the main intra-CX W·H dynamics)
    # ER (ring neurons, 270 GABA) apply vision-dependent **inhibition** to EPG →
    # anchoring the bump to the landmark azimuth.
    # 99% of ER→EPG edges are inhibitory (measured -3111/+29).
    # Each ER is assigned a "visual receptive-field phase" = the circular mean of the
    # ring phases of the EPG it inhibits. When a visual landmark is at azimuth θ, it
    # activates the ER with receptive field ≈θ; these ER genuinely inhibit EPG → bump anchoring.
    import math as _m
    epg_phase = {} # old_idx -> phase (EPG only)
    for k, oi in enumerate(cx_idx):
        if mod[oi] == "EPG":
            epg_phase[oi] = phase[k]
    epg_new = {oi: old2new[oi] for oi in cx_idx if mod[oi] == "EPG"} # old->cx local idx

    er_idx = [i for i in range(N) if (ct[i] or "").upper().replace("-", "").replace("_", "").startswith("ER")
              and not (ct[i] or "").upper().startswith("EPG")]
    er_old2new = {oi: k for k, oi in enumerate(er_idx)}
    er_set = set(er_idx)
    # ER→EPG inhibitory edges (forced negative: ER is GABA)
    er2epg = []
    er_targets = {k: [] for k in range(len(er_idx))} # er local idx -> [(epg phase, |w|)]
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in er_set and b in epg_new:
            w = -abs(float(ew[e])) # ER GABA inhibition
            er2epg.append([er_old2new[a], epg_new[b], round(w, 2)])
            er_targets[er_old2new[a]].append((epg_phase[b], abs(float(ew[e]))))
    # each ER's visual receptive-field phase = weighted circular mean of the phases of the EPG it inhibits
    er_phase = []
    for k in range(len(er_idx)):
        tg = er_targets[k]
        if tg:
            x = sum(w * _m.cos(p) for p, w in tg)
            y = sum(w * _m.sin(p) for p, w in tg)
            er_phase.append(round((_m.atan2(y, x) + 2 * _m.pi) % (2 * _m.pi), 4))
        else:
            er_phase.append(0.0)

    # 5) M4 SkyCompass sky-compass layer: TuBu polarized light → ER (auxiliary, excitatory)
    # TuBu (150, 145 ACH excitatory) feed sky polarized-light / azimuth cues
    # **excitatorily** into ER (TuBu→ER 99% excitatory, measured +329/-4). Polarized-light
    # azimuth ψ → activates the TuBu with receptive field ≈ψ → genuinely excites ER → ER
    # inhibits EPG → bump anchored to the sky-cue azimuth (a global heading reference,
    # independent of local landmarks).
    tubu_idx = [i for i in range(N)
                if (ct[i] or "").upper().replace("-", "").replace("_", "").startswith("TUBU")]
    tubu_old2new = {oi: k for k, oi in enumerate(tubu_idx)}
    tubu_set = set(tubu_idx)
    tubu2er = []
    tubu_targets = {k: [] for k in range(len(tubu_idx))}
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in tubu_set and b in er_set:
            w = abs(float(ew[e])) # TuBu ACH excitation
            tubu2er.append([tubu_old2new[a], er_old2new[b], round(w, 2)])
            tubu_targets[tubu_old2new[a]].append((er_phase[er_old2new[b]], w))
    # each TuBu's polarized-light receptive-field phase = weighted circular mean of the phases of the ER it excites
    tubu_phase = []
    for k in range(len(tubu_idx)):
        tg = tubu_targets[k]
        if tg:
            x = sum(w * _m.cos(p) for p, w in tg)
            y = sum(w * _m.sin(p) for p, w in tg)
            tubu_phase.append(round((_m.atan2(y, x) + 2 * _m.pi) % (2 * _m.pi), 4))
        else:
            tubu_phase.append(0.0)

    out = {
        "meta": {
            "source": "walk_small.pt", "version": "783",
            "note": "Real v783 CX compass / path-integration circuit (Δ7 GluClα inhibition) + ER visual-anchoring layer (auxiliary, inhibitory)",
            "n_neurons": n, "n_edges": len(edges),
            "n_pos": n_pos, "n_neg": n_neg, "n_d7_inhibitory_fix": n_d7_flip,
            "groups": {m: len(v) for m, v in groups.items()},
            "n_ER": len(er_idx), "n_er2epg": len(er2epg),
            "n_TuBu": len(tubu_idx), "n_tubu2er": len(tubu2er),
        },
        "n": n,
        "types": types,
        "phase": [round(p, 4) for p in phase],
        "edges": edges,
        "groups": groups,
        # ER visual-anchoring auxiliary layer (used by core.js anchor)
        "nER": len(er_idx),
        "erPhase": er_phase,
        "er2epg": er2epg,
        # M4 SkyCompass sky-compass auxiliary layer (TuBu polarized light→ER)
        "nTuBu": len(tubu_idx),
        "tubuPhase": tubu_phase,
        "tubu2er": tubu2er,
    }

    os.makedirs(os.path.dirname(DEFAULT_OUT) or ".", exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(DEFAULT_OUT_JSON, "w") as f:
        f.write(payload)
    with open(DEFAULT_OUT, "w") as f:
        f.write("// Auto-generated by scripts/export_cx_dynamics.py - real v783 CX circuit weight matrix\n")
        f.write("// For ConnectomeDynamics in core.js to perform real M=W·H message passing. Do not edit by hand.\n")
        f.write("window.CX_DYNAMICS = " + payload + ";\n")

    print(f"== Export real CX dynamics weights → {DEFAULT_OUT} ==")
    print(f" {n} CX neurons: {out['meta']['groups']}")
    print(f" {len(edges)} internal edges (+{n_pos} / -{n_neg}); Δ7 excitatory→inhibitory corrections {n_d7_flip}")
    print(f" ER visual-anchoring layer: {len(er_idx)} ER neurons, {len(er2epg)} ER→EPG inhibitory edges")
    print(f" M4 sky-compass layer: {len(tubu_idx)} TuBu neurons, {len(tubu2er)} TuBu→ER excitatory edges")


if __name__ == "__main__":
    main()
