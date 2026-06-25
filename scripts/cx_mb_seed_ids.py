"""
cx_mb_seed_ids.py
=================
FlyWire FAFB v783 -- "cell-type seed" definitions for the central complex (CX) +
mushroom body (MB) spatial-cognition circuits.

This module is the **biological basis** for the "spatial subgraph extraction" step
of the L1 data pipeline: it registers in one place the real neuron
cell_type / hemibrain_type names that SpaceIntelliSim's 11 biologically aligned
modules (see ../SpaceIntelliSim/README.md) depend on, so that
build_connectome.py - beyond stratified sampling by super_class - can
**preferentially retain in full** the neurons of these core spatial circuits.

Design principles
-----------------
1. Register only **type names (string patterns)**, never hard-coded root_id --
   root_id changes with the proofreading version (see the data pipeline doc:
   "version consistency is an iron rule"); type names are relatively stable.
2. Matching uses a **case-insensitive substring/prefix** strategy, tolerating
   naming differences across dumps (FlyWire `cell_type` vs hemibrain `type` column).
3. Each type is annotated with its **owning module (M1..M11)** and a **functional
   note**, serving as both documentation and code.

Reference: ../FAFB783/spatial-neurons-and-mechanisms.md, ../SpaceIntelliSim/README.md
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# CX (central complex) core navigation circuit
# EB(ellipsoid body) / PB(protocerebral bridge) / FB(fan-shaped body) / NO(noduli)
# ---------------------------------------------------------------------------
CX_SEED_TYPES = {
    # --- M1 CompassCore: E-PG ring attractor (heading bump) ---
    "EPG": "M1 E-PG: heading compass bump (EB↔PB), ring-attractor core",
    "PEG": "M1 P-EG: bump maintenance circuit (PB→EB→GA)",
    "Delta7": "M1 Δ7(PB18-glomerulus): global inhibition, maintains a single-peak bump",
    "EL": "M1 EL: EB ring-neuron auxiliary",

    # --- M2 PathIntegrator: P-EN path integration ---
    "PEN": "M2 P-EN: self-motion-driven bump rotation (PB→EB), path integration",
    "PEN1": "M2 P-EN1: angular-velocity integration",
    "PEN2": "M2 P-EN2: gain modulation",

    # --- M3 LandmarkAnchor: ER visual anchoring ---
    "ER": "M3 ER(ring neuron): visual-landmark input to EB, prevents bump drift",
    "ExR": "M3 ExR: extrinsic ring neuron, state modulation of EB",

    # --- M4 SkyCompass: polarized-light global compass ---
    "TuBu": "M4 TuBu: noduli→bulb visual / polarized-light pathway",
    "TS": "M4 TS: polarized-light-related projection",

    # --- M5 VectorPlanner: FB / hΔ goal vector ---
    "FB": "M5 FB tangential/columnar: vector memory and goal vector",
    "hDelta": "M5 hΔ: inter-column integration in FB, home/goal vector",
    "vDelta": "M5 vΔ: vertical integration in FB",
    "FC": "M5 FC: FB→output column",
    "FS": "M5 FS: FB offset projection",
    "PFN": "M5 PFN: noduli→FB, carries speed/direction to the vector integrator",
    "PFL": "M6 PFL2/PFL3: FB→LAL steering output (see M6)",

    # --- M6 SteeringController: PFL steering ---
    "PFL2": "M6 PFL2: forward gain",
    "PFL3": "M6 PFL3: sin(Δθ) left/right turn command → DNa02",
    "PFGs": "M6 PFGs: FB→gait-related",
}

# ---------------------------------------------------------------------------
# MB (mushroom body) spatial-memory circuit
# KC(Kenyon) / DAN(dopaminergic) / MBON(output)
# ---------------------------------------------------------------------------
MB_SEED_TYPES = {
    # --- M7 SpatialMemory: KC sparse coding / DAN dopamine / MBON output ---
    "KC": "M7 Kenyon Cell: sparse landmark coding (KCab/KCg/KCa'b')",
    "KCab": "M7 KCab: αβ lobe",
    "KCg": "M7 KCg: γ lobe (main driver of short-term memory)",
    "KCa'b'": "M7 KCa'b': α'β' lobe",
    "DAN": "M7 DAN(dopaminergic): reward/punishment signals drive LTD plasticity (PPL1/PAM)",
    "PPL1": "M7 PPL1-DAN: punishment signal",
    "PAM": "M7 PAM-DAN: reward signal",
    "MBON": "M7 MBON: memory output (approach/avoidance value)",
    "APL": "M7 APL: global inhibition (sparsifies KC)",
}

# ---------------------------------------------------------------------------
# Input/output interface neurons connecting to CX/MB (ensures the subgraph closes)
# ---------------------------------------------------------------------------
INTERFACE_SEED_TYPES = {
    # --- M8 VisualFrontend: visual front end→ER/TuBu ---
    "LC": "M8 Lobula Columnar: visual-feature projection",
    "MC61": "M8 visual projection neuron → bulb",
    # --- M9 SelfMotionSensor: ascending self-motion ---
    "IPS": "M9 ascending proprioception/self-motion",
    # --- M10 MotorOutput: descending steering execution ---
    "DNa02": "M10 DNa02: steering descending neuron (receives PFL3)",
    "DNa01": "M10 DNa01: steering/forward descending",
    "DNp": "M10 DNp: descending motor command",
    # --- M11 StateModulator: endocrine state modulation ---
    "OA": "M11 octopaminergic modulation",
}

# Summary: all spatial-circuit seed types (for documentation/registration)
ALL_SEED_TYPES = {**CX_SEED_TYPES, **MB_SEED_TYPES, **INTERFACE_SEED_TYPES}

# ---------------------------------------------------------------------------
# Match patterns (used to decide hits against real FlyWire cell_type)
# ---------------------------------------------------------------------------
# Validated against real v783 data: the early "substring anywhere" matching
# **misclassified** visual projections (LC10/LC12... thousands of them),
# ocellar (contains 'ELL'→EL), JO-A (contains 'OA'), etc., as spatial seeds.
# Hence it was changed to **prefix matching**, with the pattern set trimmed to
# the true CX/MB core + exact interface types, excluding overly broad 2-letter
# visual/interface short patterns (LC/EL/OA/TS/IPS/MC61, etc.).
CORE_PATTERNS = [
    # --- CX navigation (stable prefixes) ---
    "EPG", "PEN", "PEG", "DELTA7", "PFN", "PFL", "PFG",
    "HDELTA", "VDELTA", "FC", "FS", "TUBU",
    "ER", # ER1/ER2... ring neuron (prefix; will not falsely hit ocellar)
    "EXR",
    # --- MB memory ---
    "KC", "DAN", "PPL1", "PAM", "MBON", "APL",
    # --- exact motor descending interface (steering execution) ---
    "DNA01", "DNA02",
]
# Note: 'FB' alone is not used as a prefix (it would over-match FB tangential
# naming variants); CX column output is already adequately covered by
# PFN/PFL/hDelta/vDelta/FC/FS, etc.


def _canon(s: str) -> str:
    return str(s).upper().replace("-", "").replace("_", "").replace(" ", "").replace("'", "")


def is_spatial_seed(cell_type: str) -> bool:
    """Decide whether cell_type is a core CX/MB spatial-circuit seed (prefix match).

    Hits: 'EPG_R1' 'hDeltaA' 'PFL3a' 'KCg-m' 'MBON01' 'vDeltaA,vDeltaB' 'FS4A'
    Misses: 'LC10' 'LC12' 'ocellar_retinula_cell' 'JO-A' 'L1' (visual/auditory and other non-core)
    """
    if not cell_type:
        return False
    # In real data, composite types are comma-separated (e.g. 'PFNm,PFNp'); a hit on any segment counts
    for seg in str(cell_type).split(","):
        t = _canon(seg)
        if not t:
            continue
        for p in CORE_PATTERNS:
            if t.startswith(p):
                return True
    return False


def summary() -> str:
    lines = ["CX/MB spatial-circuit seed type registry", "=" * 40]
    for title, group in [("CX navigation circuit", CX_SEED_TYPES),
                         ("MB memory circuit", MB_SEED_TYPES),
                         ("Input/output interface", INTERFACE_SEED_TYPES)]:
        lines.append(f"\n## {title} ({len(group)} types)")
        for k, v in group.items():
            lines.append(f" {k:10s} {v}")
    lines.append(f"\nTotal {len(ALL_SEED_TYPES)} seed types, "
                 f"{len(CORE_PATTERNS)} prefix-match patterns")
    return "\n".join(lines)


if __name__ == "__main__":
    print(summary())
    # Self-check: a few typical variants should hit
    for t in ["EPG_R1", "hDeltaA", "PFL3", "KCg-m", "MBON01", "PEN1_L", "random_neuron"]:
        print(f" is_spatial_seed({t!r}) = {is_spatial_seed(t)}")
