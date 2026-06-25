# SpaceIntelliSim Full-Stack Evolution Roadmap: From Software Simulation → FPGA → ASIC-V

> **Overarching roadmap**: take the fly spatial-cognition system step by step from "pure software validation" down to "custom silicon (ASIC-V)", with strict **Nature Align** preserved at every stage.
>
> Related documents:
> - Software layer [`proposal-space-intelligence-engine.md`](proposal-space-intelligence-engine.md)
> - Alignment spec [`docs/nature_align_spec.md`](docs/nature_align_spec.md)
> - FPGA layer [`FPGA/proposal-fpga-neuromorphic-engine.md`](FPGA/proposal-fpga-neuromorphic-engine.md)

> **About "ASIC-V"**: in this proposal, ASIC-V denotes a **custom neuromorphic chip targeted at SpaceIntelliSim (V = Versal-class / Vector / final V generation)**, comprising two sub-tracks - digital ASIC and analog/mixed-signal ASIC - and is the ultimate form of the evolution.

---

## Part 1: Overview - Three Stages, Four Platforms

```mermaid
flowchart LR
    S["Stage 0<br/>Software simulation<br/>(Python/PyTorch)"] --> F["Stage 1<br/>FPGA prototype<br/>(reconfigurable hardware)"]
    F --> FA["Stage 2<br/>FPGA production<br/>(low-power hardened)"]
    FA --> A["Stage 3<br/>ASIC-V<br/>(custom chip)"]
    A --> AM["Stage 4 (ultimate)<br/>Analog/mixed-signal ASIC<br/>(continuous dynamics)"]

    S -.algorithm validation.-> S
    F -.structural alignment.-> F
    A -.extreme efficiency.-> A
```

### 1.1 The core logic of the evolution

Every step answers the same question - **"how to make the digital implementation closer to biology"**:

| Stage | Platform | What it solves | Alignment upgrade |
|---|---|---|---|
| **0 Software simulation** | CPU/GPU + Python | Algorithm correctness, mechanism validation | L1-L3 (structure/connectivity/dynamics) |
| **1 FPGA prototype** | Reconfigurable FPGA | True parallelism, real-time closed loop | +L4 timing, +L5 power |
| **2 FPGA production** | Low-power FPGA | Size/power/volume | Hardened, mW-level |
| **3 ASIC-V (digital)** | Custom digital chip | Extreme efficiency/cost/size | μW-level, immutable |
| **4 ASIC (analog)** | Analog neuron circuits | Continuous membrane-potential dynamics | Physical-layer 1:1 |

### 1.2 Why progressive rather than going straight to ASIC

> **Iron rule: every step provides a golden reference model for the next step.**

- An ASIC tape-out costs hundreds of thousands to millions of dollars and takes months - **errors cannot be fixed**
- Software → FPGA → ASIC validation step by step, each level using the previous as a comparison baseline, **reduces risk layer by layer**
- This is the same engineering philosophy as FlyGM reproduction's "small before full, local before cloud"

---

## Part 2: Stage 0 - Software Simulation (Foundation)

> **Goal**: establish the "golden reference model", validate mechanisms, get the algorithm working, and set the alignment baseline.

### 2.1 Key-step analysis

| # | Key step | Deliverable | Why it is key |
|---|---|---|---|
| 0.1 | Connectome subgraph extraction | Signed W and η of the CX+MB spatial circuit | **The source of everything**: it determines the topology of all later hardware |
| 0.2 | Software implementation of the 11 modules | NumPy/PyTorch modules | Mechanism-correctness validation |
| 0.3 | Embodied closed loop (MuJoCo+flybody) | Navigation demo | Validate that the closed loop is feasible |
| 0.4 | L1-L3 alignment audit | Alignment report | Establish the biological-alignment baseline |
| 0.5 | **Golden reference dataset** | Standard input→output trajectory | **The comparison baseline for later FPGA/ASIC** |

### 2.2 Deep dive on the most critical step: 0.5 Golden reference dataset

```python
# Key: freeze a set of "standard stimulus → standard response" as the gold standard for all hardware verification
golden = {
    "stimulus": recorded_sensory_sequence, # standard sensory input sequence
    "bump_trace": compass_bump_over_time, # E-PG bump evolution (gold standard)
    "steering": pfl3_output_over_time, # PFL3 steering command (gold standard)
    "memory": mb_weight_evolution, # MB plastic-weight changes
}
# FPGA/ASIC implementations must reproduce golden within tolerance
```

> **Why it is key**: hardware cannot be debugged arbitrarily the way software can; it needs an **unshakeable correctness baseline**. Once the golden reference is established, the acceptance of every later hardware level becomes "does it match golden within tolerance?" - turning the vague "is it right?" into the quantifiable "by how much does it differ?".

### 2.3 Stage 0 exit criteria (Gate 0→1)

- [ ] All 11 software modules pass the L1-L3 alignment audit
- [ ] Embodied closed-loop navigation success rate meets target
- [ ] Golden reference dataset frozen
- [ ] Fixed-point prestudy: float→Q8.8 precision-loss assessment complete

---

## Part 3: Stage 1 - FPGA Prototype (Structural Embodiment)

> **Goal**: hard-wire the software mechanisms into a truly parallel circuit, validating structural alignment + real-time closed loop.

### 3.1 Key-step analysis

| # | Key step | Deliverable | Risk/difficulty |
|---|---|---|---|
| 1.1 | **Fixed-point conversion** (float→Q8.8) | Fixed-point model | Precision loss; must align with golden |
| 1.2 | Single-neuron PE design and verification | `neuron_pe.v` | Fixed-point MAC + activation LUT |
| 1.3 | **connectome→Verilog compiler** | Automatic RTL generation | Core IP, hardest |
| 1.4 | CompassCore ring array | Hardware bump | Ring-attractor stability |
| 1.5 | RTL simulation vs golden | Waveform comparison | L3 dynamical alignment |
| 1.6 | Synthesis + place-and-route (Vivado) | Bitstream | Resource/timing closure |
| 1.7 | Hardware-in-the-loop (HIL) closed loop | Physical demo | Sensor/actuator interface |

### 3.2 Deep dive on the most critical steps

#### 1.1 Fixed-point conversion - the "first life-or-death gate" of digital hardware

| Problem | Analysis | Countermeasure |
|---|---|---|
| Bump maintenance needs high-precision accumulation | The ring attractor is sensitive to quantization error; accumulated error can drift/destroy the bump | Use Q16 for the bump path, Q8.8 elsewhere |
| Saturation of inhibition (negative weights) | Fixed-point overflow causes sign errors | Saturating arithmetic + bit-width margin |
| Verification method | Compare fixed-point vs float vs golden module by module | Pass only within tolerance (e.g. angular error <1°) |

> Fixed-point conversion is **the turning point from software thinking to hardware thinking** - the "infinite precision" illusion of floating point must be broken, trading the minimum sufficient bit-width for resources, without breaking the essence of the mechanism (a bump is still a bump).

#### 1.3 connectome→Verilog compiler - the "throat tool" of the entire roadmap

```
v783 subgraph (W,η) → [compiler] → neuron-PE instances + synapse wire netlist → synthesizable Verilog
```

| Why it is the throat | Explanation |
|---|---|
| **Determines alignment automation** | Thousands of neurons / tens of thousands of synapses cannot be managed by hand; automatic generation is required |
| **Guarantor of L1/L2 alignment** | The compiler guarantees "#PE = #neurons, wire = nonzero weight", auto-auditing |
| **Cross-stage reuse** | Same compiler; just swap the backend to output FPGA RTL or ASIC RTL |

> This compiler is the **core intellectual property** of SpaceIntelliSim - it draws an equals sign between "connectome" and "circuit", and is the lifeline shared by both FPGA and ASIC.

### 3.3 Stage 1 exit criteria (Gate 1→2)

- [ ] FPGA implementation reproduces golden within tolerance (L3 dynamical alignment passes)
- [ ] L1/L2 netlist auto-audit passes (#PE, #wire 1:1)
- [ ] L4 timing alignment: neural update cycle matches the configured biological rate
- [ ] Physical closed-loop navigation demo succeeds
- [ ] Resources/power measured, confirming convergence toward a production FPGA

---

## Part 4: Stage 2 - FPGA Production (Hardened Deployment)

> **Goal**: move from a development board to a hardened FPGA product that is batchable, low-power, and small.

### 4.1 Key-step analysis

| # | Key step | Deliverable | Difficulty |
|---|---|---|---|
| 2.1 | Device downscaling (→Artix/iCE40) | Low-cost FPGA design | Resource compression, time-multiplexing |
| 2.2 | Power optimization | mW-level operation | Clock gating, voltage scaling |
| 2.3 | Custom PCB | Integrated sensors/power | Signal integrity |
| 2.4 | Hardened bitstream | OTP/Flash configuration | Tamper resistance |
| 2.5 | Production test | Yield/consistency | Batch-verification fixtures |

### 4.2 Deep dive on the most critical step: 2.1 device downscaling + time-multiplexing

> Large-scale "one physical DSP per neuron" is infeasible on small FPGAs; a balance is needed between **parallelism** and **resources**.

| Strategy | Explanation | Cost |
|---|---|---|
| Full spatial parallelism | One independent PE per neuron | Resource explosion |
| **Time-multiplexed PE** | One physical PE serves a cluster of neurons | Sacrifice some parallelism for feasibility |
| Layered hybrid | Critical circuits (CX bump) fully parallel, periphery multiplexed | **Optimal balance** |

> This step is the compromise point from "ideal 1:1" toward "engineering feasibility" - but it must be **explicitly marked as ENG-COMPROMISE** in [`docs/nature_align_spec.md`](docs/nature_align_spec.md), and the time-multiplexed result must be numerically equivalent to the fully parallel one (mechanism unchanged).

### 4.3 Stage 2 exit criteria (Gate 2→3)

- [ ] Stable operation on a low-power FPGA, reaching the mW-level power target
- [ ] Production consistency meets target
- [ ] Time-multiplexed version is numerically equivalent to the fully parallel version (no alignment regression)
- [ ] Enough operational data accumulated to confirm that investing in an ASIC is worthwhile

---

## Part 5: Stage 3 - ASIC-V (Digital Custom Chip)

> **Goal**: turn the hardened design into a custom silicon chip, achieving extreme efficiency/cost/size.

### 5.1 Key-step analysis (ASIC flow)

| # | Key step | Deliverable | Risk |
|---|---|---|---|
| 3.1 | RTL reuse and freeze | Port from FPGA RTL | Timing-model differences |
| 3.2 | **Process selection** (e.g. 28/40nm) | PDK | Cost vs performance |
| 3.3 | Logic synthesis (→standard cells) | Gate-level netlist | Timing/power closure |
| 3.4 | DFT (design for test) | Scan chains | Yield assurance |
| 3.5 | Place-and-route (P&R) | Layout | Congestion/timing |
| 3.6 | **Signoff** | DRC/LVS/STA pass | One-shot; error = re-tape-out |
| 3.7 | Tape-out | Mask set | Hundreds of thousands of dollars, months |
| 3.8 | Packaging and test | Chip samples | Yield |
| 3.9 | Post-silicon validation | vs golden | Final alignment audit |

### 5.2 Deep dive on the most critical steps

#### 3.2 Process selection - the fundamental driver of efficiency and cost

| Process | Characteristics | Suitability |
|---|---|---|
| Mature process (40/65nm) | Cheap, low-risk, sufficient | First choice for low-speed neuromorphic circuits |
| Advanced process (≤28nm) | High density, low power, expensive | When large-scale vision is included |
| **Key consideration** | Fly neural updates are only ~100-200Hz; **the high speed of advanced processes is not needed** | A mature process is enough to reach μW-level |

> **Counterintuitive insight**: the biological brain is "slow" (behavioral time scale ~ms), so ASIC-V **does not need to chase advanced nodes** - a mature, cheap process + large-scale parallelism + low clock can approach biological μW efficiency. This is utterly different from GHz-chasing CPUs.

#### 3.6 Signoff - the "irreversible life-or-death line" of the ASIC

| Check | Meaning | Failure consequence |
|---|---|---|
| DRC | Design rule check (layout legal) | Cannot be manufactured |
| LVS | Layout vs schematic consistency | Functional error |
| STA | Static timing analysis | Timing violation → chip failure |
| **Essence** | The last gate before tape-out, **after which nothing can be changed** | Error = hundreds of thousands of dollars + months redone |

> Signoff is the **singularity where risk is most concentrated** in the entire ASIC roadmap - which is exactly why the earlier software golden + FPGA validation must guard layer by layer, to minimize the uncertainty at signoff.

#### 3.9 Post-silicon validation - golden as the final arbiter

```
Chip back from tape-out → feed Stage-0 golden stimulus → compare outputs
  ├─ within tolerance → ASIC-V alignment succeeds
  └─ deviation → analyze (process variation/timing/bug) → decide whether to respin
```

> The golden reference fulfills its ultimate mission here - **passed from software all the way to silicon, becoming the single invariant truth baseline spanning all four platforms**.

### 5.3 Stage 3 exit criteria

- [ ] Post-silicon samples reproduce golden within tolerance (L1-L5 fully aligned)
- [ ] Measured power reaches μW-mW level
- [ ] Yield/reliability meets target
- [ ] Embodied closed loop succeeds end-to-end on the chip

---

## Part 6: Stage 4 (Ultimate) - Analog/Mixed-Signal ASIC

> **Goal**: use the continuous dynamics of analog circuits to reproduce neurons 1:1 at the physical level - the ultimate form of alignment.

### 6.1 Why analog is the ultimate alignment

| | Digital ASIC | **Analog ASIC** | Biological neuron |
|---|---|---|---|
| Membrane potential | Discrete value | **Continuous voltage** | Continuous voltage |
| Dynamics | Clock-step approximation | **Physical RC continuous evolution** | Continuous |
| Efficiency | μW (switching power) | **Sub-μW (subthreshold)** | μW |
| Alignment | Behavioral alignment | **Physical-dynamics alignment** | - |

### 6.2 Key-step analysis

| # | Key step | Difficulty |
|---|---|---|
| 4.1 | Subthreshold-MOS neuron circuit | Analog design is extremely hard, sensitive to mismatch |
| 4.2 | Analog synapse (conductance/current mode) | Weight precision, noise |
| 4.3 | Mixed-signal integration (analog core + digital IO) | Cross-domain interference |
| 4.4 | Mismatch calibration | Analog-device variability |
| 4.5 | Tape-out and post-silicon characterization | Analog validation is harder |

### 6.3 Deep dive on the most critical step: 4.1 subthreshold neuron circuit

> Operating MOS transistors in the subthreshold region, their current-voltage relationship is **naturally exponential**, matching the exponential dynamics of neurons exactly - this is "implementing neural computation directly with the laws of physics".

| Advantage | Challenge |
|---|---|
| Sub-μW power (approaching biology) | Extremely sensitive to process mismatch/temperature |
| Continuous real-time dynamics | Requires delicate calibration circuits |
| Physical-layer 1:1 alignment | Extremely high design/verification barrier |

> This is the founding idea of Carver Mead's neuromorphic engineering - **not using digital to simulate neurons, but letting the physical characteristics of silicon devices directly "become" neurons**. It is the physics endpoint of Nature Align.

---

## Part 7: Invariants Spanning All Four Stages

> No matter how the platform changes, the following three things **must remain invariant** - they are the lifeline of biological alignment:

| Invariant | Explanation | How it is preserved across stages |
|---|---|---|
| **① Connection topology** | The W structure of v783 | The connectome compiler generates each platform uniformly |
| **② Golden reference** | Standard stimulus → response | Frozen in software, compared throughout FPGA/ASIC |
| **③ Alignment criteria L1-L5** | Structure/connectivity/dynamics/timing/power | Audited at each stage; no pass, no release |

```mermaid
flowchart TB
    G["golden reference<br/>(frozen at Stage 0)"]
    G -.compare.-> F["FPGA"]
    G -.compare.-> A["ASIC-V"]
    G -.compare.-> M["Analog ASIC"]
    W["v783 connection topology"] --> COMP["connectome compiler"]
    COMP --> F
    COMP --> A
    COMP --> M
```

---

## Part 8: Stage Gates and Decision Tree (Stage-Gate)

```mermaid
flowchart TB
    G0{"Gate 0→1<br/>Software aligned + golden frozen?"}
    G0 -->|No| FIX0["Fix software"]
    G0 -->|Yes| P1["Stage 1 FPGA prototype"]
    P1 --> G1{"Gate 1→2<br/>FPGA reproduces golden + real-time closed loop?"}
    G1 -->|No| FIX1["Fix RTL/fixed-point"]
    G1 -->|Yes| P2["Stage 2 FPGA production"]
    P2 --> G2{"Gate 2→3<br/>Low power + production consistency + worth investing in ASIC?"}
    G2 -->|No| FIX2["Optimize / or stop at FPGA"]
    G2 -->|Yes| P3["Stage 3 ASIC-V"]
    P3 --> G3{"Gate 3→4<br/>Digital ASIC succeeds + pursue the ultimate?"}
    G3 -->|No| STAY["Mass-produce digital ASIC"]
    G3 -->|Yes| P4["Stage 4 Analog ASIC"]
```

> **Pragmatic reminder**: not every project must reach Stage 4. **For most applications, stopping at FPGA (Stages 1-2) is sufficient**; an ASIC pays off only under **high volume + extreme power/size** demands. The stage gates help rationally decide "how far to go".

---

## Part 9: Time and Cost Magnitudes (Reference)

| Stage | Duration | Cost magnitude | Team |
|---|---|---|---|
| 0 Software simulation | 2-4 months | Mostly labor | Algorithm + neuroscience |
| 1 FPGA prototype | 4-8 months | Tens of thousands (dev board) | +FPGA engineer |
| 2 FPGA production | 6-12 months | Hundreds of thousands (PCB/batch) | +hardware/test |
| 3 ASIC-V digital | 12-24 months | **Millions (tape-out)** | +IC design/DFT/package-test |
| 4 Analog ASIC | 24+ months | Several million | +analog IC experts |

> Cost/duration/risk rise **exponentially** with stage - this is precisely the economic rationale for "progressive validation, gate by gate".

---

## Part 10: One-Sentence Summary

SpaceIntelliSim's full-stack evolution is a path of **"letting the digital implementation approach biology step by step"**: **Stage 0 software simulation** establishes mechanism correctness and an unshakeable golden reference (aligning L1-L3); **Stage 1 FPGA prototype** hard-wires the mechanisms into a truly parallel circuit and introduces timing (L4) and power (L5) alignment, where **fixed-point conversion** and the **connectome→Verilog compiler** are the two throats; **Stage 2 FPGA production** achieves mW-level low-power hardening through device downscaling and time-multiplexing; **Stage 3 ASIC-V** takes the digital tape-out route, with the key being **using a mature, cheap process** (because biology is inherently "slow") and **signoff as the irreversible singularity**, with golden as the final post-silicon arbiter; **Stage 4 analog/mixed-signal ASIC** uses subthreshold MOS to let the physical characteristics of silicon devices "directly become neurons", reaching the physical-layer 1:1 alignment endpoint. The three invariants spanning all four stages - **connection topology, golden reference, and L1-L5 alignment criteria** - are guaranteed by a unified connectome compiler and the stage gates, ensuring that no matter how the platform changes, biological alignment never regresses. Its engineering philosophy is of one piece with FlyGM reproduction's "small before full, validate level by level": **cost and risk rise exponentially with each level, so one must guard layer by layer and rationally decide how far to go**.
