# `refer/` Reference Materials

This folder collects **reference materials** used during the reproduction of the FlyGM paper, all centered on the **FlyWire whole-brain fruit-fly connectome (Drosophila FAFB connectome)**.

> **Same-source conclusion**: The three files in this folder use the **same data source as the FlyGM paper** (*Whole-Brain Connectomic Graph Model Enables Whole-Body Locomotion Control in Fruit Fly*)-the **FlyWire FAFB v783 whole-brain connectome**-and can directly serve the **data-acquisition** and **subgraph-design** steps of the reproduction.

---

## 1. File List

| File | Topic | Type | Value for reproduction |
|---|---|---|---|
| [`gemini.md`](gemini.md) | Hands-on FlyWire data download (`fafbseg-py`) | Tutorial | **preferred download method**, includes token auth + v783 |
| [`space.md`](space.md) | Central Complex (CX) spatial navigation circuit | Neural mechanism | circuit prior for subgraph sampling (navigation-related) |
| [`space-remember.md`](space-remember.md) | Mushroom Body (MB) spatial memory mechanism | Neural mechanism | circuit prior for subgraph sampling (memory-related) |

---

## 2. Content Summary of Each File

### [`gemini.md`](gemini.md) - Hands-on FlyWire Data Download Guide

A complete tutorial on downloading and analyzing FlyWire data using the **`fafbseg-py`** library ([navis-org/fafbseg-py](https://github.com/navis-org/fafbseg-py)):

1. **Environment setup**: `pip install fafbseg -U` (WSL recommended on Windows)
2. **Token authentication**: bind a Google/FlyWire account to obtain a Secret, `flywire.set_chunkedgraph_secret(...)`
3. **Download walkthrough**:
   - Switch to the public dataset + query materialization versions (including **v783**)
   - Batch-extract neuron synaptic connections with `get_synapses(neuron_id, materialization='auto')`
   - Download 3D skeleton models with `get_skeletons`
   - Filter by brain region / cell type (combined with `flywire_annotations`)

> **Code already corrected**: typesetting glue in the original (e.g., `import pandas as pdfrom fafbseg`, comments on the same line as code) has been line-broken and normalized into code blocks, ready to copy and run.

### [`space.md`](space.md) - Central Complex (CX): the Biological Compass

Explains the neural circuit for the fruit fly's **spatial orientation recognition** (based on the FlyWire connectome):

- **Ellipsoid body EB + E-PG neurons**: a ring-shaped "biological compass" whose activity bump rotates with heading
- **ER neurons**: visual-landmark anchoring/calibration (Hebbian plasticity)
- **P-EN neurons**: path integration in the dark, dead-reckoning of turns

Includes example `fafbseg` code for retrieving E-PG neurons and their connections.

### [`space-remember.md`](space-remember.md) - Mushroom Body (MB): Writing and Recalling Spatial Memory

Explains the "store and retrieve" mechanism of the fruit fly's **spatial memory**:

- **Write**: KC (Kenyon cell) sparse coding + DAN (dopamine) applying reward/punishment → LTD changes synaptic weights
- **Read**: KC re-activation → MBON signal imbalance → projection to the fan-shaped body FB → compared with the EB compass → P-EN steering control
- Analogous to a computer's "write weights / read gating"

Includes example `fafbseg` code for retrieving MBON21 and its downstream FB connections.

---

## 3. Same-Source Relationship with the FlyGM Paper

| Dimension | FlyGM paper | `refer/` files | Same source |
|---|---|---|---|
| Connectome dataset | FlyWire FAFB **v783** | FlyWire FAFB, explicitly v783 | |
| Data-access tool | CAVEclient / Codex | `fafbseg-py` (wraps CAVEclient) | same underlying layer |
| Neurotransmitter data | EM transmitter prediction (ref [28]) | dopamine DAN, transmitter annotations | |
| Cell-type annotation | superclass / flow type | flywire_annotations (E-PG/MBON) | |
| Species / platform | Drosophila / flybody·MuJoCo | Drosophila / MuJoCo virtual fly | |

**Differences (same source, different purpose)**:
- FlyGM uses the **whole-brain connectome** as a graph controller for **whole-body locomotion control**;
- `refer/` focuses on the **neural-mechanism exposition** of **specific functional circuits** (CX navigation, MB memory).

---

## 4. Usage in Reproduction

1. **Data download** (connects to [`../rebuild-flygm/data-pipeline.md`](../rebuild-flygm/data-pipeline.md) §1.3 Method B):
   - Prefer the **`fafbseg-py`** approach from [`gemini.md`](gemini.md) (easier than raw CAVEclient), locking **v783** to align with the paper.

2. **Subgraph-sampling design** (connects to the "locomotion subgraph" of the M2-optimized version):
   - Following [`space.md`](space.md) / [`space-remember.md`](space-remember.md), **prioritize keeping navigation- and locomotion-related circuits** in the subgraph:
     - Central Complex CX: EB, FB, E-PG, P-EN, ER
     - Mushroom Body MB: KC, MBON, DAN
   - These circuits are directly related to "turning / navigation / locomotion control"; keeping them improves the scientific validity and control relevance of the subgraph.

3. **Mechanism cross-check**: the post-training neural-representation analysis (reproducing Figure 6) can be qualitatively compared with the CX compass dynamics described in `space.md` and the MB read/write mechanism in `space-remember.md`.

---

## 5. External Link Index

- fafbseg-py: https://github.com/navis-org/fafbseg-py
- fafbseg docs: https://fafbseg-py.readthedocs.io
- flywire_annotations: https://github.com/flyconnectome/flywire_annotations
- FlyGM data tutorial repo (referenced by space.md): https://github.com/sjcabs/fly_connectome_data_tutorial

---

> **Maintenance note**: `refer/` holds the external references and research notes needed for reproduction; when adding materials, please keep this README's file list and summaries in sync.
