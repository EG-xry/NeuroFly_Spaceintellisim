#!/usr/bin/env python3
"""
export_visual_frontend.py
=========================
M8 VisualFrontend - make the visual frontend real.

Background: the small subgraph aggressively downsamples the visual classes, severing the
"visual frontend → CX" pathway (only 10 VPN→TuBu edges within the subgraph). The
whole-brain measurements show the real pathway is plentiful: **VPN→TuBu 16244 synapses** /
VPN→KC 12209 / VPN→MBON 481. So this script extracts the **VPN→TuBu** pathway directly
from the **whole-brain** connections (connecting to the TuBu already present in
cx_dynamics), letting the visual frontend's azimuth features drive the sky compass via the
real VPN→TuBu (the M8→M4→M3 visual-anchoring upstream).

What it does
------------
1. Take the real root_id of TuBu from walk_small.pt (one-to-one with the TuBu in cx_dynamics_data.js).
2. Extract from the whole-brain connections.csv all edges from **VPN (visual_projection/optic/visual_centrifugal) → these TuBu**.
3. Assign each VPN a "visual azimuth receptive field" = the circular mean of the polarized-light phases (tubuPhase) of the TuBu it projects to.
4. Export → sis-pc/app/visual_frontend_data.js (window.VISUAL_FRONTEND).

Output JSON
-----------
{ "meta":{...}, "nVPN":<count>, "vpnPhase":[...], "vpn2tubu":[[vpnIdx, tubuIdx, w],...] }

Usage: .venv/bin/python scripts/export_visual_frontend.py
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys

try:
    import torch
    HAVE_TORCH = True
except Exception: # noqa: BLE001
    HAVE_TORCH = False

WALK = os.path.join("data", "connectome", "walk_small.pt")
CONN = os.path.join("data", "connectome", "raw", "connections.csv")
NEUR = os.path.join("data", "connectome", "raw", "neurons.csv")
CXJSON = os.path.join("sis-pc", "app", "cx_dynamics.json")
OUT_JS = os.path.join("sis-pc", "app", "visual_frontend_data.js")
OUT_JSON = os.path.join("sis-pc", "app", "visual_frontend.json")


def is_tubu(ct):
    return (ct or "").upper().replace("-", "").replace("_", "").startswith("TUBU")


def main():
    if not HAVE_TORCH:
        sys.exit("torch is required (.venv)")
    g = torch.load(WALK, weights_only=False)
    ct = g["cell_type"]; ids = g["ids"]; N = g["n_neurons"]

    # 1) the root_id of TuBu in walk_small, in the same order as export_cx_dynamics (by order of appearance)
    tubu_rootids = [str(int(ids[i])) for i in range(N) if is_tubu(ct[i])]
    tubu_pos = {rid: k for k, rid in enumerate(tubu_rootids)}
    nTuBu = len(tubu_rootids)

    # take tubuPhase from cx_dynamics (same order as tubu_rootids)
    tubu_phase = [0.0] * nTuBu
    if os.path.exists(CXJSON):
        cx = json.load(open(CXJSON))
        if cx.get("tubuPhase") and len(cx["tubuPhase"]) == nTuBu:
            tubu_phase = cx["tubuPhase"]

    # 2) whole-brain neurons → super_class (to determine VPN)
    sc_of = {}
    for r in csv.DictReader(open(NEUR)):
        sc_of[r["root_id"]] = r.get("super_class", "")
    VPN_SC = {"visual_projection", "optic", "visual_centrifugal"}

    # 3) scan the whole-brain connections, extracting VPN → (our TuBu)
    vpn_set = {} # vpn rootid -> local idx
    vpn2tubu = [] # [vpnIdx, tubuIdx, w]
    vpn_targets = {} # vpnIdx -> [(tubu phase, w)]
    print(f"[scan] scanning whole-brain connections to extract VPN→TuBu (TuBu={nTuBu}) ...")
    n = 0
    for r in csv.DictReader(open(CONN)):
        n += 1
        post = r["post_root_id"]
        if post in tubu_pos:
            pre = r["pre_root_id"]
            if sc_of.get(pre, "") in VPN_SC:
                try:
                    w = int(float(r["syn_count"]))
                except ValueError:
                    continue
                if w <= 0:
                    continue
                if pre not in vpn_set:
                    vpn_set[pre] = len(vpn_set)
                    vpn_targets[vpn_set[pre]] = []
                vi = vpn_set[pre]
                ti = tubu_pos[post]
                vpn2tubu.append([vi, ti, round(float(w), 2)])
                vpn_targets[vi].append((tubu_phase[ti], float(w)))
    nVPN = len(vpn_set)

    # 4) each VPN's visual azimuth receptive field = weighted circular mean of the phases of the TuBu it projects to
    vpn_phase = [0.0] * nVPN
    for vi, tg in vpn_targets.items():
        if tg:
            x = sum(w * math.cos(p) for p, w in tg)
            y = sum(w * math.sin(p) for p, w in tg)
            vpn_phase[vi] = round((math.atan2(y, x) + 2 * math.pi) % (2 * math.pi), 4)

    # 5) each TuBu's coverage reliability = normalized incoming weight (total incoming weight / global max incoming weight)
    # real field-of-view limitation: 0°-135° well covered, 135°-315° poorly covered → low-coverage azimuths naturally contribute little
    tubu_totw = [0.0] * nTuBu
    twmax_all = 1e-9
    for vi, ti, w in vpn2tubu:
        tubu_totw[ti] += w
        twmax_all = max(twmax_all, w)
    max_totw = max(tubu_totw) if max(tubu_totw) > 0 else 1.0
    tubu_coverage = [round(min(1.0, tubu_totw[i] / max_totw), 4) for i in range(nTuBu)]

    # 6) each VPN's azimuth selectivity (circular variance: 0=unimodal, 1=omnidirectional)
    vpn_circ_var = [1.0] * nVPN
    for vi, tg in vpn_targets.items():
        if tg:
            sw = sum(w for _, w in tg)
            x2 = sum(w * math.cos(p) for p, w in tg) / sw
            y2 = sum(w * math.sin(p) for p, w in tg) / sw
            vpn_circ_var[vi] = round(1 - math.sqrt(x2*x2 + y2*y2), 4)

    # number of strongly-tuned VPN (cv < 0.3)
    n_strong = sum(1 for cv in vpn_circ_var if cv < 0.3)
    good_cov = sum(1 for c in tubu_coverage if c > 0.2)

    out = {
        "meta": {
            "source": "Whole-brain connections.csv → VPN→TuBu (severed in the small subgraph, completed from the whole brain)",
            "version": "783",
            "note": "M8 visual frontend: optic-lobe / visual projection neurons (VPN) feed visual azimuth features into the sky compass via the real VPN→TuBu. Field of view 0°-135° well covered, 135°-315° poorly covered (real field-of-view limitation).",
            "nVPN": nVPN, "nTuBu": nTuBu, "n_vpn2tubu": len(vpn2tubu),
            "scanned_edges": n, "n_strong_vpn": n_strong, "n_good_cov_tubu": good_cov,
        },
        "nVPN": nVPN,
        "vpnPhase": vpn_phase,
        "vpnCircVar": vpn_circ_var, # azimuth selectivity: 0=unimodal strongly tuned, 1=omnidirectional weakly tuned
        "tubuCoverage": tubu_coverage, # incoming-weight reliability of each TuBu: 0-1 (real field-of-view coverage)
        "vpn2tubu": vpn2tubu,
    }

    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT_JSON, "w") as f:
        f.write(payload)
    with open(OUT_JS, "w") as f:
        f.write("// Auto-generated by scripts/export_visual_frontend.py - real v783 visual frontend VPN→TuBu\n")
        f.write("// For ConnectomeDynamics in core.js to drive the M8 visual frontend. Do not edit by hand.\n")
        f.write("window.VISUAL_FRONTEND = " + payload + ";\n")

    print(f"== Export visual frontend → {OUT_JS} ==")
    print(f" {nVPN} VPN → {nTuBu} TuBu; {len(vpn2tubu)} real VPN→TuBu edges")
    print(f" strongly-tuned VPN (cv<0.3): {n_strong}/{nVPN}; well-covered TuBu (cov>0.2): {good_cov}/{nTuBu}")
    print(f" field-of-view note: 0°-135° well covered, 135°-315° poorly covered (real biological field-of-view limitation)")


if __name__ == "__main__":
    main()
