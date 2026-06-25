# SpaceIntelliSim - Spatial Intelligence Simulation Engine

> **A digitized spatial-cognition system that is biologically aligned (Nature Align)**
>
> Building on this project's comprehensive study of the FlyWire FAFB v783 fly spatial system (see [`../FAFB783/`](../FAFB783/)), it digitally and modularly reproduces the efficient spatial-cognition mechanism by which the fly brain solves "where am I, which way am I facing, how do I get there" using only a few hundred neurons.

---

## What This Is

SpaceIntelliSim is a **strictly biologically aligned** spatial intelligence simulation engine that can serve as a **spatial-cognition plugin** for FlyGM:

- **FlyGM** handles whole-body motor control (walking/flying)
- **SpaceIntelliSim** handles spatial decisions (which way to go, how to navigate home)
- The two connect through the **Descending interface**

Core feature: **every computational module corresponds precisely to a real neural circuit in FlyWire v783**, the computation is transparent and interpretable, and the goal is to use the biological wisdom of a few hundred neurons to achieve spatial intelligence far more efficient than traditional SLAM.

---

## Document Navigation

| Document | Content |
|---|---|
| [`proposal-space-intelligence-engine.md`](proposal-space-intelligence-engine.md) | **Main proposal**: vision, 11-module architecture, biological-alignment table, roadmap |
| [`docs/nature_align_spec.md`](docs/nature_align_spec.md) | **Biological-alignment spec**: the L1/L2/L3 three-level criteria, red lines, alignment scoring |
| [`evolution-roadmap-software-to-asic.md`](evolution-roadmap-software-to-asic.md) | Full-stack evolution: software → FPGA → ASIC-V |
| [`rram-compute-in-memory-roadmap.md`](rram-compute-in-memory-roadmap.md) | The complete evolution route integrating RRAM compute-in-memory |
| [`alternative-hardware-platforms.md`](alternative-hardware-platforms.md) | Survey of hardware platforms beyond the mainline |
| [`hardware-physical-analysis.md`](hardware-physical-analysis.md) | Physical analysis: speed/power/area, neuron-scale mapping |
| [`FPGA/`](FPGA/) | FPGA neuromorphic spatial engine |

---

## The 11 Modules ↔ Biological Circuits (Quick View) - All Implemented

| Module | Biological alignment | Function | Neurons/synapses | Status |
|---|---|---|---|---|
| M1 CompassCore | E-PG ring attractor + Δ7 inhibition | Heading bump | 153 / 2545 | |
| M2 PathIntegrator | P-EN path integration | Path integration + home vector | (incl. M1) | |
| M3 LandmarkAnchor | ER→EPG real inhibition (99% GABA) | Visual anti-drift anchoring | 278 ER / 3140 | |
| M4 SkyCompass | TuBu→ER polarized light | Sky compass | 150 TuBu / 333 | |
| M5 VectorPlanner | hΔ→PFL3 | Goal-vector encoding | 190 hΔ / 251 | |
| M6 SteeringController | PFL3 sin(Δθ) | Proportional steering output | 24 PFL3 / 24 | |
| M7 SpatialMemory | KC sparse + DAN + MBON LTD | Spatial-memory learning | 120 KC + 96 MBON / 490 | |
| M8 VisualFrontend | VPN population vector coding | Visual bearing features | 745 VPN / 16244 | |
| M9 SelfMotion | PFN→hΔ cos⁴ encoding | Self-motion velocity | 437 PFN / 710+162 | |
| M10 MotorOutput | PFL3→DNa02→DN | Descending motor output | 2 DNa02 / 30 | |
| M11 StateModulator | APL / ExR / OA neuromodulation | Global gain modulation | 32 / 10865 | |

---

## Three Design Principles

1. **Nature Align** - each module maps to a real neuron/circuit in FlyWire v783
2. **Modular** - organized into pluggable modules by fly subsystem/brain region
3. **Embodied** - runs in the sensory-motor closed loop of MuJoCo+flybody

---

## How Biological Alignment Is Guaranteed

Through a three-level audit - **L1 structural alignment** (corresponds to a real cell type), **L2 connectivity alignment** (the pathway exists in v783), **L3 dynamical alignment** (reproduces experimental phenomena) - obeying 5 red lines (connections not trainable, no human grid map, no fully connected layer masquerading as a central brain, only egocentric representation, nothing without a biological counterpart). The system's total alignment must be ≥ 0.85 before release. See [`docs/nature_align_spec.md`](docs/nature_align_spec.md) for details.

---

## Development Roadmap

```
P1 Core compass (M1+M2) → heading tracking in darkness done
P2 Visual anchoring (M3+M8) → anti-drift calibration done
P3 Vector navigation (M5+M6) → goal arrival done
P4 Spatial memory (M7) → learning/revisit done
P5 Global/modulation (M4+M9+M11) → sky compass + self-motion + neuromodulation done
P6 Motor output (M10) → DNa02→DN descending network done
── Gate 0 exit ──────────────────────────────────────
   golden reference + verify 5/5 guard ready
   fixed-point prestudy (Q8.8 weights safe / CX state needs float32) done
── Gate 0→1 remaining ─────────────────────────────────────
P7 S8 L3-alignment audit report → nature_align_spec audit to be completed
P8 Embodied closed loop (MuJoCo+flybody) → 3D simulation high-cost / on-demand
P9 FPGA Verilog compiler → connectome→RTL Gate 1 stage
```

---

## Relationship to the Rest of the Project

```mermaid
flowchart LR
    FAFB["FAFB783/<br/>spatial-system research"] -->|design basis| SIS["SpaceIntelliSim<br/>spatial intelligence engine"]
    SIS -->|M1-M11 fully realized| APP["sis-pc/app/<br/>v2 runnable demo"]
    SIS -->|spatial-decision plugin| FGM["FlyGM<br/>whole-body motor control"]
    SCR["scripts/<br/>export scripts ×11"] -->|FlyWire v783 connectome| APP
    DOC["docs/<br/>fixed-point prestudy"] -->|Gate 0→1 basis| SIS
```

## Current Implementation Status (Gate 0)

| Dimension | Status |
|---|---|
| Biologically aligned modules | M1-M11 all complete (real FlyWire v783) |
| Runnable demo | [`sis-pc/app/`](../sis-pc/app/) (browser, zero dependencies) |
| golden verification gate | verify_golden 5/5, deterministically reproducible |
| Fixed-point prestudy | Q8.8 weights safe, CX state needs float32 |
| L3 alignment audit report | phenomena verified, formal report to be written |
| Gate 0→1 formal exit | depends on the S8 report being completed |

---

> **In one sentence**: SpaceIntelliSim breaks fly spatial cognition into 11 biologically aligned computational modules (M1-M11, all driven by the real FlyWire v783 connectome), with a golden-reference verification gate, is ready for the Gate 0 exit, and evolves toward FPGA/ASIC hardening.
