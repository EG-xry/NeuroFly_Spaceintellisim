#!/usr/bin/env python3
"""
export_state_modulator.py
=========================
M11 StateModulator -- neuromodulatory state-modulation network.

Biological basis
----------------
Three classes of real neuromodulatory systems apply **global gain modulation** to the entire spatial-cognition circuit:

  APL (All-Neurons-Projection) × 2
    - KC→APL (5177 edges): collective KC activation → APL active
    - APL→KC (5162 edges): APL globally inhibits KC (implements MB sparsification / lateral inhibition)
    - mechanism: keeps KC sparse coding (<5%), prevents MB over-learning

  ExR (Extra Ring neurons) × 26
    - ExR→EPG (433 edges): applies modulatory excitation/inhibition to the EPG ring
    - ExR→PEN (87 edges): applies modulation to PEN path integration
    - mechanism: regulates CX compass bump gain and stability (sleep/wake, locomotor state)

  OA (Octopamine) × 3
    - broadcast-type modulator: OA→MB/DN/PI (arousal/locomotor drive)
    - mechanism: raises global excitability gain (aroused state during locomotion)

Output (consumed by core.js ConnectomeStateModulator)
---------------------------------------------
{
  "meta": {...},
  # APL layer
  "nAPL": 2,
  "apl2kc": [[apl,kc,w],...], # APL→KC inhibitory edges (global sparsification)
  "kc2apl": [[kc,apl,w],...], # KC→APL excitatory edges (feedback activation of APL)
  "nKC": <KC count>,
  # ExR layer
  "nExR": 26,
  "exrPhase": [rad,...], # each ExR's EPG modulation phase
  "exr2epg": [[exr,epg,w],...], # ExR→EPG modulation edges
  "exr2pen": [[exr,pen,w],...], # ExR→PEN modulation edges
  "nEPG": <EPG count in CX>, "nPEN": <PEN count>,
  # OA layer
  "nOA": 3,
  "oaAct": [1.0, 1.0, 1.0], # OA resting baseline activity (rises during reward/locomotion)
}

Usage: .venv/bin/python scripts/export_state_modulator.py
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
OUT_JS = os.path.join("sis-pc", "app", "state_modulator_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "state_modulator.json")
CX_JSON = os.path.join("sis-pc", "app", "cx_dynamics.json")

TAU = math.pi * 2


def up(t: str) -> str:
    return (t or "").upper().replace("-", "").replace("_", "").replace(" ", "")


def main():
    if not HAVE_TORCH:
        sys.exit("torch is required (.venv)")

    g = torch.load(DEFAULT_IN, weights_only=False)
    ct = g["cell_type"]
    N = g["n_neurons"]
    src = g["edge_index"][0].tolist()
    dst = g["edge_index"][1].tolist()
    ew = g["edge_weight"].tolist()

    # ── 1. Classify neurons ────────────────────────────────────────────────────
    apl_idx = [i for i in range(N) if up(ct[i]).startswith("APL")]
    exr_idx = [i for i in range(N) if up(ct[i]).startswith("EXR")]
    oa_idx = [i for i in range(N) if up(ct[i]).startswith("OA") or
               up(ct[i]).startswith("5HT")]
    kc_idx = [i for i in range(N) if up(ct[i]).startswith("KC")]
    epg_idx = [i for i in range(N) if up(ct[i]).startswith("EPG")]
    pen_idx = [i for i in range(N) if up(ct[i]).startswith("PEN")]

    print(f" APL: {len(apl_idx)} | ExR: {len(exr_idx)} | OA/5HT: {len(oa_idx)}")
    print(f" KC: {len(kc_idx)} | EPG: {len(epg_idx)} | PEN: {len(pen_idx)}")

    apl_set = set(apl_idx); exr_set = set(exr_idx); oa_set = set(oa_idx)
    kc_set = set(kc_idx); epg_set = set(epg_idx); pen_set = set(pen_idx)

    apl_old2new = {oi: k for k, oi in enumerate(apl_idx)}
    exr_old2new = {oi: k for k, oi in enumerate(exr_idx)}
    oa_old2new = {oi: k for k, oi in enumerate(oa_idx)}
    kc_old2new = {oi: k for k, oi in enumerate(kc_idx)}

    # CX-local indices for EPG/PEN (corresponding to the EPG/PEN groups in cx_dynamics.json)
    epg_old2new = {oi: k for k, oi in enumerate(epg_idx)}
    pen_old2new = {oi: k for k, oi in enumerate(pen_idx)}

    # ── 2. APL↔KC edges ─────────────────────────────────────────────────────
    apl2kc, kc2apl = [], []
    wmax_a = 1e-6
    for e in range(len(src)):
        a, b = src[e], dst[e]
        w = float(ew[e])
        if a in apl_set and b in kc_set:
            apl2kc.append([apl_old2new[a], kc_old2new[b], round(w, 2)])
            wmax_a = max(wmax_a, abs(w))
        elif a in kc_set and b in apl_set:
            kc2apl.append([kc_old2new[a], apl_old2new[b], round(w, 2)])
            wmax_a = max(wmax_a, abs(w))

    print(f" APL→KC: {len(apl2kc)} edges | KC→APL: {len(kc2apl)} edges (wmax={wmax_a:.1f})")

    # ── 3. ExR→EPG / ExR→PEN edges ─────────────────────────────────────────
    exr2epg, exr2pen = [], []
    wmax_e = 1e-6
    exr_epg_targets: dict[int, list] = {k: [] for k in range(len(exr_idx))}
    for e in range(len(src)):
        a, b = src[e], dst[e]
        w = float(ew[e])
        if a in exr_set:
            if b in epg_set:
                exr2epg.append([exr_old2new[a], epg_old2new[b], round(w, 2)])
                exr_epg_targets[exr_old2new[a]].append(b)
                wmax_e = max(wmax_e, abs(w))
            elif b in pen_set:
                exr2pen.append([exr_old2new[a], pen_old2new[b], round(w, 2)])
                wmax_e = max(wmax_e, abs(w))

    print(f" ExR→EPG: {len(exr2epg)} edges | ExR→PEN: {len(exr2pen)} edges (wmax={wmax_e:.1f})")

    # ── 4. ExR modulation phase (inferred from its EPG target phases) ───────────────────────────
    # Load EPG phases
    epg_phase_map: dict[int, float] = {}
    if os.path.exists(CX_JSON):
        with open(CX_JSON) as f:
            cxd = json.load(f)
        cx_epg_phases = [cxd["phase"][k] for k in (cxd["groups"].get("EPG") or [])]
        for rank, oi in enumerate(epg_idx):
            if rank < len(cx_epg_phases):
                epg_phase_map[oi] = cx_epg_phases[rank]
            else:
                epg_phase_map[oi] = (rank / max(1, len(epg_idx))) * TAU
    else:
        for rank, oi in enumerate(epg_idx):
            epg_phase_map[oi] = (rank / max(1, len(epg_idx))) * TAU

    exr_phase = []
    for k in range(len(exr_idx)):
        tgs = exr_epg_targets[k]
        if tgs:
            x = sum(math.cos(epg_phase_map.get(b, 0)) for b in tgs)
            y = sum(math.sin(epg_phase_map.get(b, 0)) for b in tgs)
            exr_phase.append(round((math.atan2(y, x) + TAU) % TAU, 4))
        else:
            # uniform assignment when there is no EPG target
            exr_phase.append(round((k / max(1, len(exr_idx))) * TAU, 4))

    # ── 5. OA basic information ───────────────────────────────────────────────────
    oa_types = [ct[i] for i in oa_idx]
    oa_out_counts = []
    for i in oa_idx:
        c = sum(1 for e in range(len(src)) if src[e] == i)
        oa_out_counts.append(c)

    print(f" OA/5HT subtypes: {oa_types}, out-edges: {oa_out_counts}")

    # ── 6. Assemble output ──────────────────────────────────────────────────────
    out = {
        "meta": {
            "source": "walk_small.pt",
            "version": "783",
            "note": "M11 StateModulator: APL sparsification + ExR compass modulation + OA arousal modulation (real v783 connectome)",
            "nAPL": len(apl_idx),
            "nExR": len(exr_idx),
            "nOA": len(oa_idx),
            "nKC": len(kc_idx),
            "nEPG": len(epg_idx),
            "nPEN": len(pen_idx),
            "n_apl2kc": len(apl2kc),
            "n_kc2apl": len(kc2apl),
            "n_exr2epg": len(exr2epg),
            "n_exr2pen": len(exr2pen),
            "oa_types": oa_types,
        },
        # APL layer
        "nAPL": len(apl_idx),
        "apl2kc": apl2kc,
        "kc2apl": kc2apl,
        "nKC": len(kc_idx),
        # ExR layer
        "nExR": len(exr_idx),
        "exrPhase": exr_phase,
        "exr2epg": exr2epg,
        "exr2pen": exr2pen,
        "nEPG": len(epg_idx),
        "nPEN": len(pen_idx),
        # OA layer
        "nOA": len(oa_idx),
        "oaTypes": oa_types,
        "oaOutCounts": oa_out_counts,
    }

    os.makedirs(os.path.dirname(OUT_JS) or ".", exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_state_modulator.py - real v783 neuromodulatory state-modulation network\n")
        f.write("// For core.js ConnectomeStateModulator to do APL/ExR/OA global gain modulation. Do not edit by hand.\n")
        f.write("window.STATE_MODULATOR = " + payload + ";\n")

    print(f"\n== Exported M11 state modulator → {OUT_JS} ==")
    print(f" APL {len(apl_idx)} | APL→KC {len(apl2kc)} edges | KC→APL {len(kc2apl)} edges")
    print(f" ExR {len(exr_idx)} | ExR→EPG {len(exr2epg)} edges | ExR→PEN {len(exr2pen)} edges")
    print(f" OA/5HT {len(oa_idx)}: {oa_types}")


if __name__ == "__main__":
    main()
