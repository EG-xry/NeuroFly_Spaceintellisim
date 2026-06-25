# Nature Align Biological-Alignment Spec (SpaceIntelliSim)

> This document is the companion spec to [`../proposal-space-intelligence-engine.md`](../proposal-space-intelligence-engine.md), refining "Nature Align" from a principle into an **executable, auditable engineering standard**.
>
> Core creed: **Every line of SpaceIntelliSim's computation should have a counterpart in the fly brain.**

---

## 1. Why a Strict Alignment Spec Is Needed

"Bio-inspired" often degenerates into a slogan - slapping on a label with a noun while the actual algorithm has nothing to do with biology. What SpaceIntelliSim aims for is **bio-aligned**: verifiable, traceable, falsifiable. This spec provides the concrete standard for that rigor.

---

## 2. Three-Level Alignment Criteria (L1/L2/L3)

### L1 - Structural Alignment

> Module ↔ real neuron type

| Requirement | Verification |
|---|---|
| Each module declares its corresponding FlyWire cell type / superclass | Annotate `# bio: <cell_type> @ <superclass>` in the module's doc header |
| That type really exists in FlyWire v783 | `fafbseg.flywire.search_annotations("type: <X>")` returns non-empty |
| The module's "unit count" is the same order of magnitude as the real count | Not required to be exact, but cannot differ by more than 2 orders of magnitude |

**Example**:
```python
# bio: E-PG (compass neurons) @ Central/CX-EB
# fafbseg verify: search_annotations("type: E-PG") -> ~46 neurons
class CompassCore: ...
```

### L2 - Connectivity Alignment

> Inter-module connections ↔ real synaptic pathways

| Requirement | Verification |
|---|---|
| The A→B data flow of a module must correspond to an A→B synaptic pathway in v783 | Query the connectivity table to confirm the directed connection exists |
| The sign of a connection (excitation/inhibition) aligns to neurotransmitter polarity | Aligned to FlyGM Equation 1 (ACh+ / GABA−) |
| Forbidden: "shortcut connections" that don't exist biologically | Audit the connection graph vs the connectome |

**Key pathway-alignment checklist**:
| SpaceIntelliSim data flow | Biological pathway | v783 verification |
|---|---|---|
| VisualFrontend → LandmarkAnchor | Optic/VPN → ER | check ER upstream |
| LandmarkAnchor → CompassCore | ER → E-PG | classic pathway |
| SelfMotion → PathIntegrator → Compass | P-EN → E-PG | asymmetric connection |
| VectorPlanner + Compass → Steering | FB + EB → PFL | PFL input |
| Steering → MotorOutput | PFL → DN | descending pathway |

### L3 - Dynamical Alignment

> Module behavior ↔ experimentally observed phenomena

| Phenomenon | SpaceIntelliSim should reproduce | Experimental basis |
|---|---|---|
| Bump rotation | The CompassCore bump rotates in sync when turning | EB calcium imaging |
| Visual anchoring | The bump follows and recalibrates when a landmark moves | ER experiments |
| Path-integration drift | The bump slowly drifts in darkness (no calibration) | Behavioral studies |
| sin steering | SteeringController output ∝ sin(Δθ) | PFL3 recordings |
| Sparse coding | SpatialMemory KC activation is sparse (<5%) | MB imaging |
| Cold start | A single bump forms spontaneously at initialization | Ring-attractor theory |

---

## 3. Alignment Audit Process (Every Module Must Pass)

```mermaid
flowchart TB
    A["New/modified module"] --> L1{"L1 structural alignment?<br/>Corresponds to a real cell type?"}
    L1 -->|No| R1["Reject/redesign"]
    L1 -->|Yes| L2{"L2 connectivity alignment?<br/>Pathway exists in v783?"}
    L2 -->|No| R2["Reject/fix connection"]
    L2 -->|Yes| L3{"L3 dynamical alignment?<br/>Reproduces experimental phenomena?"}
    L3 -->|No| R3["Flag deviation<br/>justify or fix"]
    L3 -->|Yes| PASS["Passes Nature Align"]
```

---

## 4. Alignment Red Lines (Absolutely Forbidden)

| # | Red line | Reason | Alternative |
|---|---|---|---|
| 1 | Backpropagation to train inter-neuron connection weights | Fly connectivity is evolutionarily fixed | Connections fixed; only tune intrinsic cell parameters (aligned to FlyGM's η) |
| 2 | Introducing a human-style global grid map | The fly uses vectors, not a cognitive map | Use home vector / goal vector |
| 3 | An arbitrary fully connected MLP masquerading as a central brain | Violates the connectome's sparse structure | Use v783-constrained sparse connections |
| 4 | Globally visible "god's-eye" coordinates | The fly has only egocentric representation | All representation is in the self's reference frame |
| 5 | A new module without a biological counterpart | Violates the Nature Align core | Find the biological counterpart first, then implement |

---

## 5. Allowed "Engineering Compromises" (Must Be Explicitly Marked)

Fully 1:1 simulation is unrealistic; the following compromises are **allowed but must be explicitly marked with `# ENG-COMPROMISE:` in code comments**:

| Compromise | Explanation | Marking requirement |
|---|---|---|
| Unit-count reduction | Approximate the EB with 16 units rather than all E-PG | Mark the approximation ratio |
| Discrete time steps | Approximate continuous dynamics with discrete updates | Mark the time-step size |
| Simplified transmitter dynamics | Approximate with signed weights rather than full synaptic dynamics | Aligned to FlyGM Equation 1 |
| Simplified visual frontend | Approximate the full optic system with optic flow/features | Mark the simplification scope |

> Principle: **compromise is for computability, but must not change the essence of the mechanism**. A bump is still a bump, sin steering is still sin steering.

---

## 6. Alignment Quantification (Alignment Score)

Each module's alignment can be quantitatively scored, serving as SpaceIntelliSim's core quality metric:

```
AlignScore(module) = 0.4·L1 + 0.3·L2 + 0.3·L3
  L1 ∈ {0,1}: whether there is a real cell-type correspondence
  L2 ∈ [0,1]: the verified fraction of connection pathways in v783
  L3 ∈ [0,1]: number of reproduced experimental phenomena / target number
```

System total alignment = weighted average of each module's AlignScore (weighted by neuron importance).

**Target**: system total alignment ≥ 0.85 before release.

---

## 7. Alignment Verification Tools (align/ module)

```python
# spaceintellisim/align/verify.py conceptual interface
from fafbseg import flywire

def verify_L1(cell_type: str) -> bool:
    """L1: whether this cell type exists in v783"""
    return len(flywire.search_annotations(f"type: {cell_type}")) > 0

def verify_L2(pre_type: str, post_type: str) -> float:
    """L2: the connection strength of the pre→post pathway in v783 (normalized)"""
    # query the connectivity table, return whether it exists and its strength
    ...

def verify_L3(module, phenomenon: str) -> float:
    """L3: whether the module reproduces the specified experimental phenomenon"""
    # run the module, compare against expected dynamics
    ...

def align_score(module) -> float:
    return 0.4*L1 + 0.3*L2 + 0.3*L3
```

---

## 8. One-Sentence Summary

Nature Align is not "looks like biology" but **"verifiably aligned to biology"**: every SpaceIntelliSim module must pass a three-level audit - **L1 structural alignment (corresponds to a real cell type), L2 connectivity alignment (the pathway exists in v783), L3 dynamical alignment (reproduces experimental phenomena)** - obeying 5 red lines (connections not trainable, no human grid map, no fully connected layer masquerading as a central brain, only egocentric representation, nothing admitted without a biological counterpart), and allowed engineering compromises must be explicitly marked and must not change the essence of the mechanism. The system's total alignment (AlignScore) must be ≥ 0.85 before release - turning "biological alignment" from a slogan into an auditable, falsifiable engineering standard.
