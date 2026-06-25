# SpaceIntelliSim · FPGA Neuromorphic Spatial Engine - Detailed Proposal

> **Core question**: can an **FPGA directly 1:1 reproduce** the fly spatial circuit that SpaceIntelliSim aligns to, while maintaining strict **Nature Align**?
>
> **Conclusion up front**: **Not only is it possible, but the FPGA is so far the hardware platform most suited to "1:1 biological alignment".** The reason is that the FPGA's three traits - **spatial parallelism, hard-wiring, deterministic timing** - naturally match the essence of the connectome ("fixed topology, massive parallelism, real-time closed loop"), far closer to biology than the von Neumann architecture of CPU/GPU.
>
> Parent proposals: [`../proposal-space-intelligence-engine.md`](../proposal-space-intelligence-engine.md), [`../docs/nature_align_spec.md`](../docs/nature_align_spec.md)

---

## Part 1: Why an FPGA Is Suited to 1:1 Reproduction (Feasibility Argument)

### 1.1 The essential difference between software simulation and FPGA

| Dimension | CPU/GPU software simulation | **FPGA hard-wired** | Biology (fly brain) |
|---|---|---|---|
| Neuron parallelism | Time-multiplexed (serial "pseudo-parallelism") | **One physical circuit per neuron, true parallelism** | Each neuron truly parallel |
| Connection topology | Matrix in memory (von Neumann bottleneck) | **Wires connect directly (= synapses)** | Physical synapses |
| Timing | Non-deterministic (OS scheduling, cache) | **Deterministic clock cycles** | Continuous real-time |
| Power | Tens-hundreds of W | **mW-W level** | μW level |
| Alignment | Algorithmic alignment | **Structural + timing alignment** | - |

> **Core insight**: on an FPGA, **a wire is a synapse, and a logic unit is a neuron**. The connectome's "wiring diagram" can be **literally "routed" onto silicon** - this is the ultimate form of 1:1 biological alignment. The FlyGM paper says "the connectome is a visible physical ring"; the FPGA turns this ring into a **genuine physical circuit**.

### 1.2 Three pillars of feasibility

1. **Spatial-parallelism match**: the fly spatial core has only a few hundred neurons (CX ~3000, the key spatial circuits a few hundred); the FPGA can fully accommodate them, giving each neuron an independent hardware unit → **true neuron-level parallelism**.
2. **Topology can be hard-wired**: FlyWire v783's connection matrix W can be synthesized directly into FPGA routing; signed weights (excitation/inhibition) map to add/subtract operations → **connection = physical wire**.
3. **Real-time closed loop**: the FPGA's deterministic low latency (μs level) is naturally suited to the sensory-motor closed loop, able to directly drive a robot/drone with no PC in the loop.

### 1.3 Existing precedents (corroborating feasibility)

- In [`../../space-arxiv-papers/`](../../space-arxiv-papers/), **[2003.01087](https://arxiv.org/abs/2003.01087)** has already implemented insect-brain computational circuits with III-V nanowires
- Neuromorphic chips (Intel Loihi, SpiNNaker) have already proven hardware neural circuits feasible
- The central-complex navigation circuit already has FPGA/robot-implementation research precedents (CX-based navigation)

---

## Part 2: The "Alignment Levels" of 1:1 Reproduction (Nature Align on Silicon)

The software version's L1/L2/L3 alignment is upgraded on the FPGA to **stronger hardware alignment**:

| Alignment level | Software version | **FPGA hardware version (stronger)** |
|---|---|---|
| **L1 Structural alignment** | Module corresponds to a cell type | **Each neuron = one independent hardware unit (PE)**, count 1:1 |
| **L2 Connectivity alignment** | Pathway exists in v783 | **Each synapse = one physical wire**, weight = a constant synthesized into the circuit |
| **L3 Dynamical alignment** | Reproduces experimental phenomena | **Cycle-by-cycle membrane-potential dynamics**, timing aligned to biology |
| **L4 Timing alignment (new)** | - | **Hardware clock tick aligned to neuron update rate** (a new dimension of biological alignment) |
| **L5 Power alignment (new)** | - | **Approaching biological μW-level efficiency** (FPGA power is quantifiable) |

> The FPGA introduces **L4 timing alignment** and **L5 power alignment**, which software cannot - these are the key increment by which "1:1 reproduction" exceeds software simulation.

---

## Part 3: Hardware Architecture Design

### 3.1 Overall architecture

```mermaid
flowchart TB
    subgraph SENSORS["Sensor interface (MIPI/SPI/ADC)"]
        CAM["Stereo cameras<br/>(Optic input)"]
        IMU["IMU/gyroscope<br/>(self-motion/halteres)"]
        POL["Polarized-light sensor<br/>(DRA/SkyCompass)"]
    end

    subgraph FPGA["FPGA neuromorphic core"]
        direction TB
        VF["VisualFrontend array<br/>(optic flow/landmark, parallel pixel circuits)"]
        subgraph CX["CX hard-wired circuit"]
            EPG["E-PG ring (16-PE ring array)"]
            PEN["P-EN (path-integration circuit)"]
            ER["ER (Hebbian anchoring RAM)"]
            FB["hΔ (vector accumulator)"]
            PFL["PFL3 (CORDIC sin steering)"]
        end
        MB["MB sparse memory<br/>(KC hash + plastic RAM)"]
    end

    subgraph ACTUATOR["Actuator interface (PWM/bus)"]
        MOT["Motor/servo<br/>(Descending→Motor)"]
    end

    CAM --> VF --> ER --> EPG
    IMU --> PEN --> EPG
    POL --> EPG
    VF --> MB --> FB
    EPG --> PFL
    FB --> PFL --> MOT
    MOT -.physical closed loop.-> SENSORS
```

### 3.2 Neuron processing element (PE) design

Each neuron = one **PE (Processing Element)**, hardware-aligned to FlyGM's neuron model:

```verilog
// Nature Align: single-neuron PE (corresponds to FlyGM's H[v] update)
// M_t = W·H_t ; H_{t+1}[v] = f(M_t[v], η_v)
module neuron_pe #(
    parameter N_IN = 8, // number of presynaptic inputs
    parameter signed [15:0] ETA = 0 // intrinsic descriptor η_v (aligned to FlyGM)
)(
    input wire clk, rst,
    input wire signed [15:0] h_in [0:N_IN-1], // presynaptic states
    input wire signed [15:0] w [0:N_IN-1], // signed weights (excitatory+/inhibitory-)
    output reg signed [15:0] h_out
);
    integer i;
    reg signed [31:0] acc;
    always @(posedge clk) begin
        if (rst) h_out <= 0;
        else begin
            acc = 0;
            for (i=0;i<N_IN;i=i+1)
                acc = acc + h_in[i]*w[i]; // M = W·H (fixed-point MAC)
            // f_ψ: nonlinearity conditioned on η (LUT-approximated tanh/ReLU)
            h_out <= activation(acc[23:8] + ETA);
        end
    end
endmodule
```

**Key design points**:
- **Fixed-point arithmetic** (e.g. Q8.8) instead of floating point → saves resources, deterministic
- **Signed weights**: excitation = positive multiply-add, inhibition = negative multiply-add, hardware-aligned to neurotransmitter polarity (FlyGM Equation 1)
- **η_v as a synthesized constant**: each PE is burned in with its own intrinsic descriptor (aligned to FlyGM's trainable η, preloaded and hardened on the FPGA)

### 3.3 Hardware-implementation highlights of each module

| Module | FPGA implementation | Resource estimate |
|---|---|---|
| **M1 CompassCore** | 16-PE **ring systolic array**, adjacent PEs physically connected (local excitation) + global inhibition line (Δ7) | ~16 PE + inhibition bus |
| **M2 PathIntegrator** | Angular-velocity integrator (accumulator) + asymmetric shift logic to push the bump | A few DSPs |
| **M3 LandmarkAnchor** | Hebbian weights stored in **on-chip BRAM**, writable at runtime (the only "plastic" part) | BRAM + comparator |
| **M4 SkyCompass** | Polarized-light ADC → angle LUT → injected into EPG | LUT |
| **M5 VectorPlanner** | 2D vector accumulator (home vector), fixed-point | DSP |
| **M6 SteeringController** | **CORDIC IP core** computes sin(Δθ), aligned to PFL3 | 1 CORDIC |
| **M7 SpatialMemory** | KC sparse hash (LFSR/comparator) + plastic-weight BRAM (LTD = subtraction) | BRAM |
| **M8 VisualFrontend** | **Parallel pixel array** for optic flow (Reichardt detector, aligned to optic) | Many LUT/DSP |
| **M9 SelfMotionSensor** | IMU/encoder → SPI/I²C interface + angular-velocity/speed registers | A few LUT |
| **M10 MotorOutput** | Steering command → PWM generator | A few |
| **M11 StateModulator** | Global gain register (hunger/circadian), broadcast bus modulates PE gain | A few LUT + bus |

### 3.4 Clock and timing (L4 alignment)

- **Neuron-update clock**: set to align with the fly neuron update rate (e.g. the biological ~100-200 Hz behavioral time scale, can use a slow clock domain)
- **Multiple clock domains**: high-speed visual frontend (pixel clock) + slow CX core (neural clock) + I/O clock
- **Deterministic pipeline**: each neural update cycle has a fixed clock count, timing is predictable and alignable

---

## Part 4: Connectome → FPGA Synthesis Flow (Key Toolchain)

> How do we "compile" FlyWire v783's connection matrix into an FPGA circuit?

```mermaid
flowchart LR
    A["FlyWire v783<br/>connectivity table + transmitter"] --> B["Extract spatial subgraph<br/>(CX+MB circuit)"]
    B --> C["Signed weight matrix W<br/>(excitatory+/inhibitory-)"]
    C --> D["RTL generator<br/>(Python→Verilog)"]
    D --> E["Neuron-PE instantiation<br/>+ synapse routing"]
    E --> F["Synthesis<br/>(Vivado/Quartus)"]
    F --> G["Place-and-route<br/>P&R"]
    G --> H["Bitstream<br/>flashed to FPGA"]
    H --> I["Hardware-in-the-loop validation"]
```

### 4.1 Automatic RTL generation (core innovation)

Write a **connectome-to-RTL compiler**: input the v783 subgraph, automatically generate Verilog:

```python
# Conceptual: connectome→Verilog compiler
def connectome_to_verilog(W, eta, neuron_types):
    """W: signed weight matrix; eta: intrinsic descriptors; output Verilog netlist"""
    for v in neurons:
        # instantiate one PE per neuron
        emit_neuron_pe(id=v, eta=eta[v],
                       inputs=presynaptic(W, v),
                       weights=W[v, presynaptic(W,v)])
    # synapse = wire connection between modules
    for (u, v), w in nonzero(W):
        emit_wire(src=u, dst=v, weight=w)
```

> This converts the "build signed W" output of [`../../rebuild-flygm/data-pipeline.md`](../../rebuild-flygm/data-pipeline.md) directly into a hardware netlist - **the connectome literally becomes a circuit**.

### 4.2 1:1 vs resource-constraint trade-off

| Scope | Neuron count | FPGA choice | Feasibility |
|---|---|---|---|
| **Spatial core subgraph** (CX+MB key circuits) | Hundreds-thousands | Mid-range FPGA (Artix-7/Zynq) | fully 1:1 |
| **Full CX + MB** | ~5,000-8,000 | High-end FPGA (UltraScale+/Versal) | 1:1 feasible |
| **Including full Optic vision** (>77k) | ~140k | Multi-FPGA cascade / ASIC | vision needs downsampling or multiple chips |

> **Pragmatic route**: **hard-wire the spatial core (CX+MB) 1:1** (this is the essence of navigation), and use a parallel but simplified circuit for the visual frontend (Optic is too large; downsample to align).

---

## Part 5: Hardware Platform Selection

| Platform | Characteristics | Suitable stage |
|---|---|---|
| **Zynq-7000 / ZynqMP** (Xilinx) | ARM+FPGA SoC, hardware-software co-design, with I/O | first choice for prototype (CPU runs high-level, FPGA runs the neural circuit) |
| **Artix-7 / Kintex** | Pure FPGA, cost-effective | Medium-scale circuits |
| **Versal ACAP** | AI engine + FPGA | Large scale + vision |
| **Lattice iCE40/ECP5** | Ultra-low-power, small | Minimal CX core (approaching biological μW) |
| **Intel/Altera Cyclone/Stratix** | Alternative ecosystem | Same as above |

**Recommended prototype platform**: **Zynq UltraScale+ MPSoC** (e.g. ZCU104) - the ARM core handles sensor preprocessing and high-level logic, the PL (FPGA) deploys the 1:1 neural circuit, the PS-PL interconnect has high bandwidth, and it has built-in camera/PWM interfaces, suitable for the embodied closed loop.

---

## Part 6: Development Roadmap

| Stage | Content | Deliverable | Verification |
|---|---|---|---|
| **F1 Single-PE verification** | Implement and simulate neuron_pe | Single-neuron fixed-point dynamics correct | RTL simulation vs software |
| **F2 CompassCore ring** | 16-PE ring array + Δ7 inhibition | Hardware bump formation and rotation | Bump waveform aligned to EB |
| **F3 Path integration + anchoring** | M2+M3, IMU input | Heading tracking in darkness + visual calibration | Drift-rate measurement |
| **F4 Vector navigation** | M5+M6 (CORDIC sin) | Hardware steering-command output | sin curve aligned to PFL3 |
| **F5 Spatial memory** | M7 KC hash + plastic BRAM | Landmark learning/revisit | LTD-write verification |
| **F6 connectome→RTL** | Auto-synthesize v783 subgraph | Bitstream | Netlist vs connectome |
| **F7 Embodied closed loop** | Connect camera + motor/car | Physical navigation demo | End-to-end navigation |
| **F8 Nature Align audit** | L1-L5 hardware-alignment verification | On-silicon alignment report | Full-dimension alignment |

---

## Part 7: Nature Align Verification on Silicon

| Alignment level | Verification method | Tool |
|---|---|---|
| L1 Structure | Netlist neuron count = v783 subgraph neuron count | Synthesis-report comparison |
| L2 Connectivity | Netlist wire connections = nonzero entries of the connection matrix | Automatic diff |
| L3 Dynamics | Hardware bump/steering waveform vs experiment/software | Logic analyzer / ILA |
| **L4 Timing** | Neuron update cycle = configured biological rate | Timing analysis |
| **L5 Power** | Measured power approaches the biological order of magnitude | Power meter |

**On-silicon alignment score**: `HW_AlignScore = 0.3·L1 + 0.3·L2 + 0.2·L3 + 0.1·L4 + 0.1·L5`

---

## Part 8: Detailed Design of the connectome→Verilog Compiler (Core IP)

> This is the "soul tool" of the entire FPGA scheme - it **automatically** turns the FlyWire v783 connectome into synthesizable Verilog. Below is the complete compilation flow and data structures.

### 8.1 The compiler's five stages

```mermaid
flowchart LR
    S1["①Parse<br/>v783 subgraph→W,η,type"] --> S2["②Quantize<br/>float weights→fixed-point Q8.8"]
    S2 --> S3["③Resource mapping<br/>neuron→PE, synapse→wire"]
    S3 --> S4["④Code generation<br/>emit Verilog modules+netlist"]
    S4 --> S5["⑤Constraint generation<br/>timing/placement XDC"]
```

### 8.2 Detailed responsibilities of each stage

| Stage | Input | Output | Key processing |
|---|---|---|---|
| ① Parse | `walk_small.pt` (signed W, η, node partition) | Internal graph IR | Reuse the output of [`../../rebuild-flygm/data-pipeline.md`](../../rebuild-flygm/data-pipeline.md) |
| ② Quantize | Float weights/η | Fixed-point constants | Q8.8, saturate on overflow, record quantization error |
| ③ Resource mapping | Graph IR | PE/wire allocation table | High-fanout neurons decide whether to time-multiplex |
| ④ Code generation | Allocation table | `.v` files | One `neuron_pe` instance per neuron + wire connections |
| ⑤ Constraint generation | Topology | `.xdc` | Clock constraints, critical paths, partition pblocks |

### 8.3 Extended compiler implementation (pseudocode)

```python
# connectome2rtl.py - connectome-to-Verilog compiler
import numpy as np

Q = 8 # Q8.8 fixed-point fractional bits

def quantize(x):
    return int(np.clip(round(x * (1 << Q)), -32768, 32767))

def compile_to_verilog(W, eta, types, out="space_brain.v"):
    N = W.shape[0]
    lines = ["module space_brain(input clk, rst,",
             " input signed [15:0] sensory_in [0:%d]," % (N-1),
             " output signed [15:0] motor_out [0:%d]);" % (N-1)]
    # 1) declare a state wire for each neuron
    for v in range(N):
        lines.append(f" wire signed [15:0] h_{v};")
    # 2) instantiate each neuron PE, connecting its presynaptic inputs
    for v in range(N):
        pre = np.nonzero(W[v])[0]
        w_q = [quantize(W[v, u]) for u in pre]
        eta_q = quantize(eta[v])
        in_list = ", ".join(f"h_{u}" for u in pre) or "16'd0"
        w_list = ", ".join(f"16'sd{w}" for w in w_q) or "16'd0"
        lines.append(
            f" neuron_pe #(.N_IN({max(len(pre),1)}), .ETA({eta_q})) "
            f"pe_{v} (.clk(clk), .rst(rst), "
            f".h_in('{{{in_list}}}), .w('{{{w_list}}}), .h_out(h_{v}));")
    lines.append("endmodule")
    open(out, "w").write("\n".join(lines))
    return out
```

### 8.4 Verification: netlist ≡ connectome (L1/L2 auto-audit)

```python
def audit_netlist(verilog_file, W):
    """L1: #PE == #neurons; L2: wire connections == nonzero weights"""
    n_pe = count_instances(verilog_file, "neuron_pe")
    n_wire = count_connections(verilog_file)
    assert n_pe == W.shape[0], "L1 structural alignment failed"
    assert n_wire == np.count_nonzero(W), "L2 connectivity alignment failed"
    print("netlist is 1:1 aligned with the connectome")
```

---

## Part 9: Resource and Power Quantitative Estimation

> Turning "feasible" into concrete numbers: estimated resource usage and power for different scales on mainstream FPGAs.

### 9.1 Single-neuron PE resource estimate (Q8.8, average fan-in ~30)

| Resource | Per-PE estimate | Notes |
|---|---|---|
| LUT | ~150-300 | MAC adder tree + activation LUT |
| DSP48 | 1-4 | Multiply-accumulate (high fan-in uses several or time-multiplexes) |
| FF | ~50-100 | State registers + pipeline |
| BRAM | 0 (compute) / shared (plastic) | Only ER/MB need BRAM |

### 9.2 System-level resource estimate

| Scale | Neurons | Estimated LUT | Estimated DSP | Recommended device | Device capacity | Utilization |
|---|---|---|---|---|---|---|
| **Minimal CX core** | ~300 | ~60K | ~300 | Artix-7 XC7A100T | 101K LUT / 240 DSP | DSP tight → time-multiplex |
| **Spatial core CX+MB** | ~2,000 | ~400K | ~2K | Kintex UltraScale KU040 | 242K LUT / 1920 DSP | Needs time-multiplexing / narrower bit-width |
| **Full CX+MB** | ~8,000 | ~1.5M | ~8K | Versal / UltraScale+ VU9P | 1.18M LUT / 6840 DSP | Multi-die / time-multiplexing |

> **Reality correction**: a pure "one physical MAC per neuron" runs out of DSPs at large scale, requiring **time-multiplexing** (one DSP serving multiple neurons) - this balances "full spatial parallelism" against "resource feasibility". The minimal CX core can be truly 1:1; large scale needs a hybrid.

### 9.3 Power estimate (L5-alignment reference)

| Platform | Scale | Estimated power | vs biology (μW) | vs GPU |
|---|---|---|---|---|
| Lattice iCE40 | Minimal CX | **~10-50 mW** | ~10³-10⁴× | - |
| Artix-7 | CX core | ~0.5-2 W | - | ~1/100 |
| Zynq UltraScale+ | CX+MB+vision | ~3-8 W | - | ~1/30 |
| (reference) GPU software simulation | Same scale | ~50-250 W | - | baseline |

> The FPGA saves **1-2 orders of magnitude of power** vs GPU; though it does not reach biological μW, it is already extremely valuable for drones/micro-robots. The minimal CX with a low-power FPGA (iCE40) can approach the mW level.

---

## Part 10: Performance Benchmarks and Comparison

| Metric | FPGA neuromorphic | GPU software simulation | Traditional SLAM (CPU) |
|---|---|---|---|
| Single-step latency | **~μs (deterministic)** | ~ms (with scheduling jitter) | ~10-100 ms |
| Closed-loop frequency | **>10 kHz feasible** | ~100-1000 Hz | ~10-30 Hz |
| Power | **mW-W** | 50-250 W | 10-50 W |
| Interpretability | **Circuit-level (each wire = synapse)** | Algorithm-level | Geometry/probability level |
| Biological alignment | **L1-L5 (structure + timing + power)** | L1-L3 | None |
| Scalability | Limited by device capacity | Limited by VRAM | Limited by compute |

> **Core advantage**: the FPGA leads across all four dimensions of **latency determinism, power, interpretability, and biological alignment**, at the cost of development complexity and a scale ceiling.

---

## Part 11: Cost and Bill of Materials (BOM, Prototype)

| Item | Choice | Estimated cost |
|---|---|---|
| FPGA dev board | Zynq UltraScale+ ZCU104 | ~$1,500-2,500 |
| Stereo cameras | MIPI CSI module ×2 | ~$50-100 |
| IMU | 6/9-axis (e.g. BMI160/ICM) | ~$10-30 |
| Polarized-light sensor | Polarizer + photodiode array (DIY/purchased) | ~$50-150 |
| Motor/servo + driver | Car/drone platform | ~$100-300 |
| Power/cables/PCB | - | ~$100 |
| **Prototype total** | - | **~$2,000-3,500** |

> The production/miniaturization stage can switch to Artix/iCE40 to cut cost greatly (dev board <$100), or take the ASIC route (see below).

---

## Part 12: ASIC Evolution Path (Ultimate Form)

The FPGA is the best choice for prototyping and small-to-medium volume; for extreme power/size/cost, one can evolve to an ASIC:

| Stage | Platform | Characteristics | Alignment |
|---|---|---|---|
| **Phase 1: FPGA prototype** | Zynq/Artix | Reconfigurable, fast iteration | L1-L5 |
| **Phase 2: FPGA production** | Low-power FPGA | Small-to-medium volume, mW level | L1-L5 |
| **Phase 3: Neuromorphic ASIC** | Custom chip | μW level, approaching biology, immutable | L1-L5 + analog dynamics |
| **Phase 4: Analog/mixed-signal** | Analog neuron circuits | **Continuous dynamics, closest to biology** | Ultimate alignment |

> Ultimate vision: an **analog-signal fly spatial ASIC** - representing membrane potential with continuous voltage, genuinely reproducing neural dynamics 1:1 at the physical level, with power approaching biological μW. The FPGA is the **verifiable, iterable key stepping stone** toward this vision.

---

## Part 13: Risk Assessment Matrix

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| connectome→RTL toolchain complexity | High | High | First hand-verify a minimal CX, then automate |
| Insufficient DSP resources at large scale | High | Medium | Time-multiplexing + narrower bit-width |
| Fixed-point precision causes behavioral deviation | Medium | Medium | Simulation calibration + extra bit-width on critical paths |
| Polarized-light sensor hard to obtain | Medium | Low | Use visual landmarks first, add polarized light later |
| Plasticity hardware verification is hard | Medium | Medium | BRAM plastic weights, offline write + online read |
| Embodied closed-loop timing coordination | Medium | Medium | Multiple clock domains + strict timing constraints |

---

## Part 14: Technical Challenges and Engineering Countermeasures (Implementation Level)

> Part 13 covered project-level risk (probability/impact view); this part focuses on the **technical difficulties of concrete engineering implementation** and their landing countermeasures.

| Technical challenge | Root cause | Engineering countermeasure |
|---|---|---|
| **Visual system too large** | Optic >77k, FPGA can't fit it all | Core 1:1, visual frontend uses a parallel simplified circuit (Reichardt) downsampled/multi-chip/AI engine |
| **Fixed-point precision loss** | Float→fixed-point quantization | Q8.8/Q16 + simulation calibration, extra bit-width on critical paths (e.g. bump maintenance) |
| **Plasticity hardware-ization** | Hebbian/LTD needs runtime weight changes | Fixed synapse connections + BRAM stores plastic weights (connection fixed, weight writable) |
| **Routing congestion** | High fan-in/fan-out neurons squeeze routing | Partitioned pblock placement, time-multiplexed high-fanout buses, hierarchical synthesis |
| **connectome→RTL automation** | No off-the-shelf toolchain | Self-developed Python→Verilog compiler (the core IP of Part 8) |
| **Sensor modality alignment** | Real sensors ≠ biological senses | Polarized-light/stereo/IMU selection aligned to biological sensory modalities (DRA/Optic/halteres) |
| **Multi-clock-domain coordination** | Vision/CX/IO run at different rates | CDC (cross-clock-domain) synchronizers + asynchronous FIFO isolation |
| **High-fanin MAC latency** | Some neurons have hundreds of presynaptic inputs | Pipelined adder tree + time-multiplexed DSP |

---

## Part 15: The Unique Value of FPGA 1:1 Reproduction

| Value | Explanation |
|---|---|
| **Ultimate biological alignment** | Connection = wire, neuron = circuit, weight = synthesized constant; structure lands on silicon 1:1 |
| **Ultra-low power** | mW level, approaching biology, far beyond GPU, suited to drones/micro-robots |
| **Real-time determinism** | μs-level closed-loop latency, no OS jitter, can directly control an aircraft |
| **Interpretable to the circuit level** | Each signal wire corresponds to one synapse; debugging = looking at waveforms |
| **Neuroscience validation platform** | The hardware runs the connectome in real time; can do "perturbation experiments" (cut a wire = lesion a synapse) |

> SpaceIntelliSim-FPGA is not just a deployment, but a **silicon fly spatial brain** - it pushes "the connectome is the architectural prior" to the extreme: **the connectome IS the circuit (Connectome IS the Circuit)**.

---

## Part 16: One-Sentence Summary

Using an FPGA to **1:1 reproduce** SpaceIntelliSim's fly spatial circuit while maintaining Nature Align is **entirely possible and the optimal platform** - because the FPGA's spatial parallelism (one physical PE per neuron), hard-wiring (one wire per synapse, signed weights synthesized as add/subtract), and deterministic timing naturally match the connectome's essence of "fixed topology, massive parallelism, real-time closed loop". The scheme uses **Zynq UltraScale+** as the prototype platform, and via a self-developed **connectome→Verilog compiler** synthesizes the FlyWire v783 spatial subgraph (CX+MB) directly into a circuit, using fixed-point PEs to align with FlyGM's neuron model, CORDIC to implement PFL3 sinusoidal steering, and BRAM to carry Hebbian plasticity; the alignment standard upgrades from the software's L1-L3 to an on-silicon five-level alignment that includes **timing alignment (L4) and power alignment (L5)**. The spatial core (hundreds-thousands of neurons) can be fully 1:1 hard-wired, while the visual system needs downsampling or multiple chips due to scale - ultimately realizing a **silicon fly spatial brain** with mW-level power, μs-level real-time response, and interpretability down to each wire, pushing "the connectome is the architectural prior" forward to the ultimate form of "**the connectome IS the circuit**".
