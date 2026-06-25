# Complete Evolution Roadmap Integrating RRAM Compute-in-Memory

> Formally folds **memristor compute-in-memory (RRAM In-Memory Computing, RRAM-IMC)** into the mainline evolution, forming a unified, complete technical route spanning "software → FPGA → digital ASIC → analog ASIC → RRAM-IMC".
>
> Consolidated from: [`evolution-roadmap-software-to-asic.md`](evolution-roadmap-software-to-asic.md), [`alternative-hardware-platforms.md`](alternative-hardware-platforms.md), [`hardware-physical-analysis.md`](hardware-physical-analysis.md)

---

## Part 1: Why Set RRAM-IMC as the Evolution Endpoint

### 1.1 The "perfect match" between RRAM-IMC and the connectome

| Connectome property | RRAM-IMC counterpart | Fit |
|---|---|---|
| Synapse = fixed weight | Memristor conductance = weight | one-to-one |
| W·H weighted sum | crossbar computes in one step via Ohm + Kirchhoff laws | done physically |
| Synaptic plasticity (LTD/LTP) | Conductance is programmably changeable | natively supported |
| Sparse fixed topology | crossbar mapping + sparse pruning | good |
| Compute-in-memory (synapse is storage and compute) | A single RRAM device unifies storage and compute | essentially identical |

> **Core**: FlyGM says "the connectome is the architectural prior", this project says "the connectome is the circuit", and RRAM-IMC evolves it to the final form - **"the connectome IS the compute-in-memory array (Connectome IS the Compute-in-Memory Array)"**. One RRAM crossbar is a "powered-up connectome".

### 1.2 RRAM-IMC solves the fundamental bottlenecks of the mainline

| Mainline bottleneck | How RRAM-IMC solves it |
|---|---|
| Digital ASIC: von Neumann data-movement energy | Compute-in-memory; weights stay put, compute in place |
| Analog ASIC: discrete transistors still occupy area | One device = one synapse; area approaches biology |
| MAC-unit energy | The crossbar performs MAC for free via the laws of physics |

---

## Part 2: The Complete Evolution Route After Integration

```mermaid
flowchart LR
    SW["①Software simulation<br/>golden reference"] --> FPGA["②FPGA<br/>structural prototype"]
    FPGA --> DASIC["③Digital ASIC<br/>production"]
    DASIC --> AASIC["④Analog ASIC<br/>continuous dynamics"]
    AASIC --> RRAM["⑤RRAM-IMC<br/>compute-in-memory ultimate"]

    FPGA -.insert.-> HYBRID["②.5 Digital+RRAM hybrid<br/>(FPGA + RRAM array validation)"]
    HYBRID --> DRRAM["③.5 Digital ASIC+RRAM<br/>(weights stored in RRAM)"]
    DRRAM --> RRAM

    RRAM -.approaches.-> BIO["Biology μW / sub-mm²"]
```

### Key insight: RRAM is not "introduced only at the end" but an **enhancement woven through the back half**

> RRAM can be **incrementally integrated** - first validate an RRAM array attached alongside the FPGA, then use RRAM to store weights in the digital ASIC, and finally evolve into pure RRAM-IMC. **There is no need to wait until the endpoint to use RRAM.**

---

## Part 3: The Four Stages of Integration (Progressive RRAM Introduction)

### Stage R0: FPGA + RRAM co-validation (early introduction)

| Item | Content |
|---|---|
| **Approach** | FPGA runs the control logic + an external RRAM test array stores connectome weights |
| **Purpose** | Validate whether RRAM can correctly carry v783's signed weights and perform W·H |
| **Key** | Quantify RRAM conductance precision vs the golden reference |
| **Risk** | RRAM device variability is exposed early and addressed early |

> Introduce RRAM validation early to avoid discovering device problems only at the endpoint. Reuse the FPGA's flexibility as a "sparring partner" for RRAM.

### Stage R1: Digital ASIC + RRAM weight storage (hybrid)

| Item | Content |
|---|---|
| **Approach** | Digital neuron PE + RRAM weight storage (near-memory computing) |
| **Benefit** | Eliminate weight-movement energy while retaining the maturity and controllability of digital |
| **Alignment** | L1-L5 + compute-in-memory dividend |
| **Positioning** | The balance point of risk and benefit, **production-feasible** |

### Stage R2: Analog + RRAM crossbar (compute-in-memory core)

| Item | Content |
|---|---|
| **Approach** | RRAM crossbar does W·H (analog current sum) + analog neuron circuits |
| **Benefit** | True compute-in-memory; area/efficiency approach biology |
| **Key technology** | crossbar arrays, ADC/DAC interfaces, peripheral circuits |

### Stage R3: Full RRAM-IMC (ultimate)

| Item | Content |
|---|---|
| **Approach** | Map the entire spatial circuit onto an RRAM crossbar array; storage and compute fully unified |
| **Benefit** | μW-level, sub-mm², synapse-level plasticity, connectome IS the array |
| **Alignment** | Physical-level 1:1 (conductance is synapse) |

---

## Part 4: How an RRAM Crossbar Implements Fly Spatial Logic

### 4.1 W·H weighted sum (core operation)

```
RRAM crossbar array:
  row = presynaptic neuron state H (voltage input)
  column = postsynaptic neuron (current output)
  crosspoint = memristor, conductance G = weight W

  Ohm's law: each crosspoint current I = V(row) × G(memristor)
  Kirchhoff: total current per column = Σ V·G = W·H ← done in one step!
```

> **One crossbar read = one complete W·H**, with no multiply-accumulators and no data movement - this is the magic of RRAM-IMC, perfectly implementing the connectome's message passing `M = W·H`.

### 4.2 Implementing signed weights (excitation/inhibition)

| Challenge | Memristor conductance can only be positive |
|---|---|
| Countermeasure | **Differential pair**: use two memristors G⁺, G⁻, net weight = G⁺ − G⁻ |
| Alignment | Excitation (ACh+) → G⁺; inhibition (GABA−) → G⁻, aligned to the signs in FlyGM Equation 1 |

### 4.3 RRAM mapping of each spatial module

| Module | RRAM implementation |
|---|---|
| **CompassCore (E-PG ring)** | Ring connection weights stored in the crossbar; bump maintained by analog dynamics |
| **PathIntegrator (P-EN)** | Asymmetric weights stored in the crossbar; current pushes the bump |
| **VectorPlanner (hΔ)** | Vector-accumulation weights |
| **SteeringController (PFL3)** | Angle difference → current; peripheral analog circuit computes sin |
| **SpatialMemory (MB)** | **KC-MBON weights stored directly in RRAM, LTD = conductance decrease** (the most natural mapping!) |

> **MB spatial memory is RRAM's killer application**: biological LTD (synaptic weakening) = RRAM conductance decrease, and **RRAM's programmable conductance is essentially the physical implementation of synaptic plasticity**.

---

## Part 5: Full-Dimension Comparison After Integration

| Dimension | Digital ASIC | Analog ASIC | **RRAM-IMC** | Biology |
|---|---|---|---|---|
| Compute paradigm | Digital | Analog | **Analog + compute-in-memory** | Analog |
| W·H implementation | MAC unit | Current sum | **crossbar laws of physics** | Synaptic current |
| Data movement | Yes | Little | **None (compute-in-memory)** | None |
| Efficiency (vs biology) | ~10³× | ~10-100× | **~1-10×** | 1× |
| Area (vs biology) | ~10-100× | ~1-10× | **~1-5×** | 1× |
| Plasticity | RAM value change | Floating gate | **Conductance programming (native)** | Synapse |
| Maturity | | | in R&D | - |

> RRAM-IMC is the **closest to biology** along the three dimensions of efficiency, area, and plasticity, at the cost of maturity still being under R&D.

---

## Part 6: Key Challenges and Countermeasures for RRAM Integration

| Challenge | Explanation | Countermeasure |
|---|---|---|
| **Device variability** | Each memristor's conductance has a deviation | Write-verify, differential pair, fault-tolerant training |
| **Limited conductance precision** | Multi-bit conductance is hard to set precisely | The fly can use low-precision weights (aligned to FlyGM working even unweighted) |
| **Endurance/retention** | Repeated programming degrades | Fixed connections rarely programmed; only plastic synapses (MB) written frequently |
| **ADC/DAC overhead** | crossbar output needs conversion | Low-precision ADC, compute as much as possible in the analog domain |
| **Sparsity mapping** | The connectome is sparse; a full crossbar wastes area | Tiled/sparse crossbar, topology-aware mapping |
| **Signed weights** | Conductance is positive only | Differential pair G⁺−G⁻ |

> **The fault-tolerance advantage of the fly scenario**: the FlyGM paper has shown that **the connectome works even when unweighted** - meaning RRAM's **low-precision/variability problems are relatively forgiving for fly spatial logic**, a favorable condition for RRAM deployment.

---

## Part 7: Recommended Roadmap After Integration

| Stage | Platform | RRAM role | Milestone |
|---|---|---|---|
| **P1** | Software | None | golden reference |
| **P2** | FPGA | None | Structural prototype |
| **P2.5** | FPGA+RRAM | **Co-validation** (external array) | RRAM weight-carrying validated |
| **P3** | Digital ASIC | **Store weights** (near-memory) | Eliminate movement energy |
| **P4** | Analog ASIC+RRAM | **crossbar does W·H** | Compute-in-memory core |
| **P5** | Full RRAM-IMC | **Storage and compute fully unified** | μW / sub-mm² / synaptic plasticity |

### Decision recommendations

> - **The mainline backbone is unchanged** (software→FPGA→digital ASIC→analog ASIC), keeping risk controllable
> - **Introduce RRAM co-validation early from P2.5**, to avoid surprises at the endpoint
> - **Prioritize RRAM-izing MB spatial memory** (most natural plasticity mapping)
> - **Pragmatic fault tolerance**: exploit the fly's "works even unweighted" property to tolerate RRAM variability

---

## Part 8: One-Sentence Summary

Folding memristor compute-in-memory (RRAM-IMC) into the mainline yields an upgraded complete evolution route **software→FPGA→digital ASIC→analog ASIC→RRAM-IMC**, where RRAM **need not wait until the endpoint but is integrated progressively**: from P2.5's FPGA-attached RRAM co-validation, to P3's digital ASIC using RRAM to store weights and eliminate movement, to P4's analog+RRAM crossbar for compute-in-memory, and finally P5's full RRAM-IMC. Its core magic lies in the fact that an **RRAM crossbar completes W·H in one step via Ohm's law + Kirchhoff's law** (row = H voltage, column = current output, crosspoint conductance = weight), with no multiply-accumulators and no data movement, perfectly implementing the connectome's message passing; signed weights are aligned to excitation/inhibition via a **differential pair G⁺−G⁻**; and **MB spatial memory is the killer application** - biological LTD (synaptic weakening) = RRAM conductance decrease, and programmable conductance is essentially the physical implementation of synaptic plasticity. RRAM-IMC is the closest to biology along the three dimensions of efficiency (~1-10× biology), area (~1-5× biology), and plasticity (conductance programming is native), pushing "the connectome is the circuit" forward to "**the connectome IS the compute-in-memory array**" - a powered-up RRAM crossbar is a living connectome. Combined with FlyGM's proven "works even unweighted" fault-tolerance property, RRAM's device variability is relatively forgiving for fly spatial logic, making this integrated route both closest to biology and realistically deployable.
