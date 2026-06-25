# FlyWire FAFB v783 Connectome Data Report (L1)

> This report records the actual data situation at the current **L1 data gate**: source, scale, fields, processing outputs, and statistics.
> All figures come from a real run on **actual FlyWire FAFB v783** data (not mock), generated on 2026-06-24.
>
> Related: [`scripts/README.md`](../scripts/README.md) · [`rebuild-flygm/data-pipeline.md`](../rebuild-flygm/data-pipeline.md) · [`rebuild-flygm/local-execution-plan-m2.md`](../rebuild-flygm/local-execution-plan-m2.md)

---

## 1. Data Source (verified, no authentication required)

The data is taken from the **Codex public GCS bucket** (FlyWire FAFB v783, Dorkenwald / Schlegel et al. 2024, *Nature*), with **no login or token required**:

```
https://storage.googleapis.com/flywire-data/codex/data/fafb/783/
```

| Raw file | Compressed size | Content | Use |
|---|---|---|---|
| `connections.csv.gz` | 50.3 MB | aggregated connection table `pre_root_id, post_root_id, neuropil, syn_count, nt_type` | build signed W |
| `classification_with_fw_and_hemibrain_types.csv.gz` | 1.4 MB | `root_id, flow, super_class, cell_type, hemibrain_type` | node partitioning / subgraph |
| `neurons.csv.gz` | 1.7 MB | `root_id, nt_type, ...` (neuron-level transmitter) | fill in nt |

> **Version consistency is an iron rule**: all three tables are locked to **v783**, otherwise the `root_id`s will not line up.
> Download and merging are done automatically by [`scripts/download_connectome.py`](../scripts/download_connectome.py) `--source codex` (pure standard library urllib + gzip).

---

## 2. Raw Data Scale (after decompression)

| File | Size | Rows | Description |
|---|---|---|---|
| `raw/connections.csv` | 189 MB | **3,869,878** | whole-brain aggregated directed edges (by pre-post-neuropil) |
| `raw/neurons.csv` (merged output) | 6.2 MB | **139,255** | whole-brain neurons + flow/super_class/cell_type/nt |
| `raw/classification.csv` | 7.8 MB | 139,255 | classification source table |
| `raw/codex_neurons.csv` | 8.2 MB | 139,255 | transmitter source table |

> This **fully matches** the estimate of "~139k neurons, several million edges after aggregating to pre-post" in [`data pipeline §1.4`](../rebuild-flygm/data-pipeline.md). The per-synapse raw table (`fafb_v783_princeton_synapse_table.csv.gz`, 2.7 GB) is **not downloaded** per the plan.

---

## 3. Whole-Brain Neuron Statistics (N=139,255)

### 3.1 super_class Distribution

| super_class | Count | Share |
|---|---:|---:|
| optic (optic lobe) | 77,536 | 55.7% |
| central (central brain) | 32,388 | 23.3% |
| sensory | 16,903 | 12.1% |
| visual_projection | 8,053 | 5.8% |
| ascending | 2,362 | 1.7% |
| descending | 1,303 | 0.9% |
| visual_centrifugal | 524 | 0.4% |
| motor | 106 | 0.08% |
| endocrine | 80 | 0.06% |

> The visual system (optic + visual_projection + visual_centrifugal ≈ 86,113) accounts for **62%** of the whole brain, which is exactly why M2 subgraph sampling needs to **aggressively downsample** the visual classes.

### 3.2 flow Distribution (basis for the three-way partition)

| flow | Count | Share |
|---|---:|---:|
| intrinsic (V_i) | 118,501 | 85.1% |
| afferent (V_a) | 19,265 | 13.8% |
| efferent (V_e) | 1,489 | 1.1% |

The three classes are **non-empty, mutually exclusive, and complete** (sum = 139,255), satisfying FlyGM's V_a/V_i/V_e partition requirement.

### 3.3 Neurotransmitter (nt_type) Distribution

| nt | Count | Polarity (signed W) |
|---|---:|---|
| ACH (acetylcholine) | 82,298 | **+** excitatory |
| GLUT (glutamate) | 19,605 | **+** excitatory |
| GABA | 16,017 | **−** inhibitory |
| SER (serotonin) | 1,021 | 0 modulatory |
| DA (dopamine) | 584 | 0 modulatory |
| OCT (octopamine) | 72 | 0 modulatory |
| **(missing)** | **19,658** | 0 (unannotated) |

> Neuron-level nt is missing for **14.1%** (mostly unpredicted optic-lobe cells); but when building the signed W, the **synapse-level nt** is used (see §5), which provides more complete coverage.

---

## 4. Core Spatial-Cognition Neurons (CX/MB seeds)

Per the prefix matching in [`scripts/cx_mb_seed_ids.py`](../scripts/cx_mb_seed_ids.py), a total of **7,822** CX/MB spatial-circuit core neurons (141 cell types) were hit across the whole brain. Top types:

| cell_type | Count | Module |
|---|---:|---|
| KCg-m / KCab / KCapbp-* / KCab-p | 5,172 | M7 mushroom-body Kenyon cells (sparse landmark coding) |
| PFNm,PFNp / PFNa | 376 | M5 PFN (noduli → FB vector integration) |
| vDeltaA-M / vDeltaF-I | 388 | M5 FB vertical integration |
| FS4 / FS3 / FS1 | 252 | M5 FB offset projection |
| ER3d / ER2 | 92 | M3 visual-anchoring Ring neurons |
| TuBu03-05 | 44 | M4 polarized-light pathway |
| FC1A,FC1B,FC1F | 43 | M5 FB → output columns |
| EPG | 47 | M1 heading-compass bump |
| PAM08 | 46 | M7 reward dopamine |

> **Data-quality correction record**: early "arbitrary substring" matching mistakenly judged `LC10/LC12` (thousands of visual projections), `ocellar_retinula_cell` (containing ELL→EL), and `JO-A` (containing OA) as seeds, inflating the count to 13,724. After switching to **prefix matching + a streamlined pattern set**, it was tightened to **7,822 truly core** neurons, with the counterexamples (LC/ocellar/JO/L1/ME) all correctly excluded.

---

## 5. Processing Output: the Locomotion Subgraph (walk_small)

Generated by [`scripts/build_connectome.py`](../scripts/build_connectome.py) `--scale small`.

### 5.1 Subgraph Scale

| Metric | Value |
|---|---:|
| Number of nodes N | **10,157** |
| Number of edges E (nonzero signed W) | **81,121** |
| Positive edges (excitatory) | 62,018 (76.4%) |
| Negative edges (inhibitory) | 19,103 (23.6%) |
| V_a / V_i / V_e | 280 / 8,438 / 1,439 |
| Discarded invalid edges (both ends not in subgraph / self-loops) | 3,703,337 |
| Modulatory zeroed-out edges (SER/DA/OCT) | 6,760 |

### 5.2 Subgraph super_class Composition

| super_class | Count | Sampling strategy |
|---|---:|---|
| central | 8,118 | keep all CX/MB spatial seeds + quota 300 |
| descending | 1,303 | **keep all** of the motor trunk |
| sensory / optic | 200 / 200 | tiered quota |
| motor | 106 | keep all of the motor trunk |
| ascending | 80 | quota |
| visual_centrifugal / visual_projection | 60 / 60 | aggressive visual downsampling |
| endocrine | 30 | quota |

> Subgraph sampling priority: **① keep all of the motor trunk (descending+motor) → ② keep all CX/MB spatial seeds → ③ tiered quotas per super_class**. This ensures the navigation/memory core circuits + the motor-output pathways are complete.

### 5.3 Signed Weight W Construction (synapse-level transmitter)

```
W[post, pre] = Σ signed(nt) · syn_count (aggregated by pre-post)
  ACH/GLUT/HIS → +syn_count GABA/GLY → −syn_count SER/DA/OCT → 0
```

Synapse-level nt distribution of the connection table (3.87M edges): ACH 2,258,155 / GABA 865,318 / GLUT 654,183 / DA 37,705 / SER 37,450 / OCT 17,067. **No missing values**-this is the advantage of using synapse-level rather than neuron-level nt.

### 5.4 Baseline Graphs (control experiments)

| Output | Size | Description |
|---|---|---|
| `walk_small.json/.pt` | 1.8 MB | real connectome subgraph (signed W) |
| `rewired_small.json/.pt` | 1.7 MB | degree-preserving random rewiring (unweighted, unit strength) |
| `er_small.json/.pt` | 1.8 MB | Erdős-Rényi matched N/E (unweighted) |

---

## 6. L1 Acceptance Results

Automatically checked by [`scripts/validate_data.py`](../scripts/validate_data.py); the **main graph passes 17/17 + each baseline 10/10**:

- `edge_index` shape `[2, E]`, `edge_weight` length = E, indices fall in `[0, N)`
- V_a/V_i/V_e non-empty + mutually exclusive + complete (union = N)
- signed weights have both positive edges (+62,018) and negative edges (−19,103)
- meta positive/negative edge counts are consistent with reality
- contains 7,822 CX/MB spatial seeds; the key types EPG/PFL/KC/MBON are all hit

---

## 7. Output Inventory and Reproduction

```
data/connectome/
├── raw/
│ ├── connections.csv 189 MB 3,869,878 edges (.gitignore)
│ ├── neurons.csv 6.2 MB 139,255 neurons (.gitignore)
│ ├── classification.csv 7.8 MB (.gitignore)
│ └── codex_neurons.csv 8.2 MB (.gitignore)
├── walk_small.json/.pt real subgraph N=10,157 E=81,121
├── rewired_small.json/.pt degree-preserving baseline
└── er_small.json/.pt ER baseline
```

> Both the raw data and the outputs are added to [`.gitignore`](../.gitignore) (regenerable in one command by script). One-command reproduction:
> ```bash
> SOURCE=codex bash scripts/prepare_data.sh
> ```

---

## 8. Backend Notes (.json vs .pt, both produced)

The scientific environment is already set up with **uv** (`.venv`, python 3.12, **MPS available**): numpy 2.5.0 / scipy 1.18.0 / torch 2.12.1 / networkx 3.6.1 (see [`scripts/requirements.txt`](../scripts/requirements.txt)).

The same command, run under `.venv`, automatically outputs the standard **`.pt`** (`torch.save`); the measured internal structure:

| Field | Type | dtype | Shape |
|---|---|---|---|
| `edge_index` | Tensor | int64 | (2, 81121) |
| `edge_weight` | Tensor | float32 | (81121,) |
| `V_a` / `V_i` / `V_e` | Tensor | int64 | (280,) / (8438,) / (1439,) |
| `cell_type` | list | str | len 10157 |
| `n_neurons` / `meta` | int / dict | - | - |

It can be used directly for FlyGM's scatter message passing `M = W·H`. Output inventory:

```
data/connectome/
├── walk_small.pt 2.1 MB ← real v783 subgraph (torch)
├── rewired_small.pt 2.0 MB
├── er_small.pt 2.1 MB
└── *.json (bare-environment equivalent outputs, logically identical)
```

Generation / conversion commands:
```bash
.venv/bin/python scripts/build_connectome.py --scale small --baselines # produce .pt directly
.venv/bin/python scripts/build_connectome.py --to-pt data/connectome/walk_small.json # json→pt
```

---

## 9. Next Steps

`walk_small.pt` is ready to be used for:
1. **FlyGM model skeleton** ([`rebuild-flygm/local-execution-plan-m2.md`](../rebuild-flygm/local-execution-plan-m2.md)): scatter message passing + 1-batch overfit (loss→0)
2. **SIS v2 module export** (all 9 `export_*.py` in [`scripts/`](../scripts/) are complete) → real connectome driving M1-M11
3. **Full-graph version `walk_full.pt`** (`--scale full`, N≈139k) for cloud training

**Current status**: L1 conquered , all SIS v2 M1-M11 implemented , `sis-pc/app/` runnable demo .

> L1 (this project's "greatest uncertainty") has been thoroughly conquered with **real v783 data**. SIS Phase 0 (Gate 0) is fully complete.
