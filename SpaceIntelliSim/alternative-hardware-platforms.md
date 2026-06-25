# Beyond the Mainline: Besides FPGA → Digital ASIC → Analog ASIC, Are There Better Options?

> The mainline evolution established earlier is **FPGA → digital ASIC → analog ASIC**. This document systematically surveys **other/frontier hardware platforms beyond the mainline**, objectively assesses their fit for "the fly's bioelectric spatial logic", and answers "is there a better option?".
>
> Related: [`evolution-roadmap-software-to-asic.md`](evolution-roadmap-software-to-asic.md), [`hardware-physical-analysis.md`](hardware-physical-analysis.md)

---

## 0. Conclusion First

| Question | Answer |
|---|---|
| Is there a better option than the mainline? | **There are candidates, but each has maturity/risk costs; there is no "uniformly superior" silver bullet** |
| Most promising direction | **Memristor compute-in-memory (memristor IMC)** - an enhancement built on the mainline's "analog ASIC" |
| Most radical but most fitting biology | **Biohybrid / organoid computing** - using real neurons |
| Pragmatic recommendation | **Mainline as the backbone, memristor IMC as the upgrade path for the analog ASIC, the rest as frontier exploration** |

> Core criterion: for fly spatial logic, the best platform should best fit on four points - **① analog continuous computation, ② compute-in-memory, ③ low power, ④ able to carry the connectome topology**.

---

## Part 1: Evaluation Framework (What Counts as "Better")

| Evaluation dimension | Explanation |
|---|---|
| **Biological alignment** | Whether it can realize analog continuous dynamics and compute-in-memory |
| **Efficiency** | Whether it approaches/exceeds biological μW |
| **Area/integration** | Whether it can be made small |
| **Maturity/manufacturability** | Can it be made now, and how big is the risk |
| **Connectome fit** | Whether it can carry v783's fixed sparse topology |
| **Plasticity** | Whether it can realize Hebbian/LTD |

---

## Part 2: Candidate Analysis, One by One

### Candidate A: Memristor compute-in-memory (Memristor / RRAM In-Memory Computing) most promising

| Item | Assessment |
|---|---|
| **Principle** | Memristor conductance = synaptic weight, **the crossbar completes W·H in one step via Ohm + Kirchhoff laws** |
| **Biological alignment** | extremely high - conductance is synaptic strength, compute-in-memory, analog continuous |
| **Efficiency** | extremely high - eliminates data movement, single MAC ~fJ |
| **Area** | extremely small - one memristor = one synapse |
| **Plasticity** | native - adjustable conductance = synaptic plasticity (LTD/LTP) |
| **Connectome fit** | good - crossbar maps the weight matrix; sparsity needs handling |
| **Maturity** | medium - device variability, yield, endurance still under R&D |

> **Why most promising**: the memristor physically unifies "storage" and "computation" - **conductance is both the weight and the compute element**, which is closer to the biological synapse than the analog ASIC (which still needs discrete transistors). It is the **natural upgrade** of the analog-ASIC route, aligned to FlyGM's "synapse is weight" connectome philosophy.

> **Fit for fly spatial logic**: the bump's ring attractor, W·H weighting, and plastic memory can all map directly onto the memristor crossbar - it is the **enhancement most worth adopting** beyond the mainline.

### Candidate B: Dedicated neuromorphic chips (Loihi / SpiNNaker / TrueNorth)

| Item | Assessment |
|---|---|
| **Principle** | Digital spiking-neuron (SNN) chips, event-driven, many-core |
| **Biological alignment** | medium - spikes align to biology, but still digital and discrete |
| **Efficiency** | high - event-driven saves power, but not as much as analog |
| **Area** | medium |
| **Plasticity** | supports on-chip learning (Loihi) |
| **Connectome fit** | good - purpose-designed for neural-network topology |
| **Maturity** | high - commercial/research chips exist, **usable immediately** |

> **Pragmatic value**: Intel Loihi 2, SpiNNaker, etc. are **off-the-shelf**, usable as a **fast validation platform** beyond the mainline - faster than a custom ASIC, more power-efficient and more neuromorphically aligned than an FPGA. **Suitable as a transition/validation platform before the digital ASIC.**

### Candidate C: Biohybrid / organoid computing (Biohybrid / Organoid) - most radical

| Item | Assessment |
|---|---|
| **Principle** | Use **real living neurons** (culture/organoid) to compute, with silicon as the interface |
| **Biological alignment** | ultimate - it is biology itself, no "alignment" needed |
| **Efficiency** | biological-level (μW) |
| **Area** | biological-level |
| **Plasticity** | real biological plasticity |
| **Connectome fit** | hard - cannot precisely "wire" into the v783 topology |
| **Maturity** | extremely low - ethics, controllability, lifespan, reproducibility are all hard problems |

> **Paradox**: biohybrid is the most "biologically aligned", but **precisely cannot exactly reproduce v783's specified connectome** - real neurons grow on their own and don't follow your wiring. It suits studying "emergence", not "1:1 reproduction of a specific circuit". **There is tension with SpaceIntelliSim's precise-alignment goal.**

### Candidate D: Photonic neuromorphic computing (Photonic Computing)

| Item | Assessment |
|---|---|
| **Principle** | Use light (interference/modulation) to do matrix operations - light-speed, parallel |
| **Biological alignment** | low - light is not a bioelectric mechanism |
| **Efficiency** | high (matrix operations), but lasers/modulators have fixed overhead |
| **Area** | large - optical components are hard to shrink |
| **Maturity** | low - integrated photonics is immature |

> Photonics excels at **large-scale, high-speed matrix multiply**, but fly spatial logic is **small-scale (a few hundred neurons), low-speed, sparse, and needs plasticity** - photonics' strengths (fast, large) are exactly unused, and its weaknesses (large area, hard to make plastic) are fatal. **Not a fit for the fly scenario.**

### Candidate E: Superconducting / quantum (Superconducting / Quantum)

| Item | Assessment |
|---|---|
| **Superconducting (Josephson junctions)** | Extremely low power, extremely fast, but needs cryogenics (4K); the cooling power is enormous, unsuitable for embedded |
| **Quantum computing** | Solves superposition/entanglement-type problems, **mismatched with the fly's classical analog dynamics** |

> **Not suitable**: fly spatial logic is classical analog computation; quantum/superconducting is "using a sledgehammer to crack a nut - and the wrong nut", and the cooling requirement utterly conflicts with "embedding in a micro-robot".

### Candidate F: Carbon-nanotube / 2D-material transistors

| Item | Assessment |
|---|---|
| **Principle** | Use CNT/MoS₂ etc. to make smaller, more power-efficient transistors |
| **Value** | A **device-level enhancement of the analog ASIC** (more efficient switches), not an independent paradigm |
| **Maturity** | low - manufacturing is immature |

> Not an independent route, but **giving the analog ASIC a better "transistor material" in the future** - a long-term device upgrade, not a near-term option.

---

## Part 3: Comprehensive Comparison Matrix

| Option | Bio alignment | Efficiency | Area | Plasticity | Connectome fit | Maturity | Overall |
|---|---|---|---|---|---|---|---|
| FPGA (mainline) | | | | | | | Prototype king |
| Digital ASIC (mainline) | | | | | | | Production |
| Analog ASIC (mainline) | | | | | | | Ultimate (mainline) |
| **A Memristor IMC** | | | | | | | **best enhancement** |
| B Neuromorphic chip | | | | | | | **Off-the-shelf** |
| C Biohybrid | | | | | | | Frontier exploration |
| D Photonic | | | | | | | Not a fit |
| E Quantum/superconducting | | - | | | | | Not suitable |
| F Carbon nanotube | | | | | | | Device upgrade |

---

## Part 4: The Upgraded Recommended Route

> Incorporating the most valuable candidates gives a route **better than the pure mainline**:

```mermaid
flowchart LR
    SW["Software simulation<br/>(validation)"] --> FPGA["FPGA<br/>(structural prototype)"]
    FPGA --> NEURO["Neuromorphic chip<br/>(Loihi/SpiNNaker<br/>off-the-shelf validation)"]
    FPGA --> DASIC["Digital ASIC<br/>(production)"]
    NEURO -.accelerate validation.-> DASIC
    DASIC --> AASIC["Analog ASIC<br/>(ultimate mainline)"]
    AASIC --> MEM["Memristor compute-in-memory<br/>(ultimate enhancement)"]
    MEM -.physically unifies storage+compute.-> BIO["Approaches biology"]

    ORG["Biohybrid<br/>(parallel frontier exploration)"] -.study emergence.-> BIO
```

### 4.1 Recommended strategy

| Role | Option | Rationale |
|---|---|---|
| **Backbone mainline** | FPGA→digital ASIC→analog ASIC | Robust, controllable, progressive risk |
| **Ultimate enhancement** | Memristor compute-in-memory | Physically unifies storage + compute, best fits the connectome's "synapse is weight" |
| **Accelerated validation** | Loihi/SpiNNaker neuromorphic chips | Off-the-shelf, more power-efficient than FPGA, faster to adopt than ASIC |
| **Parallel frontier** | Biohybrid/organoid | Study emergence, not precise reproduction |
| **Long-term device** | Carbon nanotube/2D material | Give the analog ASIC a better material |

### 4.2 Why "memristor compute-in-memory" is the best enhancement, not a replacement for the mainline

> The memristor does not overturn the mainline, but is **the natural evolutionary endpoint of the analog ASIC**:
> - The analog ASIC is already "analog continuous computation"
> - The memristor further unifies "storage (weights)" and "computation" in a **single device**
> - One memristor = one synapse (conductance is weight is compute) → **more compact and more aligned to the biological synapse than the analog ASIC's discrete transistors**
> - The crossbar array computes W·H in one step via the laws of physics → extreme efficiency/area

> This perfectly echoes FlyGM's "the connectome is the architectural prior" and this project's "the connectome is the circuit" - **the memristor evolves it into 'the connectome IS the compute-in-memory array (Connectome IS the Compute-in-Memory Array)'**.

---

## Part 5: Risks and Pragmatic Recommendations

| Option | Main risk | Pragmatic recommendation |
|---|---|---|
| Memristor IMC | Device variability, endurance, yield | Track progress; keep as an analog-ASIC upgrade reserve |
| Neuromorphic chip | Ecosystem/toolchain lock-in | Use as a mid-term validation platform, don't lock in |
| Biohybrid | Ethics, controllability, lifespan | Research only, not in the product route |
| Photonic/quantum/superconducting | Not a fit | Do not invest |

> **The most pragmatic conclusion**: **the mainline (FPGA→digital ASIC→analog ASIC) remains the backbone**, because its risk is controllable and its path is clear; **memristor compute-in-memory is the "ultimate enhancement" most worth betting on**, and should be co-researched during the analog-ASIC stage; **neuromorphic chips (Loihi) can be inserted into the mainline as an off-the-shelf mid-term validation platform** to accelerate iteration.

---

## Part 6: One-Sentence Summary

Beyond the FPGA→digital ASIC→analog ASIC mainline there are indeed better candidates, but **there is no uniformly superior silver bullet** - the criterion is fit for the fly's bioelectric spatial logic (analog continuous computation, compute-in-memory, low power, ability to carry the connectome topology). Evaluating one by one: **memristor compute-in-memory (RRAM IMC) is the most promising "ultimate enhancement"**, unifying storage and computation in a single device (conductance is both synaptic weight and compute element), with the crossbar array completing W·H in one step via Ohm + Kirchhoff laws - a natural evolution of the analog ASIC that pushes "the connectome is the circuit" forward to "**the connectome IS the compute-in-memory array**"; **dedicated neuromorphic chips (Loihi/SpiNNaker) are off-the-shelf**, suitable as a fast validation platform within the mainline; **biohybrid/organoid** is the most biologically aligned yet precisely cannot reproduce v783's specified topology, so it remains frontier exploration only; **photonic, quantum, and superconducting** do not fit because the fly scenario is small-scale, low-speed, sparse, plastic classical analog computation; **carbon-nanotube/2D materials** are a long-term device upgrade giving the analog ASIC better transistors. Final recommendation: **mainline as the backbone (risk controllable), memristor compute-in-memory as the ultimate enhancement (best fits the connectome), neuromorphic chips as a mid-term validation platform, biohybrid as parallel research** - this upgraded route is better than the pure mainline.
