# FruitFly Project Development Memory

> This file is for quickly restoring context in the next development session. Last updated: 2026-06-24

---

## 1. Project Essence (in one sentence)

**Based on the FlyWire FAFB v783 Drosophila whole-brain connectome, implement 11 biologically-aligned spatial-cognition modules (M1-M11) that drive a virtual fly to navigate autonomously in a 2D world, with a golden-reference gate, evolving toward FPGA/ASIC hardening.**

---

## 2. Current Status (Gate 0 complete)

### Completed
- **All 11 modules M1-M11**, all driven by the real FlyWire v783 connectome
- **golden reference + verify_golden 5/5 guard**, deterministically reproducible (MD5 identical)
- **Fixed-point pre-study**: Q8.8 weights safe (error 0.000°), CX firing rates require float32, FPGA mixed-precision scheme established
- **Runnable Demo**: [`sis-pc/app/`](../sis-pc/app/), zero-dependency in the browser, `python3 serve.py` or `open index.html`
- **L1 connectome data**: v783 whole brain 139k neurons, subgraph 10,157 N / 81,121 E

### Not Completed (remaining Gate 0→1)
- **S8 L3 alignment audit report**: phenomena verified (bump/sin steering/KC sparsity/visual anti-drift), but missing the formal Markdown report against [`SpaceIntelliSim/docs/nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md)
- **FPGA implementation**: Gate 1 stage, connectome→Verilog compiler (not started)
- **S5 MuJoCo embodied closed loop**: high cost, launch on demand
- **S6 GPU parallelism**: multi-fly population simulation, not started

---

## 3. Key File Index

### Runnable Entry Points
| File | Description |
|---|---|
| `sis-pc/app/index.html` | Main Demo (open directly in a browser) |
| `sis-pc/app/serve.py` | Anti-cache development server |
| `scripts/verify_golden.js` | golden gate (`node scripts/verify_golden.js`) |
| `scripts/fixed_point_study.js` | Fixed-point pre-study (`node scripts/fixed_point_study.js`) |

### Core Code
| File | Description |
|---|---|
| `sis-pc/app/core.js` | The 11 neural classes (ConnectomeDynamics/Memory/Steering/SelfMotion/MotorOutput/StateModulator) |
| `sis-pc/app/app.js` | Main control: closed-loop orchestration of the 11 modules |
| `sis-pc/app/world.js` | 2D embodied world |
| `sis-pc/app/graph.js` | Neuron activation path graph |
| `sis-pc/app/viz.js` | Visualization (CX compass / heatmap) |

### Connectome Data Files (sis-pc/app/)
| File | Content |
|---|---|
| `cx_dynamics_data.js` | M1-M4: CX 153 + ER 278 + TuBu 150 |
| `mb_dynamics_data.js` | M7: KC 120 + MBON 96 |
| `steering_dynamics_data.js` | M5-M6: hΔ 190 + PFL3 24 |
| `visual_frontend_data.js` | M8: VPN 745 |
| `self_motion_data.js` | M9: PFN 437 |
| `motor_output_data.js` | M10: DNa02 2 + DN 30 |
| `state_modulator_data.js` | M11: APL/ExR/OA 32 |
| `connectome_viz_data.js` | Visualization graph, 88 neurons |

### Design Documents
| File | Description |
|---|---|
| `SpaceIntelliSim/evolution-roadmap-software-to-asic.md` | Complete Gate 0→1→2→3 roadmap |
| `SpaceIntelliSim/docs/nature_align_spec.md` | L1-L3 biological-alignment spec (the reference standard for the S8 report) |
| `sis-pc/software-design-cpu-gpu.md` | Milestones S1-S8 |
| `docs/fixed-point-prestudy.md` | FPGA precision analysis + mixed-precision scheme |
| `docs/development-log.md` | Complete commit history |

---

## 4. The 11 Modules at a Glance

| # | Module | Neurons | Synapses | Data file | core.js class |
|---|---|---|---|---|---|
| M1 | CompassCore (EPG) | 153 CX | 2545 | cx_dynamics_data | ConnectomeDynamics |
| M2 | PathIntegrator (PEN) | (incl. M1) | - | cx_dynamics_data | ConnectomeDynamics |
| M3 | LandmarkAnchor (ER) | 278 ER | 3140 | cx_dynamics_data | ConnectomeDynamics |
| M4 | SkyCompass (TuBu) | 150 TuBu | 333 | cx_dynamics_data | ConnectomeDynamics |
| M5 | VectorPlanner (hΔ) | 190 hΔ | 251 | steering_dynamics_data | ConnectomeSteering |
| M6 | SteeringController (PFL3) | 24 PFL3 | 24 | steering_dynamics_data | ConnectomeSteering |
| M7 | SpatialMemory (KC/MBON) | 120+96 | 490 | mb_dynamics_data | ConnectomeMemory |
| M8 | VisualFrontend (VPN) | 745 VPN | 16244 | visual_frontend_data | ConnectomeDynamics |
| M9 | SelfMotion (PFN) | 437 PFN | 710+162 | self_motion_data | ConnectomeSelfMotion |
| M10 | MotorOutput (DNa02) | 2+30 | 30 | motor_output_data | ConnectomeMotorOutput |
| M11 | StateModulator (APL/ExR/OA) | 32 | 10865 | state_modulator_data | ConnectomeStateModulator |

---

## 5. Directory Structure (top level)

```
FruitFly/
├── README.md ← root-directory navigation
├── docs/ ← development log + fixed-point pre-study report + this file
├── data/ ← connectome data (.gitignore excludes raw/ and golden/)
├── scripts/ ← L1 data pipeline + 11 export scripts + golden tools
├── sis-pc/
│ ├── app/ ← the only runnable Demo (M1-M11 all real)
│ └── software-design-cpu-gpu.md
├── SpaceIntelliSim/ ← engine design + hardware evolution roadmap
├── FAFB783/ ← connectome knowledge base (8 documents + 5 SVGs)
├── rebuild-flygm/ ← FlyGM paper reproduction plan (independent branch)
├── space-arxiv-papers/ ← 20 related papers
├── paper/ ← FlyGM main paper + deep dive
└── refer/ ← FlyWire data-acquisition reference
```

---

## 6. Development Conventions

### Standard Steps for Adding a Module
1. `scripts/export_xxx.py` → generate `sis-pc/app/xxx_data.js` (`window.XXX`)
2. `sis-pc/app/core.js` → add a `ConnectomeXxx` class
3. `sis-pc/app/app.js` → integrate into the tick loop
4. `sis-pc/app/index.html` → add `<script src="xxx_data.js">` + status line
5. `node --check sis-pc/app/core.js` → syntax check
6. `node scripts/verify_golden.js` → confirm 5/5 passes
7. `git commit`
8. `docs/development-log.md` → add a new HEAD entry

### golden Gate
```bash
node scripts/gen_golden_reference.js # freeze (re-run only after major dynamics changes)
node scripts/verify_golden.js # verify after every change
```
Tolerances: heading 1° / coherence 0.02 / bump16 0.05 / valence 0.02 / steer_cmd 0.02

### How to Run the Export Scripts
```bash
.venv/bin/python scripts/export_xxx.py # requires .venv (torch/numpy/scipy)
```

---

## 7. Recommended Entry Point for the Next Session

**Highest priority (the last remaining Gate 0→1 item):**

**S8 L3 alignment audit report** (`docs/l3-alignment-audit.md`)
- Against the L1/L2/L3 criteria in [`SpaceIntelliSim/docs/nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md)
- Need to verify and record: bump formation and rotation (M1/M2), sin(Δθ) steering (M6), KC <5% sparsity (M7), visual anti-drift (M3)
- Deliverable: a formal Markdown report (with quantitative data citing golden trajectories)

---

## 8. git History (most recent 10)

```
6182cb7 docs: tidy up all READMEs - fix rebuild→rebuild-flygm broken links, complete the script table, update M1-M11 implementation status
fbd952b docs: update the rebuild/ link in README → rebuild-flygm/
39adcae chore: rename rebuild/ → rebuild-flygm/ (clearly identify the FlyGM reproduction branch)
3418107 chore: delete sis-pc/mvp/ (functionality fully superseded by v2) + update README references
613cdbb feat: complete the fixed-point pre-study report, including quantization method, test results, and FPGA design recommendations
c945389 feat: add the fixed-point pre-study script, comparing Q8.8/Q4.12/Q1.15 fixed-point arithmetic against float64 precision
9b6981a docs: update README × 2 - M1-M11 all complete, file structure/module table/evolution direction synced
0278a4f feat: M11 StateModulator neuromodulatory state-modulation network (APL/ExR/OA real v783)
5c953ec feat: M10 MotorOutput DNa02 descending motor-output network (PFL3→DNa02→DN downstream 30 edges)
839bf16 feat: M9 SelfMotion PFN self-motion velocity-encoding layer (real PFN→hΔ 710 edges)
```
