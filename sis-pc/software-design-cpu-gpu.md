# SpaceIntelliSim · PC Software Simulation (CPU/GPU) Design

> **Positioning**: This is the concrete software design for **Phase 0 (software simulation)** of the SpaceIntelliSim evolution roadmap, running on an ordinary PC (CPU/GPU).
>
> **Mission**: Establish a **golden reference implementation**-validate the correctness of the fruit fly's spatial cognition mechanisms and produce the comparison baseline for all subsequent FPGA/ASIC/RRAM hardware platforms.
>
> Related: [`../SpaceIntelliSim/proposal-space-intelligence-engine.md`](../SpaceIntelliSim/proposal-space-intelligence-engine.md), [`../SpaceIntelliSim/docs/nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md), [`../SpaceIntelliSim/evolution-roadmap-software-to-asic.md`](../SpaceIntelliSim/evolution-roadmap-software-to-asic.md)

---

## Implementation Status (2026-06, corresponding to git HEAD)

> This section records the **actual implemented state** for comparison with the original design below. The design describes the
> "ideal architecture" of Python + PyTorch + MuJoCo + PySide6; the **actual first runnable version chose a
> zero-dependency, browser-based JS path** to quickly validate the mechanisms and produce the golden reference. The two share the same goal (establishing a golden reference)
> but differ in tech stack. See [`docs/development-log.md`](../docs/development-log.md) for details.

### Delivered (mapped to design goals)

| Design goal | Implementation status | Carrier |
|---|---|---|
| Mechanistic correctness (11 modules) | **The three core circuits-CX compass + MB memory + PFL3 steering-made real** | [`sis-pc/app/core.js`](app/core.js) |
| Connectome loading (v783 subgraph) | L1 data pipeline + real `walk_small.pt` (N=10157/E=81121) | [`scripts/`](../scripts/) |
| W·H message passing | `ConnectomeDynamics` with real `M=W·H` ring attractor | core.js |
| Golden reference | `cx_golden.json` (CX bump + MB learning + PFL3 steering, three deterministic trajectories) | [`scripts/gen_golden_reference.js`](../scripts/gen_golden_reference.js) |
| Regression testing | `verify_golden.js` tolerance gate (self-consistency + perturbation-detection double verification) | [`scripts/verify_golden.js`](../scripts/verify_golden.js) |
| Visualization GUI | Four-panel browser GUI + neuron activation-path tracing + Codex jump-links | [`sis-pc/app/`](app/) |

### Key Differences from the Original Design

| Dimension | Original design | Actual implementation | Reason |
|---|---|---|---|
| Language/runtime | Python 3.10 | **JavaScript (zero-dependency, browser-based)** | Fast validation, easy to share, no environment setup |
| Numerical backend | NumPy(CPU) + PyTorch(GPU) | JS (core dynamics) + Python/NumPy/torch (data export) | Runs instantly in the browser |
| Embodied environment | MuJoCo + flybody | **Simplified 2D world** ([`world.js`](app/world.js)) | MuJoCo deferred to later |
| GUI | PySide6 + pyqtgraph | **HTML Canvas four-panel** | Zero dependency |
| Granularity of "making it real" | All 11 modules covered | **3 core circuits driven by real connectivity**, the rest hand-coded | Prioritize the circuits with the highest scientific value |

> **Conclusion**: The original design's "golden reference" mission **has been accomplished** (and then some-it produces not only the golden reference but also a verification gate);
> in terms of architecture choice, browser JS replaces a Python desktop app as the **lightweight, first-mover implementation** of Phase 0.
> The Python/PyTorch/MuJoCo path is retained as a "heavyweight branch" (see the next-steps plan at the end).

---

## Part One: Design Goals and Principles

### 1.1 Three Major Goals

| Goal | Description |
|---|---|
| **Mechanistic correctness** | The 11 modules faithfully reproduce fruit-fly spatial cognition (bump / path integration / vector navigation / memory) |
| **Golden reference** | Produce a standard "stimulus → response" dataset as the acceptance baseline for all hardware |
| **Hardware-friendliness** | The software structure reserves hardware-mapping paths (fixed-point, sparsity, modularity) for easy future porting |

### 1.2 Design Principles

1. **Biological alignment first**: strictly follow L1-L3 of [`nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md)
2. **CPU correctness / GPU acceleration**: the CPU runs the reference implementation (deterministic, easy to debug), the GPU runs batches / acceleration
3. **Hardware portability**: modular + explicit numeric types, paving the way for fixed-point conversion and RRAM mapping
4. **Reproducibility**: fixed random seeds, version locking, deterministic operations

---

## Part Two: Technology Stack Selection

| Layer | Choice | Rationale |
|---|---|---|
| Language | Python 3.10 | Ecosystem; consistent with FlyGM |
| Numerical core | NumPy (CPU reference) + PyTorch (GPU acceleration) | Deterministic CPU reference + GPU batching |
| Sparse operations | scipy.sparse / torch.sparse / torch_geometric scatter | The connectome is sparse |
| Connectome data | fafbseg (FlyWire v783) | Real circuits (see [`../refer/gemini.md`](../refer/gemini.md)) |
| Embodied simulation | MuJoCo + flybody | Closed-loop validation (shared with FlyGM) |
| Visualization (basic) | Matplotlib + custom animation | bump / trajectory / vector field |
| **Visualization (GUI)** | **PySide6 + pyqtgraph** | **Interactive GUI + real-time graphical neuron activation paths** (see [`gui-visualization-design.md`](gui-visualization-design.md)) |
| Testing | pytest | Unit tests + golden-reference regression |
| Configuration | YAML | Parameter management |

> **Device strategy**: Apple M2 uses MPS/CPU (reusing the FlyGM hybrid strategy), x86+NVIDIA uses CUDA. Device-agnostic code (`FLYGM_DEVICE`-style).

---

## Part Three: Software Architecture

### 3.1 Layered Architecture

```mermaid
flowchart TB
    subgraph APP["Application layer"]
        EXP["Experiment scripts<br/>(navigation tasks / evaluation)"]
        VIZ["Visualization<br/>(bump / trajectory)"]
        GOLD["Golden-reference generator"]
    end
    subgraph CORE["Core engine layer (11 modules)"]
        M1["CompassCore"]
        M2["PathIntegrator"]
        M3["LandmarkAnchor"]
        M5["VectorPlanner"]
        M6["SteeringController"]
        M7["SpatialMemory"]
        MX["M4/M8/M9/M10/M11"]
    end
    subgraph BACKEND["Compute backend layer"]
        CPU["NumPy reference impl.<br/>(deterministic)"]
        GPU["PyTorch acceleration<br/>(batch / MPS / CUDA)"]
    end
    subgraph DATA["Data and environment layer"]
        CONN["Connectome loading<br/>(v783 subgraph)"]
        ENV["MuJoCo+flybody<br/>embodied environment"]
        ALIGN["Alignment verification (L1-L3)"]
    end
    APP --> CORE --> BACKEND
    CORE --> DATA
```

### 3.2 Directory Structure

```
PC/
├── software-design-cpu-gpu.md # this file
├── spaceintellisim_sim/
│ ├── config.py # device abstraction + config loading
│ ├── backend.py # CPU(NumPy)/GPU(PyTorch) backend switching
│ ├── connectome/
│ │ ├── loader.py # v783 subgraph loading, signed W, edge_index
│ │ └── subgraph.py # CX+MB spatial-circuit extraction
│ ├── modules/ # 11 biologically-aligned modules
│ │ ├── compass_core.py # M1 ring attractor
│ │ ├── path_integrator.py # M2
│ │ ├── landmark_anchor.py # M3
│ │ ├── sky_compass.py # M4
│ │ ├── vector_planner.py # M5
│ │ ├── steering.py # M6 PFL3 sin
│ │ ├── spatial_memory.py # M7 MB
│ │ ├── visual_frontend.py # M8
│ │ ├── self_motion.py # M9
│ │ ├── motor_output.py # M10
│ │ └── state_modulator.py # M11
│ ├── engine.py # orchestration of the 11 modules + closed loop
│ ├── env/
│ │ └── flybody_wrapper.py # MuJoCo embodied interface
│ ├── align/
│ │ └── verify.py # L1-L3 alignment verification
│ └── golden/
│ └── recorder.py # golden-reference recording / replay
├── experiments/
│ ├── navigation.py # navigation task
│ └── eval.py # evaluation metrics
├── viz/
│ ├── bump_anim.py # bump dynamics visualization (basic)
│ └── trajectory.py # trajectory / vector field
├── gui/ # interactive GUI subsystem (see gui-visualization-design.md)
│ ├── main_window.py # PySide6 main window
│ ├── sim_worker.py # simulation thread (QThread)
│ ├── panels/ # 5 panels (activation graph / bump ring / embodied / heatmap / status)
│ └── render/ # force-directed layout + activation-path tracing
├── tests/
│ ├── test_modules.py # module unit tests
│ └── test_golden.py # golden-reference regression
├── configs/
│ ├── sim_cpu.yaml
│ └── sim_gpu.yaml
└── requirements.txt
```

---

## Part Four: Core Engine Design

### 4.1 Dual-Backend Abstraction (CPU reference + GPU acceleration)

```python
# backend.py - unified array interface; CPU(NumPy) is the gold standard, GPU(PyTorch) accelerates
import os

class Backend:
    """CPU=NumPy (deterministic reference), GPU=PyTorch (batch acceleration)"""
    def __init__(self, mode="cpu"):
        self.mode = mode
        if mode == "cpu":
            import numpy as xp
        else:
            import torch as xp
        self.xp = xp

    def array(self, data): ...
    def matvec(self, W, h): ... # the core W·H operation
    def to_numpy(self, x): ... # convert back to numpy for unified comparison

# The CPU backend is "the truth"; the GPU backend must match the CPU within tolerance
```

> **Design point**: **The CPU (NumPy) implementation is the golden reference**-deterministic and step-by-step debuggable; the GPU is used only for batch acceleration and must pass the "GPU result ≈ CPU result" consistency test, ensuring acceleration introduces no deviation.

### 4.2 Main Loop (Embodied Closed Loop)

```python
# engine.py
class SpaceEngine:
    def __init__(self, connectome, modules, backend):
        self.compass = CompassCore(...) # M1
        self.path = PathIntegrator(...) # M2
        self.anchor = LandmarkAnchor(...) # M3
        self.planner = VectorPlanner(...) # M5
        self.steer = SteeringController(...)# M6
        self.memory = SpatialMemory(...) # M7
        # ... M4/M8/M9/M10/M11

    def step(self, obs):
        # 1. sensory frontend
        visual = self.visual_frontend(obs) # M8
        self_motion = self.self_motion(obs) # M9
        # 2. heading update (path integration + visual anchoring)
        heading = self.path.integrate(self_motion)# M2
        correction = self.anchor.match(visual) # M3
        heading = self.compass.update(heading, correction) # M1
        # 3. memory + planning
        self.memory.write(visual, reward=obs.reward) # M7
        target = self.planner.plan(self.memory, heading) # M5
        # 4. steering output
        cmd = self.steer.compute(heading, target) # M6 sin(Δθ)
        action = self.motor_output(cmd) # M10
        return action
```

### 4.3 Software Implementation Notes for Key Modules

| Module | CPU reference impl. | GPU acceleration point | Hardware-porting reservation |
|---|---|---|---|
| **M1 CompassCore** | N-ring array + local-excitation / global-inhibition iteration | batch multi-agent | fixed-point reserved (Q8.8) |
| **M2 PathIntegrator** | angular-velocity integration + bump shift | vectorization | accumulator mapping |
| **M6 SteeringController** | np.sin(Δθ) | batching | CORDIC reserved |
| **M7 SpatialMemory** | KC sparse hashing + weight-matrix LTD | sparse matrices | RRAM crossbar reserved |
| **W·H message passing** | scipy.sparse.csr @ h | torch scatter | crossbar reserved |

> Each module carries a **hardware-mapping annotation** at the software level (e.g., `# HW: maps to RRAM crossbar`), paving the way for future porting.

---

## Part Five: The Golden-Reference Mechanism (the core deliverable of this design)

### 5.1 What the Golden Reference Is

> A frozen dataset of **standard stimulus → standard response** pairs, serving as the **sole acceptance baseline** for all subsequent hardware platforms (FPGA/ASIC/RRAM).

```python
# golden/recorder.py
class GoldenRecorder:
    def record(self, engine, stimulus_seq):
        golden = {
            "stimulus": stimulus_seq, # standard input
            "bump_trace": [], # E-PG bump evolution
            "heading": [], # heading output
            "steering": [], # PFL3 steering command
            "memory_weights": [], # MB plastic weights
            "trajectory": [], # embodied trajectory
        }
        for stim in stimulus_seq:
            out = engine.step(stim)
            golden["bump_trace"].append(engine.compass.bump.copy())
            golden["steering"].append(out.steering)
            # ...
        return golden # frozen to disk as golden_v1.npz
```

### 5.2 Uses of the Golden Reference

```
software golden_v1.npz
   ├──→ FPGA RTL simulation: feed in the stimulus, compare bump/steering (within tolerance?)
   ├──→ digital ASIC post-silicon verification: compare the same way
   └──→ RRAM-IMC: compare the same way
```

> This npz file is **the single invariant truth across all hardware platforms**-the software phase must get it right and freeze it.

---

## Part Six: Division of Labor between CPU and GPU

| Task | CPU(NumPy) | GPU(PyTorch) |
|---|---|---|
| **Golden-reference generation** | primary (deterministic) | - |
| Unit testing / debugging | primary | - |
| Single-agent real-time simulation | sufficient | optional |
| **Batch multi-agent** | slow | primary (hundreds of agents in parallel) |
| **Parameter sweep / evolution** | slow | primary |
| Large-scale subgraph (thousands of neurons) | slow | primary (sparse scatter) |

> **Principle**: the CPU guarantees "correctness," the GPU guarantees "speed." GPU results must pass CPU consistency checks.

### 6.1 GPU Acceleration Strategy

| Acceleration point | Method |
|---|---|
| W·H message passing | torch.sparse / scatter (the connectome is sparse) |
| Multi-agent batching | parallelism over the batch dimension (evaluation / evolution) |
| Ring-attractor iteration | vectorized convolution (local excitation kernel) |
| Device | CUDA(x86) / MPS(M2) / CPU fallback |

---

## Part Seven: Testing and Verification

### 7.1 Three Layers of Testing

| Layer | Test | Tool |
|---|---|---|
| **Unit** | each module behaves correctly (bump formation, sin steering curve) | pytest |
| **Integration** | the 11 modules close the loop and navigate successfully | navigation task |
| **Regression** | comparison against golden_v1 (prevents changes from breaking correctness) | test_golden.py |

### 7.2 Alignment Verification (L1-L3)

```python
# align/verify.py
def verify_alignment(engine, connectome):
    assert verify_L1(engine) # modules correspond to real cell types
    assert verify_L2(connectome) # the connection pathways exist in v783
    assert verify_L3(engine) # bump rotation / sin steering / sparse coding reproduced
```

### 7.3 Key Verification Phenomena (L3 dynamic alignment)

| Phenomenon | Verification method |
|---|---|
| Single-peak bump formation | visualize CompassCore output |
| bump rotates with steering | angular velocity → bump displacement is linear |
| sin steering curve | SteeringController output vs Δθ |
| KC sparse activation (<5%) | SpatialMemory activation-rate statistics |
| visual anchoring prevents drift | with/without LandmarkAnchor drift comparison |

---

## Part Eight: Development Milestones

| Stage | Content | Deliverable | Status (JS implementation) |
|---|---|---|---|
| **S1 Skeleton** | directories, config, dual-backend abstraction | runnable framework | JS modularization (core/world/graph/viz/app) |
| **S2 Connectome** | v783 subgraph loading, signed W | connectome data | L1 pipeline + walk_small.pt |
| **S3 Core modules** | M1/M2/M3/M6 implementation | heading + steering demo | CX(M1/M2) + PFL3(M6) made real |
| **S4 Memory + planning** | M5/M7 | navigation demo | MB(M7) made real; M5 hand-coded |
| **S5 Embodied closed loop** | MuJoCo+flybody integration | full navigation | simplified 2D world (MuJoCo pending) |
| **S6 GPU acceleration** | PyTorch batching + consistency check | accelerated version | not started (browser single-agent is sufficient) |
| **S7 Golden reference** | freeze golden_v1 | baseline dataset | cx_golden.json three trajectories + verify gate |
| **S8 Alignment audit** | L1-L3 verification report | alignment report | L3 phenomena verified; formal report missing |

> Legend: done · partial · not started. **The core mission (S7 golden reference) has been over-delivered** (with a verify gate).

---

## Part Nine: Performance Expectations (PC)

| Scenario | CPU(M2/x86) | GPU(MPS/CUDA) |
|---|---|---|
| Single-agent real-time | ~real-time (hundreds of Hz) | real-time |
| 100-agent batch | slow | ~real-time |
| Thousands-of-neurons subgraph | feasible but slow | smooth |
| Golden-reference generation | preferred (deterministic) | - |

> The PC software phase does not pursue ultimate energy efficiency / speed (that is the hardware phase's job); it pursues only **correctness and golden-reference quality**.

---

## Part Ten: One-Sentence Summary

The PC software-simulation design is the **Phase 0 implementation** of the SpaceIntelliSim evolution, and its mission is to establish a **golden reference implementation**: it adopts a dual-backend architecture of **Python + NumPy (deterministic CPU reference) + PyTorch (GPU batch acceleration)**, where **the CPU guarantees "correctness," the GPU guarantees "speed" and must pass CPU consistency checks**; the 11 biologically-aligned modules are orchestrated as a closed loop of "sensory frontend → heading update (path integration + visual anchoring) → memory & planning → sin steering output," running in the MuJoCo+flybody embodied environment; the core deliverable is the frozen **golden_v1 dataset (standard stimulus → bump/steering/memory response)**, serving as the sole acceptance baseline for all subsequent hardware platforms (FPGA / digital ASIC / analog ASIC / RRAM-IMC); the software layer already reserves hardware-mapping annotations (fixed-point, CORDIC, RRAM crossbar) and ensures mechanistic correctness through three layers of unit/integration/regression testing plus an L1-L3 alignment audit. This phase does not chase ultimate energy efficiency and speed, only **correctness and golden-reference quality**-laying an immovable truth baseline for the entire "software → FPGA → ASIC → RRAM" evolution chain.

---

## Part Eleven: Next-Steps Plan (based on implementation status)

The core mission of Phase 0 (golden reference + gate) is accomplished. The next step splits into three paths by **value/cost**:

### Deepen the "making it real" work (complete the core circuits, low cost / high value)
- **Make M3 LandmarkAnchor (ER visual anchoring) real**: ER→EPG already has real connectivity (measured ER→EPG 3579 edges); wire the visual anchoring to the real W as well, completing the "sensory input end" realism
- **Make M5 VectorPlanner (FB/hΔ vector planning) real**: the current FB target vector is hand-coded; it can be wired to the real hΔ/PFN connectivity (hΔ→PFL3 251 edges already analyzed)
- **Fixed-point pre-study**: run a Q8.8 fixed-point vs floating-point comparison on the JS dynamics (reserved in §4.3 of the design doc), paving the way for FPGA and folding it into the golden tolerance analysis

### L3 alignment audit report (fill in S8, medium cost)
- Organize the already-verified L3 phenomena (single-peak/rotating bump, sin steering, KC <5% sparsity, visual anti-drift) into a **formal alignment audit report**
- Score each item against the L1-L3 criteria of [`nature_align_spec.md`](../SpaceIntelliSim/docs/nature_align_spec.md), producing the alignment report missing from S8

### Heavyweight branch: the Python/MuJoCo path (high cost, start on demand)
- If **batch multi-agent / parameter evolution / real embodied physics** are needed, then start the Python+PyTorch+MuJoCo architecture from this document's original design
- Key: the Python implementation must **pass the same verify_golden comparison**-i.e., the Python golden must match the JS golden within tolerance, proving the two implementations are equivalent
- Integrate MuJoCo+flybody to replace the simplified 2D world, obtaining a real biomechanical closed loop

### Recommended Order
**Deepen the realism** is currently the highest-leverage-it continues the already-verified "driven by real connectivity" paradigm, and each completed module makes the golden reference more complete and credible while being immediately guarded by verify_golden. Within it, **M3 ER visual anchoring** is the best next step because the connectivity is readily available and the mechanism is clear.
