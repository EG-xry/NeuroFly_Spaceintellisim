# SpaceIntelliSim · FPGA Neuromorphic Spatial Engine

> **Use an FPGA to reproduce the fly spatial circuit 1:1 on silicon, achieving ultimate biological alignment (Nature Align on Silicon)**

---

## Core Conclusion

**An FPGA can not only reproduce SpaceIntelliSim 1:1, it is also the hardware platform best suited to "biological alignment".**

Reason: the FPGA's three traits naturally match the essence of the connectome -

| FPGA trait | Biological counterpart |
|---|---|
| **One logic unit = one neuron (PE)** | Neurons truly parallel |
| **One wire = one synapse** | Physical synapse |
| **Deterministic clock = real-time dynamics** | Continuous neural activity |

> **The connectome IS the circuit (Connectome IS the Circuit)** - pushing FlyGM's "the connectome is the architectural prior" to the extreme.

---

## Documents

| Document | Content |
|---|---|
| [`proposal-fpga-neuromorphic-engine.md`](proposal-fpga-neuromorphic-engine.md) | Full proposal: feasibility argument, hardware architecture, PE design, connectome→RTL synthesis, platform selection, roadmap |

---

## Key Design Quick View

- **Neuron PE**: fixed-point MAC (W·H) + η intrinsic descriptor (aligned to FlyGM's neuron model)
- **Signed weights**: excitation = add, inhibition = subtract (aligned to neurotransmitter polarity, FlyGM Equation 1)
- **CompassCore**: 16-PE ring systolic array + Δ7 global inhibition line
- **SteeringController**: CORDIC IP core computes sin(Δθ) (aligned to PFL3)
- **SpatialMemory**: KC sparse hash + BRAM plastic weights (LTD = subtraction)
- **connectome→Verilog compiler**: synthesizes the v783 subgraph directly into a circuit (core IP)

---

## Five-Level Alignment on Silicon (2 More Than Software)

| Level | Content |
|---|---|
| L1 Structure | Neuron count 1:1 = independent hardware PE |
| L2 Connectivity | Synapse = physical wire |
| L3 Dynamics | Cycle-by-cycle membrane-potential dynamics |
| **L4 Timing (new)** | Clock tick aligned to neuron update rate |
| **L5 Power (new)** | Approaching biological μW level |

---

## Feasibility Boundaries

| Scope | FPGA | 1:1 feasibility |
|---|---|---|
| Spatial core (CX+MB, hundreds-thousands of neurons) | Mid-to-high-end FPGA | fully 1:1 |
| Full CX+MB (~5k-8k) | UltraScale+/Versal | feasible |
| Including full Optic vision (>77k) | Multi-chip/ASIC | needs downsampling |

**Recommended prototype platform**: Zynq UltraScale+ MPSoC (ZCU104) - ARM runs high-level logic + FPGA runs the neural circuit + built-in camera/PWM interfaces.

---

## Roadmap

```
F1 Single-PE verification → F2 CompassCore ring
F3 Path integration + anchoring → F4 Vector navigation (CORDIC sin)
F5 Spatial memory → F6 connectome→RTL synthesis
F7 Embodied closed loop (camera + motor) → F8 Nature Align on-silicon audit
```

---

> **In one sentence**: the FPGA upgrades SpaceIntelliSim from "digital simulation" to a "silicon fly spatial brain" - connection = wire, neuron = circuit, weight = synthesized constant, mW-level power, μs-level real-time response, interpretable down to each signal wire.
