#!/usr/bin/env python3
"""
export_self_motion.py
=====================
M9 SelfMotion -- PFN population velocity encoding layer.

Biological basis
----------------
PFN (protocerebral bridge fan-shaped body noduli) neurons encode the **self-motion velocity signal**
as a product representation of "current heading x velocity direction", and project to hΔ/FB,
performing genuine path integration:

  optic flow / leg mechanosensation → PFN activity (encodes speed + direction)
  PFN → hΔ (integrated into vector planning)
  EPG → PFN (feeds in current heading, letting PFN encode velocity in the EB reference frame)

Extracted from the connectome:
  PFN neurons (subtypes: PFNa/d/m/p/v) - split by side (left = counterclockwise preference / right = clockwise preference)
  EPG→PFN excitatory edges → recover each PFN's heading-tuning phase
  PFN→hΔ true weights → used jointly by M5/M9

Output (consumed by core.js ConnectomeSelfMotion)
-----------------------------------------
{
  "meta": {...},
  "nPFN": <count>,
  "pfnPhase": [rad, ...], # each PFN's heading-tuning phase (inferred from its upstream EPG phases)
  "pfnSide": [+1/-1,...], # +1 = right (clockwise preference) / -1 = left (counterclockwise preference)
  "pfn2hd": [[pfn,hd,w], ...], # PFN→hΔ true weights (drive hΔ integration in M9)
  "nHD_targets": <hΔ count>,
}

Usage: .venv/bin/python scripts/export_self_motion.py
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
OUT_JS = os.path.join("sis-pc", "app", "self_motion_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "self_motion.json")
RAW_CLASS = os.path.join("data", "connectome", "raw", "classification.csv")

TAU = math.pi * 2


def cell_module(t: str):
    """Classify cell_type into a module label."""
    t2 = (t or "").upper().replace("-", "").replace("_", "").replace(" ", "")
    for seg in t2.split(","):
        if seg.startswith("PFNA") or seg.startswith("PFN_A"):
            return "PFNa"
        if seg.startswith("PFND") or seg.startswith("PFN_D"):
            return "PFNd"
        if seg.startswith("PFNM") or seg.startswith("PFN_M"):
            return "PFNm"
        if seg.startswith("PFNP") or seg.startswith("PFN_P"):
            return "PFNp"
        if seg.startswith("PFNV") or seg.startswith("PFN_V"):
            return "PFNv"
        # generic PFN prefix (excluding other conflicting prefixes like PEN/PEG)
        if seg.startswith("PFN") and not seg.startswith("PFN_") \
                and not any(seg.startswith("PFN"+x) for x in ("E","G","2","3")):
            return "PFN"
        if seg.startswith("EPG"):
            return "EPG"
        if seg.startswith("HDELTA"):
            return "hD"
    return None


def cx_phase_from_epg(src_list, dst_list, ew_list, pfn_idx, epg_phase_map):
    """Infer each PFN's heading-tuning phase from EPG→PFN connections (circular mean of pre-EPG phases)."""
    pfn_set = set(pfn_idx)
    pfn_targets: dict[int, list[tuple[float, float]]] = {k: [] for k in pfn_idx}
    for e in range(len(src_list)):
        a, b = src_list[e], dst_list[e]
        if a in epg_phase_map and b in pfn_set:
            w = abs(float(ew_list[e]))
            pfn_targets[b].append((epg_phase_map[a], w))

    phases = []
    for k in pfn_idx:
        tg = pfn_targets[k]
        if tg:
            x = sum(w * math.cos(p) for p, w in tg)
            y = sum(w * math.sin(p) for p, w in tg)
            phases.append(round((math.atan2(y, x) + TAU) % TAU, 4))
        else:
            phases.append(0.0)
    return phases


def load_connectome(path):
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


def main():
    g = load_connectome(DEFAULT_IN)
    N = g["n_neurons"]
    ct = g["cell_type"]
    ids = g["ids"]
    src = g["edge_index"][0]
    dst = g["edge_index"][1]
    ew = g["edge_weight"]

    # ── 1. Classify all neurons ──────────────────────────────────────────────────
    mod = [cell_module(t) for t in ct]

    pfn_idx = [i for i in range(N) if (mod[i] or "").startswith("PFN")]
    epg_idx = [i for i in range(N) if mod[i] == "EPG"]
    hd_idx = [i for i in range(N) if mod[i] == "hD"]

    print(f" PFN neurons: {len(pfn_idx)}")
    print(f" EPG neurons: {len(epg_idx)}")
    print(f" hΔ neurons: {len(hd_idx)}")

    if not pfn_idx:
        sys.exit("!! No PFN neurons found - please check the cell_type annotations")

    pfn_set = set(pfn_idx)
    epg_set = set(epg_idx)
    hd_set = set(hd_idx)
    pfn_old2new = {oi: k for k, oi in enumerate(pfn_idx)}
    hd_old2new = {oi: k for k, oi in enumerate(hd_idx)}

    # ── 2. Load side information (left/right) ──────────────────────────────────────
    side_map: dict[str, str] = {}
    if os.path.exists(RAW_CLASS):
        for row in csv.DictReader(open(RAW_CLASS)):
            side_map[row["root_id"]] = (row.get("side") or "").strip().lower()

    pfn_side = []
    for i in pfn_idx:
        rid = str(ids[i]) if ids else ""
        s = side_map.get(rid, "")
        # side: right (clockwise preference) = +1, left (counterclockwise preference) = -1, unknown = +1 (default)
        pfn_side.append(-1 if "left" in s else +1)
    n_right = sum(1 for s in pfn_side if s > 0)
    n_left = sum(1 for s in pfn_side if s < 0)
    print(f" PFN side: right={n_right}, left={n_left}")

    # ── 3. Infer each PFN's heading-tuning phase from EPG→PFN ────────────────────────
    # First we need the EPG phases. Here we use the same spectral-embedding method as export_cx_dynamics.py,
    # or simplify: directly read cx_dynamics.json (if already generated), otherwise assign uniformly by order.
    cx_json = os.path.join("sis-pc", "app", "cx_dynamics.json")
    epg_phase_map: dict[int, float] = {}
    if os.path.exists(cx_json):
        with open(cx_json) as f:
            cxd = json.load(f)
        # In cx_dynamics the neuron indices are local CX indices, which must be mapped via the EPG positions in walk_small.pt
        # Simplification: assign the phases of the EPG group in cx_dynamics in EPG order
        cx_epg_phases = [cxd["phase"][k] for k in (cxd["groups"].get("EPG") or [])]
        for rank, oi in enumerate(epg_idx):
            if rank < len(cx_epg_phases):
                epg_phase_map[oi] = cx_epg_phases[rank]
            else:
                epg_phase_map[oi] = (rank / max(1, len(epg_idx))) * TAU
        print(f" EPG phase source: {cx_json} ({len(cx_epg_phases)} EPG)")
    else:
        # fallback: uniform assignment
        for rank, oi in enumerate(epg_idx):
            epg_phase_map[oi] = (rank / max(1, len(epg_idx))) * TAU
        print(" EPG phase source: uniform assignment (cx_dynamics.json not found)")

    pfn_phase = cx_phase_from_epg(src, dst, ew, pfn_idx, epg_phase_map)

    # ── 4. Extract PFN→hΔ true edges ────────────────────────────────────────────
    pfn2hd = []
    wmax_pfn = 1e-6
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in pfn_set and b in hd_set:
            w = float(ew[e])
            pfn2hd.append([pfn_old2new[a], hd_old2new[b], round(w, 2)])
            wmax_pfn = max(wmax_pfn, abs(w))

    print(f" PFN→hΔ true edges: {len(pfn2hd)} (wmax={wmax_pfn:.1f})")

    # ── 5. Extract EPG→PFN true edges (for forward drive, showing heading input to PFN) ──────────
    epg2pfn = []
    for e in range(len(src)):
        a, b = src[e], dst[e]
        if a in epg_set and b in pfn_set:
            w = float(ew[e])
            # EPG local index (ordered by epg_idx)
            epg_local = epg_idx.index(a) if a in epg_set else -1
            if epg_local >= 0:
                epg2pfn.append([epg_local, pfn_old2new[b], round(w, 2)])

    print(f" EPG→PFN true edges: {len(epg2pfn)}")

    # ── 6. Tally the distribution of each PFN subtype ─────────────────────────────────────────
    subtype_counts: dict[str, int] = {}
    for i in pfn_idx:
        t = mod[i] or "PFN"
        subtype_counts[t] = subtype_counts.get(t, 0) + 1

    # ── 7. Assemble output ────────────────────────────────────────────────────────
    out = {
        "meta": {
            "source": "walk_small.pt",
            "version": "783",
            "note": "M9 SelfMotion: PFN self-motion velocity encoding layer (real v783 connectome)",
            "nPFN": len(pfn_idx),
            "nHD": len(hd_idx),
            "n_pfn2hd": len(pfn2hd),
            "n_epg2pfn": len(epg2pfn),
            "pfn_subtypes": subtype_counts,
            "side_right": n_right,
            "side_left": n_left,
        },
        "nPFN": len(pfn_idx),
        "pfnPhase": pfn_phase,
        "pfnSide": pfn_side,
        "pfn2hd": pfn2hd,
        "epg2pfn": epg2pfn,
        "nHD_targets": len(hd_idx),
    }

    os.makedirs(os.path.dirname(OUT_JS) or ".", exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_self_motion.py - real v783 PFN self-motion encoding layer\n")
        f.write("// For core.js ConnectomeSelfMotion to do PFN population velocity encoding. Do not edit by hand.\n")
        f.write("window.SELF_MOTION = " + payload + ";\n")

    print(f"\n== Exported M9 self-motion PFN data → {OUT_JS} ==")
    print(f" PFN {len(pfn_idx)} (subtypes: {subtype_counts})")
    print(f" EPG→PFN: {len(epg2pfn)} | PFN→hΔ: {len(pfn2hd)}")
    print(f" side: right={n_right} / left={n_left}")


if __name__ == "__main__":
    main()
