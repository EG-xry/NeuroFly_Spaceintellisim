# NeuroFly_Spaceintellisim

> A biologically-faithful spatial-intelligence engine driven by the real FlyWire FAFB v783 fruit-fly connectome: 11 neural modules power a zero-dependency browser demo of a virtual fly navigating to goals, with a roadmap from software to FPGA/ASIC silicon.

**Version:** `v2.0-gate0` **Last updated:** 2026-06-24 **Stage:** Gate 0 (software simulation) complete

> A project that starts from **reading a whole-brain fruit-fly connectome paper** and extends all the way to **spatial-cognition research → digital-twin engine design → a hardware evolution roadmap → a runnable embodied-intelligence demo**.
>
> Main thread: **FlyWire FAFB v783 whole-brain connectome → spatial intelligence → a biologically-aligned implementation from software to silicon.**

---

## Functionalities & Compilations

What you can actually run and build in this repo:

### 1. Runnable demo - `sis-pc/app/` (the one live demo)
A virtual fruit fly autonomously navigating a 2D world, driven by **11 biologically-aligned neural modules (M1-M11)** wired from the **real FlyWire v783 connectome**. Zero dependencies - runs directly in the browser.

```bash
cd sis-pc/app && python3 serve.py # then open http://localhost:8000
# or open the file directly (cache-busting is built in):
open sis-pc/app/index.html
```

The four-panel GUI shows, in real time: the neuron activation path, the CX bump ring, and an activation-timing heatmap. The 11 modules are: EPG compass / PEN path integration / ER visual anchoring / TuBu sky compass / hΔ vector planning / PFL3 steering / KC→MBON spatial memory / VPN visual frontend / PFN self-motion / DNa02 motor output / APL·ExR·OA neuromodulation.

### 2. Connectome data pipeline - `scripts/` (Python)
Turns the FlyWire v783 connectome into the signed-weight subgraphs the engine consumes (Phase L1).

```bash
SOURCE=codex bash scripts/prepare_data.sh # real v783: download from public Codex GCS bucket → build → validate
bash scripts/prepare_data.sh # mock synthetic data (no network / bare Python), end-to-end logic check
```

- `download_connectome.py` - fetch v783 aggregate tables (`codex` / `cave` / `mock` sources)
- `build_connectome.py` - clean → signed weight matrix W → afferent/intrinsic/efferent split → subgraph sampling → COO `edge_index`
- `validate_data.py` - L1 acceptance checks (shapes, the three node classes, signed edges, spatial-seed coverage)
- `cx_mb_seed_ids.py` - CX/MB spatial-circuit cell-type seed table (37 types)

### 3. Module data exporters - `scripts/export_*.py` (Python → JS)
Eight exporters that pull the real connectivity for each module out of `walk_small.pt` and emit compact JSON the demo loads (`sis-pc/app/*_data.js`): CX dynamics (M1-M4), MB dynamics (M7), steering (M5-M6), visual frontend (M8), self-motion (M9), motor output (M10), state modulator (M11), and the visualization graph.

### 4. Golden-reference verification - `scripts/*.js` (Node.js)
- `gen_golden_reference.js` - generate deterministic CX-bump + MB-learning + PFL3-steering golden trajectories
- `verify_golden.js` - compare the current implementation against golden, a 5/5 gate (heading / coherence / bump16 / valence / cmd)
- `fixed_point_study.js` - fixed-point pre-study: Q8.8 / Q4.12 / Q1.15 vs float64 precision, the basis for the FPGA design

### 5. Literature tooling - `space-arxiv-papers/` (Python)
- `download_arxiv.py` / `download_more.py` - fetch the spatial-cognition arXiv set
- `scan_code_data.py` - scan papers for open code/data availability

---

## Project scale

| Type | Count |
|---|---|
| Markdown documents | **35** |
| SVG diagrams | 5 |
| Runnable code (Python + JS) | 16 Python + 3 Node.js exporters/tools + the browser demo |
| Paper PDFs | 21 (1 main paper + 20 spatial-related) - gitignored, see sources below |
| Top-level modules | 7 |
| Biologically-aligned neural modules | **M1-M11, all complete** (driven by the real FlyWire v783 connectome) |

> **Note on large assets:** the raw connectome data (`data/connectome/raw/`, ~321 MB) and all PDFs are **gitignored**. Raw data is re-downloadable from the public Codex GCS bucket via `scripts/prepare_data.sh`; the arXiv PDFs are listed in [`space-arxiv-papers/README.md`](space-arxiv-papers/README.md) and the main paper in [`paper/`](paper/).

---

## Development docs

| Doc | Purpose |
|---|---|
| [`docs/MEMORY.md`](docs/MEMORY.md) | **Dev memory:** project-state snapshot, key-file index, module quick-reference (read first in a new session) |
| [`docs/development-conventions.md`](docs/development-conventions.md) | **Conventions:** the standard 7-step process for adding a module, golden management, JS class spec, commit spec |
| [`docs/development-log.md`](docs/development-log.md) | **Dev log:** full commit history with per-commit implementation detail |
| [`docs/fixed-point-prestudy.md`](docs/fixed-point-prestudy.md) | **Fixed-point pre-study:** Q8.8 precision analysis + FPGA mixed-precision scheme (the Gate 0→1 basis) |

---

## The seven modules

### 1. `paper/` - the source: the FlyGM paper
- [`paper/flygm-paper-deep-dive.md`](paper/flygm-paper-deep-dive.md) - a deep read of *Whole-Brain Connectomic Graph Model* (core idea / method / experiments / contributions)

### 2. `rebuild-flygm/` - FlyGM reproduction plans
- [`rebuild-flygm/reproduction-plan.md`](rebuild-flygm/reproduction-plan.md) - full reproduction plan (incl. Apple M2 adaptation + hybrid local/cloud-GPU strategy)
- [`rebuild-flygm/local-execution-plan-m2.md`](rebuild-flygm/local-execution-plan-m2.md) - local execution plan (Phase L1 backbone)
- [`rebuild-flygm/data-pipeline.md`](rebuild-flygm/data-pipeline.md) - data download & processing (incl. scale analysis)

### 3. `refer/` - reference material (FlyWire data access)
- [`refer/README.md`](refer/README.md) - homology notes
- [`refer/gemini.md`](refer/gemini.md) - fafbseg-py download walkthrough
- [`refer/space.md`](refer/space.md) / [`refer/space-remember.md`](refer/space-remember.md) - CX navigation / MB memory mechanisms

### 4. `FAFB783/` - connectome & spatial-cognition research (core knowledge base)
- [`FAFB783/flywire-fafb-v783-overview.md`](FAFB783/flywire-fafb-v783-overview.md) - full dataset overview
- [`FAFB783/flywire-v783-subsystems.md`](FAFB783/flywire-v783-subsystems.md) - the 9 major subsystems (with neuron counts)
- [`FAFB783/spatial-neurons-and-mechanisms.md`](FAFB783/spatial-neurons-and-mechanisms.md) - CX compass + MB memory
- [`FAFB783/unknown-space-exploration-mechanisms.md`](FAFB783/unknown-space-exploration-mechanisms.md) - cold start + active inference
- [`FAFB783/spatial-mechanisms-supplement.md`](FAFB783/spatial-mechanisms-supplement.md) - vector navigation / home vector / polarized light, etc.
- [`FAFB783/spatial-function-subsystem-distribution.md`](FAFB783/spatial-function-subsystem-distribution.md) - spatial functions across subsystems
- [`FAFB783/human-vs-fly-spatial-cognition.md`](FAFB783/human-vs-fly-spatial-cognition.md) - cross-species comparison
- 5 SVG diagrams (pipeline / dataflow / flow type / spatial circuit / unknown-space exploration)

### 5. `space-arxiv-papers/` - spatial-cognition paper set
- 20 arXiv papers (ring attractors / insect navigation / head direction / visual place recognition, etc.)
- [`space-arxiv-papers/README.md`](space-arxiv-papers/README.md) - categorized list
- [`space-arxiv-papers/code-and-data-availability.md`](space-arxiv-papers/code-and-data-availability.md) - 7 papers with open code/data

### 6. `SpaceIntelliSim/` - spatial-intelligence engine design + hardware evolution
- [`SpaceIntelliSim/README.md`](SpaceIntelliSim/README.md) - engine overview (11 biologically-aligned modules)
- [`SpaceIntelliSim/proposal-space-intelligence-engine.md`](SpaceIntelliSim/proposal-space-intelligence-engine.md) - main proposal
- [`SpaceIntelliSim/docs/nature_align_spec.md`](SpaceIntelliSim/docs/nature_align_spec.md) - biological-alignment spec (L1-L5)
- [`SpaceIntelliSim/evolution-roadmap-software-to-asic.md`](SpaceIntelliSim/evolution-roadmap-software-to-asic.md) - software → FPGA → ASIC full-stack evolution
- [`SpaceIntelliSim/FPGA/proposal-fpga-neuromorphic-engine.md`](SpaceIntelliSim/FPGA/proposal-fpga-neuromorphic-engine.md) - FPGA 1:1 reproduction proposal
- [`SpaceIntelliSim/rram-compute-in-memory-roadmap.md`](SpaceIntelliSim/rram-compute-in-memory-roadmap.md) - RRAM compute-in-memory integration
- [`SpaceIntelliSim/hardware-physical-analysis.md`](SpaceIntelliSim/hardware-physical-analysis.md) - consolidated physical analysis (speed/power, slowdown feasibility, FPGA-vs-ASIC area, neuron-scale mapping)
- [`SpaceIntelliSim/alternative-hardware-platforms.md`](SpaceIntelliSim/alternative-hardware-platforms.md) - other hardware-carrier explorations

### 7. `sis-pc/` - software implementation (runnable demo)
- [`sis-pc/software-design-cpu-gpu.md`](sis-pc/software-design-cpu-gpu.md) - CPU/GPU software scheme
- [`sis-pc/gui-visualization-design.md`](sis-pc/gui-visualization-design.md) - GUI / neuron-activation-path visualization scheme
- [`sis-pc/app/`](sis-pc/app/) - **v2 embodied spatial-intelligence system** (the live demo; M1-M11 all on the real v783 connectome)

---

## Evolution logic (one main thread)

```mermaid
flowchart TB
    P["Read the FlyGM paper<br/>(connectome as architectural prior)"] --> R["rebuild-flygm/<br/>reproduction plans"]
    P --> K["FAFB783/<br/>spatial-cognition research"]
    K --> L["20 spatial papers"]
    K --> E["SpaceIntelliSim/<br/>11-module engine design"]
    E --> H["hardware evolution<br/>FPGA→ASIC→RRAM"]
    E --> S["scripts/<br/>11-module export scripts"]
    S --> V["sis-pc/app/<br/>v2 runnable demo<br/>M1-M11 all real"]
    H -.golden reference.-> V
    V --> G["Gate 0 <br/>golden 5/5 + fixed-point pre-study"]
```

**In one line:** from "reading a paper" to "a fruit-fly spatial-intelligence demo that navigates autonomously, visualizes its neuron activation path, and is strictly biologically aligned" - with a full path planned from software to silicon (FPGA/ASIC/RRAM).

---

## Current status

| Dimension | Status |
|---|---|
| Paper understanding | deep read complete |
| Reproduction planning | full plan (incl. M2 / cloud / data) |
| Spatial-cognition research | 8 topic docs + 5 diagrams |
| Literature survey | 20 papers + openness analysis |
| Engine design | 11 biologically-aligned modules + alignment spec |
| Hardware evolution | software → FPGA → ASIC → RRAM full-stack scheme |
| **Runnable demo** | **v2 embodied system (runs in browser, M1-M11 all real)** |
| **Biologically-aligned modules** | **M1-M11 all complete (real v783 connectome)** |
| **Golden verification gate** | **verify_golden 5/5, Gate 0 exit-ready** |
| **Fixed-point pre-study** | **Q8.8 weights safe / CX state needs float32; FPGA mixed-precision scheme settled** |

> Gate 0 (software-simulation stage) complete. All 11 biologically-aligned modules (M1-M11) are driven by the real FlyWire v783 connectome, the golden reference is deterministically reproducible, and the fixed-point pre-study is done.
> **Remaining for Gate 0→1:** S8 L3 alignment-audit report → FPGA Verilog compiler.

---

## Data sources & citation

- **Connectome:** FlyWire FAFB **v783** (Dorkenwald / Schlegel et al. 2024, *Nature*), released publicly via Codex. Raw tables download from `https://storage.googleapis.com/flywire-data/codex/data/fafb/783/` (no auth required) - see [`scripts/README.md`](scripts/README.md).
- **Main paper:** the FlyGM *Whole-Brain Connectomic Graph Model* paper in [`paper/`](paper/).
- **Spatial literature:** 20 arXiv papers listed in [`space-arxiv-papers/README.md`](space-arxiv-papers/README.md).

> For the full commit history see [`docs/development-log.md`](docs/development-log.md).
