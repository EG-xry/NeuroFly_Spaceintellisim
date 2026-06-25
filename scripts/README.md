# `scripts/` - Connectome data pipeline + SpaceIntelliSim export tools

> Implements **Phase L1** of [`rebuild-flygm/local-execution-plan-m2.md`](../rebuild-flygm/local-execution-plan-m2.md) (connectome data → subgraph + signed W), plus the connectome data export for all 11 biologically-aligned modules of SIS v2.
>
> **L1 is the choke point of the entire project**-flagged across multiple proposals as "the largest uncertainty; if the data can't be obtained, everything else is blocked." This pipeline turns it from a "plan" into something "runnable and acceptance-verifiable."

---

## One-command run

```bash
# Real FlyWire v783 (recommended): auth-free download from the public Codex GCS bucket + build + validate
SOURCE=codex bash scripts/prepare_data.sh

# mock synthetic data (works end-to-end with bare Python when there is no network / no scientific environment, to verify the pipeline logic)
bash scripts/prepare_data.sh
```

Outputs land in [`data/connectome/`](../data/connectome/): `walk_small.{pt,json}` + `rewired_small` + `er_small`.

> **Real data is fully wired up and acceptance-tested in a live run** (see "Real data sources" and "Live run results" below).

---

## All scripts

### L1 connectome data pipeline (Python)

| Script | Responsibility |
|---|---|
| [`cx_mb_seed_ids.py`](cx_mb_seed_ids.py) | CX/MB spatial-circuit **cell-type seed table** (37 classes, EPG/PEN/PFL3/ER/Δ7/KC/DAN/MBON...), the biological basis for subgraph extraction |
| [`download_connectome.py`](download_connectome.py) | Fetch the v783 aggregate tables → `data/connectome/raw/`, three sources: `codex` / `cave` / `mock` |
| [`build_connectome.py`](build_connectome.py) | Clean → signed W → three-class partition → subgraph sampling → COO `edge_index` → baseline graphs |
| [`validate_data.py`](validate_data.py) | L1 exit-criteria validation (shapes / three-class non-empty, mutually exclusive, complete / positive & negative edges / spatial-seed coverage) |

### SIS v2 module data export (Python → JS)

| Script | Export target | Output |
|---|---|---|
| [`export_cx_dynamics.py`](export_cx_dynamics.py) | M1-M4: CX 153 neurons + ER 278 + TuBu 150 | `sis-pc/app/cx_dynamics_data.js` |
| [`export_mb_dynamics.py`](export_mb_dynamics.py) | M7: KC 120 + MBON 96 (490 synapses) | `sis-pc/app/mb_dynamics_data.js` |
| [`export_steering_dynamics.py`](export_steering_dynamics.py) | M5-M6: hΔ 190 + PFL3 24 (251+24 synapses) | `sis-pc/app/steering_dynamics_data.js` |
| [`export_visual_frontend.py`](export_visual_frontend.py) | M8: VPN 745 (16244 synapses) | `sis-pc/app/visual_frontend_data.js` |
| [`export_self_motion.py`](export_self_motion.py) | M9: PFN 437 (710+162 synapses) | `sis-pc/app/self_motion_data.js` |
| [`export_motor_output.py`](export_motor_output.py) | M10: DNa02 2 + DN 30 (30 synapses) | `sis-pc/app/motor_output_data.js` |
| [`export_state_modulator.py`](export_state_modulator.py) | M11: APL/ExR/OA 32 (10865 synapses) | `sis-pc/app/state_modulator_data.js` |
| [`export_viz_graph.py`](export_viz_graph.py) | Visualization connection graph (88 neurons / 638 synapses) | `sis-pc/app/connectome_viz_data.js` |

### Golden Reference tools (Node.js)

| Script | Responsibility |
|---|---|
| [`gen_golden_reference.js`](gen_golden_reference.js) | Generate the three golden trajectories - CX bump + MB learning + PFL3 steering → `data/golden/cx_golden.json` |
| [`verify_golden.js`](verify_golden.js) | Compare the current implementation against golden, 5/5 guard (heading/coherence/bump16/valence/cmd) |
| [`fixed_point_study.js`](fixed_point_study.js) | Fixed-point pre-study: Q8.8/Q4.12/Q1.15 vs float64 precision comparison, basis for FPGA design |

---

## Dual backend: graceful degradation

Locally this is **bare Python 3.14 (no numpy/pandas/scipy/torch)**, so the scripts are designed for a dual backend:

| Environment | `download` source | `build` output | Purpose |
|---|---|---|---|
| **Bare Python** | `mock` (standard-library synthetic) | `walk_*.json` | Immediately verify **pipeline logic correctness** |
| **`.venv` (scientific environment, ready)** | `codex` / `cave` (real v783) | `walk_*.pt` (torch.save) | Production, fed to FlyGM/SpaceIntelliSim |

### Scientific environment already installed (uv venv)

No conda locally; we use **uv** instead to create `.venv` (python 3.12, **MPS available**):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python numpy scipy torch # see requirements.txt
# afterwards, running the scripts with .venv automatically outputs .pt:
.venv/bin/python scripts/build_connectome.py --scale small --baselines
.venv/bin/python scripts/validate_data.py data/connectome/walk_small.pt
```

Pinned versions ([`requirements.txt`](requirements.txt)): numpy 2.5.0 / scipy 1.18.0 / torch 2.12.1 / networkx 3.6.1.

> An existing `.json` can also be converted to `.pt` in one command:
> ```bash
> .venv/bin/python scripts/build_connectome.py --to-pt data/connectome/walk_small.json
> ```

---

## Key design: signed weight W (paper Equation 1)

Synaptic counts are signed according to neurotransmitter polarity (data pipeline Step 5):

| Transmitter | Polarity | Handling |
|---|---|---|
| ACH / GLUT / HIS / ASP | excitatory | `+syn_count` |
| GABA / GLY | inhibitory | `−syn_count` |
| SER / DA / OCT (modulatory) | - | set to 0 (not included in ± in the paper) |

`W[post, pre] = Σ signed(nt)·syn`, aligned with the message-passing `M = W·H` semantics (rows = postsynaptic receivers).

## Key design: spatial subgraph priority retention

Beyond the "motor-backbone priority + tiered quota" of §1.6 in the data pipeline, the subgraph sampling in `build_connectome.py` **additionally gives top priority to fully retaining the CX/MB spatial seeds** (matched via [`cx_mb_seed_ids.is_spatial_seed()`](cx_mb_seed_ids.py)), ensuring the real circuits (compass / path integration / steering / memory) that SpaceIntelliSim's 11 biologically-aligned modules depend on are not dropped during sampling.

---

## L1 acceptance criteria (auto-checked by `validate_data.py`)

Main graph 17 items / baseline graphs 10 items; all green = pass:

- `edge_index` shape `[2, E]`, `edge_weight` length = E, indices fall within `[0, N)`
- `V_a` / `V_i` / `V_e` three classes **non-empty + mutually exclusive + complete** (afferent/intrinsic/efferent)
- Signed weights **have both positive and negative edges** (neurotransmitter polarity is in effect)
- Subgraph contains **CX/MB spatial seeds** (spot-check key types EPG / PFL / KC / MBON)

Current **mock pipeline live run: main graph 17/17, baselines 10/10 all pass**.

---

## Output structure

```
data/connectome/
├── raw/
│ ├── neurons.csv # root_id, super_class, flow, cell_type, nt_type
│ └── connections.csv # pre_root_id, post_root_id, syn_count, nt_type
├── walk_small.{pt,json} # subgraph: {edge_index, edge_weight, V_a/V_i/V_e, superclass, cell_type, ids, meta}
├── rewired_small.{pt,json} # baseline: degree-preserving random rewiring (unweighted)
└── er_small.{pt,json} # baseline: Erdős-Rényi (unweighted)
```

---

## Real data source (verified working, auth-free)

`download_connectome.py --source codex` downloads the v783 aggregate tables directly from the **public Codex GCS bucket**, **no login/token required**:

```
https://storage.googleapis.com/flywire-data/codex/data/fafb/783/
  ├── connections.csv.gz 50 MB → aggregate connection table (pre/post/neuropil/syn_count/nt_type)
  ├── classification_with_fw_and_hemibrain_types.csv.gz 1.4 MB → flow / super_class / cell_type / hemibrain_type
  └── neurons.csv.gz 1.7 MB → neuron-level nt_type (fill-in)
```

The script automatically merges `classification` + `neurons(nt)` by `root_id` into a standard `neurons.csv`.

> Data provenance: FlyWire FAFB **v783** (Dorkenwald/Schlegel et al. 2024, *Nature*), official public release by Codex.
> **Version consistency is an iron rule**: all three tables locked to v783, otherwise `root_id`s won't line up.
> Fallback method B: after `pip install caveclient pandas pyarrow`, run `SOURCE=cave bash scripts/prepare_data.sh` (token required).

---

## Real-data live run results (v783)

```
[load] neurons=139255 connections(raw)=3869878 ← whole brain: 139k neurons / 3.87M aggregate edges
[subgraph] motor backbone + CX/MB spatial seeds(7822) + tiered quota → retained 10157 neurons

walk_small: N=10157 E=81121 (+62018 excitatory / -19103 inhibitory)
  V_a=280 (afferent) / V_i=8438 (intrinsic) / V_e=1439 (efferent)
  modulatory(SER/DA/OCT) zeroed=6760 edges
validation: main graph 17/17 baselines 10/10 each → L1 acceptance passed
```

**Spatial-seed match correction record**: early "arbitrary substring" matching misclassified visual projections `LC10/LC12` (thousands), `ocellar` (containing ELL→EL), and `JO-A` (containing OA) as seeds (13724 of them); after switching to the **prefix matching + trimmed pattern set** of [`cx_mb_seed_ids.py`](cx_mb_seed_ids.py:1), this was tightened to **7822 genuine CX/MB cores** (KCg/KCab/PFN/vDelta/FS/ER/EPG/TuBu/PAM/FC...), with all counterexamples correctly excluded.

---

## Next steps

**Completed (Gate 0):**
- L1 connectome data pipeline (real v783 whole-brain data)
- All 11 module export scripts M1-M11
- golden reference generation + verify validation gate
- Fixed-point pre-study (Q8.8 weights safe / CX state needs float32)

**Remaining for Gate 0→1:**
- S8 L3 alignment audit report (against [`SpaceIntelliSim/docs/nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md))
- FPGA Verilog compiler (connectome → RTL)

**FlyGM reproduction branch (independent, start as needed):**
- The L1 output `walk_small.pt` can be fed to the FlyGM model skeleton in [`rebuild-flygm/`](../rebuild-flygm/)
