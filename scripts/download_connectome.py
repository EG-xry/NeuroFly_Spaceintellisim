#!/usr/bin/env python3
"""
download_connectome.py
======================
L1 data acquisition -- lands the two aggregate tables of FlyWire FAFB v783 into
`data/connectome/raw/`:
  - neurons.csv (root_id, super_class, flow, cell_type, nt_type)
  - connections.csv (pre_root_id, post_root_id, syn_count, nt_type)

Supports three sources (in recommended order):
  --source codex download from a Codex pre-packaged dump (recommended, no token needed)
  --source cave programmatic download via CAVEclient (needs a token, flexible)
  --source mock synthesize a **biologically plausible** small connectome using
                    only the standard library, for running the **L1 pipeline
                    end-to-end** when no scientific-computing environment is installed.

Design notes
------------
* The real sources (codex/cave) depend on requests / caveclient / pandas; if these
  are missing, clear installation guidance is given rather than crashing.
* The mock source **uses only the Python standard library** (csv/random), so it can
  immediately produce raw CSVs even on bare Python 3.14, making build_connectome.py
  verifiable throughout.
* It **locks to v783** throughout, with field naming aligned to the data pipeline doc §1.5.

Usage
-----
    python3 scripts/download_connectome.py --source mock --n-neurons 1200
    python3 scripts/download_connectome.py --source codex --version 783
    python3 scripts/download_connectome.py --source cave --version 783
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import textwrap

RAW_DIR = os.path.join("data", "connectome", "raw")
NEURONS_CSV = os.path.join(RAW_DIR, "neurons.csv")
CONNECTIONS_CSV = os.path.join(RAW_DIR, "connections.csv")

# v783 neurotransmitter labels (common FlyWire naming)
NT_EXC = ["ACH", "GLUT", "HIS"] # excitatory
NT_INH = ["GABA", "GLY"] # inhibitory
NT_MOD = ["SER", "DA", "OCT"] # modulatory (sign 0)

# Typical super_class -> flow mapping (aligned with FlyWire annotation)
SUPERCLASS_FLOW = {
    "sensory": "afferent",
    "ascending": "afferent",
    "visual_projection": "afferent",
    "optic": "intrinsic",
    "central": "intrinsic",
    "visual_centrifugal": "intrinsic",
    "endocrine": "intrinsic",
    "descending": "efferent",
    "motor": "efferent",
}

# ===========================================================================
# Source A: Codex pre-packaged dump
# ===========================================================================
CODEX_HINT = textwrap.dedent(
    """
    [Codex download guide] https://codex.flywire.ai/api/download
      1. After logging in (Google account), go to the Download page and select version = 783
      2. Download the following two files (aggregate tables, not the per-synapse raw table):
           - neurons (csv/feather) → contains super_class / flow / cell_type / nt_type
           - connections (csv/feather) → contains pre/post root_id / syn_count / nt_type
      3. Decompress, rename, and place into: {raw}
           {neurons}
           {connections}
      4. Re-run build_connectome.py.

    If a token is configured, you can also use `--source cave` to fetch automatically.
    """
).format(raw=RAW_DIR, neurons=NEURONS_CSV, connections=CONNECTIONS_CSV)


# Codex public GCS bucket (no authentication; tested to download v783 aggregate tables directly)
GCS_BASE = "https://storage.googleapis.com/flywire-data/codex/data/fafb"


def _http_get(url: str, dst: str, timeout: int = 600) -> bool:
    """Download a file with the standard-library urllib (respects the https_proxy environment variable)."""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FruitFly-L1/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r, open(dst, "wb") as f:
            total = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                total += len(chunk)
        print(f"[codex] ↓ {os.path.basename(dst)} {total/1e6:.2f} MB")
        return total > 0
    except Exception as e: # noqa: BLE001
        print(f"[codex] download failed {url}: {e}", file=sys.stderr)
        return False


def _gunzip(src_gz: str, dst: str) -> bool:
    import gzip
    import shutil
    try:
        with gzip.open(src_gz, "rb") as fi, open(dst, "wb") as fo:
            shutil.copyfileobj(fi, fo)
        return True
    except Exception as e: # noqa: BLE001
        print(f"[codex] decompression failed {src_gz}: {e}", file=sys.stderr)
        return False


def _merge_classification_to_neurons(classification_csv: str,
                                     codex_neurons_csv: str,
                                     out_csv: str) -> bool:
    """Merge classification (flow/super_class/cell_type) and neurons (nt_type)
    by root_id into a standard neurons.csv (standard-library csv only)."""
    # Read the nt_type mapping
    nt_map = {}
    if os.path.exists(codex_neurons_csv):
        with open(codex_neurons_csv, newline="") as f:
            for row in csv.DictReader(f):
                rid = row.get("root_id")
                if rid:
                    nt_map[rid] = (row.get("nt_type") or "").strip()
    n_out = 0
    with open(classification_csv, newline="") as fi, \
            open(out_csv, "w", newline="") as fo:
        rdr = csv.DictReader(fi)
        w = csv.writer(fo)
        w.writerow(["root_id", "super_class", "flow", "cell_type", "nt_type"])
        for row in rdr:
            rid = row.get("root_id")
            if not rid:
                continue
            sc = (row.get("super_class") or "").strip()
            flow = (row.get("flow") or "").strip()
            # cell_type prefers cell_type, falls back to hemibrain_type
            ct = (row.get("cell_type") or row.get("hemibrain_type") or "").strip()
            nt = nt_map.get(rid, "")
            w.writerow([rid, sc, flow, ct, nt])
            n_out += 1
    print(f"[codex] merged → {out_csv} ({n_out} neurons)")
    return n_out > 0


def download_codex(version: str) -> bool:
    """Download v783 aggregate tables from the public Codex GCS bucket (no authentication, standard library only).

    Downloads:
      - connections.csv.gz (aggregate connection table, with synapse-level nt_type)
      - classification_*.csv.gz (flow / super_class / cell_type)
      - neurons.csv.gz (neuron-level nt_type, used to fill in)
    Standard outputs:
      - data/connectome/raw/connections.csv
      - data/connectome/raw/neurons.csv (classification + nt merged)
    """
    base = f"{GCS_BASE}/{version}"
    os.makedirs(RAW_DIR, exist_ok=True)
    tmp = os.path.join(RAW_DIR, "_tmp")
    os.makedirs(tmp, exist_ok=True)

    files = {
        "connections": ("connections.csv.gz", CONNECTIONS_CSV),
        "classification": ("classification_with_fw_and_hemibrain_types.csv.gz",
                            os.path.join(tmp, "classification.csv")),
        "neurons_nt": ("neurons.csv.gz", os.path.join(tmp, "codex_neurons.csv")),
    }

    print(f"[codex] downloading v{version} aggregate tables from the public GCS bucket (no authentication)")
    print(f"[codex] {base}")

    # 1) connections
    gz = os.path.join(tmp, "connections.csv.gz")
    if not _http_get(f"{base}/{files['connections'][0]}", gz):
        print(CODEX_HINT)
        return False
    if not _gunzip(gz, CONNECTIONS_CSV):
        return False

    # 2) classification
    gz = os.path.join(tmp, "classification.csv.gz")
    if not _http_get(f"{base}/{files['classification'][0]}", gz):
        return False
    _gunzip(gz, files["classification"][1])

    # 3) neurons (nt)
    gz = os.path.join(tmp, "codex_neurons.csv.gz")
    if not _http_get(f"{base}/{files['neurons_nt'][0]}", gz):
        return False
    _gunzip(gz, files["neurons_nt"][1])

    # 4) Merge into a standard neurons.csv
    ok = _merge_classification_to_neurons(
        files["classification"][1], files["neurons_nt"][1], NEURONS_CSV)

    # Clean up temporary gz files (keep the decompressed intermediate csv for troubleshooting)
    for fn in os.listdir(tmp):
        if fn.endswith(".gz"):
            try:
                os.remove(os.path.join(tmp, fn))
            except OSError:
                pass
    print(f"[codex] done → {NEURONS_CSV} / {CONNECTIONS_CSV}")
    return ok


# ===========================================================================
# Source B: CAVEclient programmatic download
# ===========================================================================
def download_cave(version: str) -> bool:
    try:
        from caveclient import CAVEclient
    except ImportError:
        print("[cave] caveclient not installed. Install: pip install caveclient pandas pyarrow",
              file=sys.stderr)
        return False
    try:
        import pandas as pd
    except ImportError:
        print("[cave] pandas not installed. Install: pip install pandas pyarrow", file=sys.stderr)
        return False

    print(f"[cave] connecting to flywire_fafb_production, materialization={version} ...")
    client = CAVEclient("flywire_fafb_production")
    # First time requires authorization: client.auth.get_new_token() (browser); token stored at ~/.cloudvolume/secrets
    try:
        ver = int(version)
    except ValueError:
        ver = None

    # --- Neuron annotation table ---
    print("[cave] fetching neuron annotations (cell_type / super_class / flow / nt) ...")
    # Table names vary by CAVE deployment; try common names first; hint on failure.
    neurons_df = None
    for tbl in ["neuron_information_v2", "cell_info", "neuron_information"]:
        try:
            neurons_df = client.materialize.query_table(tbl, materialization_version=ver)
            print(f"[cave] matched neuron table: {tbl} ({len(neurons_df)} rows)")
            break
        except Exception as e: # noqa: BLE001
            print(f"[cave] table {tbl} unavailable: {e}")
    if neurons_df is None:
        print("[cave] could not obtain the neuron table; please use a Codex dump instead.", file=sys.stderr)
        return False

    # --- Connection table (synapses with neurotransmitter) ---
    print("[cave] fetching connection table (pre/post/syn_count/nt) ... the full table is large, please be patient")
    conns_df = None
    for tbl in ["synapses_nt_v1", "connections", "synapse_table"]:
        try:
            conns_df = client.materialize.query_table(tbl, materialization_version=ver)
            print(f"[cave] matched connection table: {tbl} ({len(conns_df)} rows)")
            break
        except Exception as e: # noqa: BLE001
            print(f"[cave] table {tbl} unavailable: {e}")
    if conns_df is None:
        print("[cave] could not obtain the connection table; please use a Codex dump instead.", file=sys.stderr)
        return False

    os.makedirs(RAW_DIR, exist_ok=True)
    neurons_df.to_csv(NEURONS_CSV, index=False)
    conns_df.to_csv(CONNECTIONS_CSV, index=False)
    print(f"[cave] saved → {NEURONS_CSV} / {CONNECTIONS_CSV}")
    return True


# ===========================================================================
# Source C: Mock synthesis (standard library only) -- lets the L1 pipeline be verified end-to-end in a bare environment
# ===========================================================================
def _rand_root_id(rng: random.Random) -> int:
    # Mimic the magnitude of FlyWire 18-digit root_id
    return 720575940000000000 + rng.randint(0, 9_999_999_999)


def synth_mock(n_neurons: int, seed: int = 0):
    """Synthesize a small connectome containing CX/MB spatial-circuit structure.

    Structural guarantees:
      * All three flow classes (afferent/intrinsic/efferent) are non-empty
      * Both excitatory and inhibitory transmitters are present (positive and negative signed-W edges are present)
      * Contains cell_type values that cx_mb_seed_ids can hit (EPG/PEN/PFL3/ER/Delta7/KCg/DAN/MBON/DNa02...)
      * Connections follow a local "pre→post" preference, forming a recognizable circuit rather than pure randomness
    """
    rng = random.Random(seed)

    # 1) Generate neurons by super_class quota (same order of magnitude as QUOTA_SMALL)
    quota = {
        "sensory": int(n_neurons * 0.15),
        "optic": int(n_neurons * 0.15),
        "central": int(n_neurons * 0.40),
        "visual_projection": int(n_neurons * 0.05),
        "visual_centrifugal": int(n_neurons * 0.04),
        "ascending": int(n_neurons * 0.06),
        "descending": int(n_neurons * 0.07),
        "motor": int(n_neurons * 0.05),
        "endocrine": int(n_neurons * 0.03),
    }
    # CX/MB key types (placed in central) -- give the spatial subgraph real "seeds"
    cx_mb_types = (
        ["EPG"] * 16 + ["PEN1"] * 16 + ["PEG"] * 16 + ["Delta7"] * 8 +
        ["ER"] * 14 + ["PFN"] * 12 + ["hDelta"] * 10 + ["PFL3"] * 12 +
        ["PFL2"] * 6 + ["FC"] * 6 + ["TuBu"] * 10 +
        ["KCg"] * 30 + ["KCab"] * 20 + ["DAN"] * 8 + ["MBON"] * 12 + ["APL"] * 2
    )
    iface_types = {
        "descending": ["DNa02", "DNa01", "DNp"],
        "ascending": ["IPS"],
        "visual_projection": ["LC", "MC61"],
        "endocrine": ["OA"],
    }

    neurons = [] # (root_id, super_class, flow, cell_type, nt_type)
    idx_by_class: dict[str, list[int]] = {sc: [] for sc in quota}
    type_pool: dict[str, list[int]] = {}

    def pick_nt(sc: str) -> str:
        # Inhibitory types are more common centrally; sensory is mostly ACH
        if sc in ("central", "optic"):
            return rng.choices(NT_EXC + NT_INH + NT_MOD,
                               weights=[5, 3, 1, 4, 2, 1, 1, 1])[0]
        if sc == "sensory":
            return rng.choices(["ACH", "GLUT", "HIS"], weights=[6, 2, 2])[0]
        return rng.choices(NT_EXC + NT_INH, weights=[6, 2, 1, 2, 1])[0]

    nid = 0
    cx_ptr = 0
    for sc, q in quota.items():
        for _ in range(max(q, 1)):
            rid = _rand_root_id(rng)
            flow = SUPERCLASS_FLOW[sc]
            ctype = ""
            if sc == "central" and cx_ptr < len(cx_mb_types):
                ctype = cx_mb_types[cx_ptr]
                cx_ptr += 1
            elif sc in iface_types:
                ctype = rng.choice(iface_types[sc])
            nt = pick_nt(sc)
            # Force inhibitory types: Delta7/APL/ER are mostly GABA
            if ctype in ("Delta7", "APL"):
                nt = "GABA"
            neurons.append((rid, sc, flow, ctype, nt))
            idx_by_class[sc].append(nid)
            if ctype:
                type_pool.setdefault(ctype, []).append(nid)
            nid += 1
    N = len(neurons)

    # 2) Generate connections -- circuit-like preference + background randomness
    edges: dict[tuple[int, int], int] = {}

    def add_edge(u: int, v: int, w: int = None):
        if u == v:
            return
        w = w if w is not None else rng.randint(1, 30)
        edges[(u, v)] = edges.get((u, v), 0) + w

    def connect_types(src_t, dst_t, density=0.5, wmax=40):
        for u in type_pool.get(src_t, []):
            for v in type_pool.get(dst_t, []):
                if rng.random() < density:
                    add_edge(u, v, rng.randint(3, wmax))

    # CX compass circuit: EPG<->PEN<->PEG, Delta7 global inhibition
    connect_types("EPG", "PEN1", 0.4)
    connect_types("PEN1", "EPG", 0.4)
    connect_types("EPG", "PEG", 0.4)
    connect_types("PEG", "EPG", 0.3)
    connect_types("Delta7", "EPG", 0.6) # inhibition (Delta7=GABA)
    connect_types("ER", "EPG", 0.3) # visual anchoring
    connect_types("TuBu", "ER", 0.4)
    # Vector/steering: PFN->hDelta->PFL3->DNa02
    connect_types("PFN", "hDelta", 0.4)
    connect_types("hDelta", "PFL3", 0.4)
    connect_types("hDelta", "PFL2", 0.3)
    connect_types("PFL3", "DNa02", 0.5)
    connect_types("PFL2", "DNa01", 0.4)
    # MB memory: KC->MBON, DAN->KC/MBON, APL inhibits KC
    connect_types("KCg", "MBON", 0.2)
    connect_types("KCab", "MBON", 0.2)
    connect_types("DAN", "MBON", 0.3)
    connect_types("DAN", "KCg", 0.1)
    connect_types("APL", "KCg", 0.3) # inhibition
    connect_types("MBON", "PFL3", 0.2) # memory modulates steering

    # Background: random edges following flow directionality (afferent→intrinsic→efferent preference)
    afferent = [i for i in range(N) if neurons[i][2] == "afferent"]
    intrinsic = [i for i in range(N) if neurons[i][2] == "intrinsic"]
    efferent = [i for i in range(N) if neurons[i][2] == "efferent"]
    target_edges = N * 8 # average out-degree ~8
    pools_pref = [(afferent, intrinsic), (intrinsic, intrinsic),
                  (intrinsic, efferent), (intrinsic, afferent)]
    while len(edges) < target_edges:
        src_pool, dst_pool = rng.choices(pools_pref, weights=[3, 5, 3, 1])[0]
        if not src_pool or not dst_pool:
            continue
        u = rng.choice(src_pool)
        v = rng.choice(dst_pool)
        add_edge(u, v)

    return neurons, edges


def write_mock(n_neurons: int, seed: int) -> bool:
    neurons, edges = synth_mock(n_neurons, seed)
    os.makedirs(RAW_DIR, exist_ok=True)

    with open(NEURONS_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["root_id", "super_class", "flow", "cell_type", "nt_type"])
        for rid, sc, flow, ctype, nt in neurons:
            w.writerow([rid, sc, flow, ctype, nt])

    id_list = [r[0] for r in neurons]
    nt_list = [r[4] for r in neurons]
    with open(CONNECTIONS_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pre_root_id", "post_root_id", "syn_count", "nt_type"])
        for (u, v), syn in edges.items():
            # Synapse-level nt takes the presynaptic neuron's transmitter
            w.writerow([id_list[u], id_list[v], syn, nt_list[u]])

    print(f"[mock] synthesized N={len(neurons)} neurons, E={len(edges)} aggregate edges")
    print(f"[mock] → {NEURONS_CSV}")
    print(f"[mock] → {CONNECTIONS_CSV}")
    print("[mock] Note: this is synthetic data for pipeline verification, not real v783."
          " For real data, use --source codex / cave.")
    return True


# ===========================================================================
def main():
    ap = argparse.ArgumentParser(description="Download/synthesize the FlyWire v783 connectome aggregate tables")
    ap.add_argument("--source", choices=["codex", "cave", "mock"], default="mock",
                    help="data source (default mock: runs immediately in a bare environment)")
    ap.add_argument("--version", default="783", help="materialization version (locked to 783)")
    ap.add_argument("--n-neurons", type=int, default=1200,
                    help="mock mode: number of neurons to synthesize")
    ap.add_argument("--seed", type=int, default=0, help="mock random seed")
    args = ap.parse_args()

    print(f"== download_connectome (source={args.source}, version={args.version}) ==")
    ok = False
    if args.source == "codex":
        ok = download_codex(args.version)
    elif args.source == "cave":
        ok = download_cave(args.version)
    else:
        ok = write_mock(args.n_neurons, args.seed)

    if not ok:
        print("\nDownload incomplete. Please follow the guidance above to obtain the dump manually and retry, "
              "or first run the pipeline with `--source mock`.", file=sys.stderr)
        sys.exit(1)
    print("== done ==")


if __name__ == "__main__":
    main()
