# Fruit-Fly Spatial Neurons and Mechanisms: A Focused Guide (Based on FlyWire FAFB v783)

> Based on the **FlyWire FAFB v783 whole-brain connectome**, this document systematically reviews the neuron types and circuit mechanisms in the fruit-fly brain responsible for **spatial direction, position, navigation, and spatial memory**. It also gives methods for extracting these circuits from the v783 data, and their significance for the FlyGM reproduction (especially the design of turning/navigation/motor subgraphs).
>
> References: [`../refer/space.md`](../refer/space.md), [`../refer/space-remember.md`](../refer/space-remember.md), [`flywire-fafb-v783-overview.md`](flywire-fafb-v783-overview.md)

---

## 0. Overview: The Two Hubs of Fruit-Fly Spatial Cognition

The fruit fly accomplishes spatial orientation, path integration, and spatial memory with **just a few hundred key neurons**, far more efficiently than current SLAM algorithms. The core is carried by two brain regions (neuropils):

| Brain region | Full name | Role | Analogy |
|---|---|---|---|
| **Central Complex CX** | Central Complex | Real-time heading/position computation (compass + odometer) | Inertial navigation + compass |
| **Mushroom Body MB** | Mushroom Body | Writing and retrieval of spatial memory (landmark-reward/punishment association) | Long-term memory storage |

The two cooperate: **MB stores "where the food/danger is," CX computes "which way I'm facing and which way to turn,"** bridged through the fan-shaped body FB, closing the loop that drives the six legs / wings.

```
Visual landmarks ┐ ┌─ CX: real-time heading (EB compass) ─┐
                 ├→ MB: spatial memory ──→ FB ┤ ├→ turn command → movement
Self-motion ┘ (write/retrieve) └─ target-direction vector ────────┘
```

---

## Part One: Central Complex CX - Biological Compass and Odometer

The central complex is the core of fruit-fly spatial computation, comprising several substructures: **ellipsoid body EB, fan-shaped body FB, protocerebral bridge PB, noduli NO**.

### 1.1 Ellipsoid Body EB - the Ring-Shaped "Biological Compass"

The ellipsoid body is a **naturally circular neural structure**, the physical substrate of the fly's heading encoding.

#### Key Neuron: EPG (the Compass Needle)

| Item | Content |
|---|---|
| **Full name** | Ellipsoid-Protocerebral-Gall neurons (also called "compass neurons") |
| **Function** | Act as the compass "needle" |
| **Mechanism** | Arranged in the EB ring, their electrical activity concentrates into a single localized strong signal-an activity "bump" |
| **Direction mapping** | When the fly faces a given direction, the bump rests at the corresponding angle on the ring; when the fly turns, the bump rotates in sync, representing **absolute heading** in real time |

> This is a classic **ring attractor network**: the bump is stably maintained on the ring and moves smoothly.

### 1.2 Visual Anchoring: ER (Ring) Neurons

In lit environments the fly uses visual landmarks to calibrate the compass.

| Item | Content |
|---|---|
| **ER neurons** | Convey environmental landmark information captured by the retina to EPG via the anterior visual pathway |
| **Plasticity** | ER and EPG are broadly connected; through **Hebbian learning** they bind "bright spot on the left / dark line on the right" to specific compass angles |
| **Effect** | Even when the visual scene shifts, the compass can still be accurately calibrated |

### 1.3 Path Integration: PEN Neurons ("Dead Reckoning" Navigation in the Dark)

In complete darkness with no visual landmarks, the fly can still recognize space and walk in a straight line, relying on **path integration**.

| Item | Content |
|---|---|
| **PEN neurons** | Activated during turning (visual flow + vestibular/mechanosensation) |
| **Asymmetric connections** | PEN connect asymmetrically to the two sides of the EPG compass |
| **Pushing the bump** | Turn left → push the bump left; turn right → push it right |
| **Effect** | Even with eyes closed, heading and relative position are updated in real time from stride and turning speed |

### 1.4 CX Spatial-Circuit Summary

```
Visual landmarks ──→ ER ──(Hebbian)──→ EPG (EB bump = current heading)
                                          ↑↓
Self-motion ──→ PEN ──(asymmetric push)──┘ (path-integration update)
```

| Neuron | Role | FlyWire query type |
|---|---|---|
| EPG | Compass needle (absolute heading) | `type: EPG` / "E-PG" |
| ER (Ring) | Visual landmark input | `type: ER...` |
| PEN | Path integration / turn estimation | `type: PEN` |
| Δ7 / PB neurons | Global ring inhibition, bump sharpening | PB-related types |

---

## Part Two: Mushroom Body MB - Writing and Recall of Spatial Memory

The mushroom body **writes spatial information (landmarks, food directions) into long-term memory** and **retrieves** it during the next navigation, analogous to a computer's "write weights / read gating."

### 2.1 Write Mechanism (Storage)

The fly does not store coordinates; it records spatial information through **synaptic plasticity**.

```
[Visual landmark / spatial heading] ─→ KC neurons ─┐
                                                   ├─ DAN applies reward/punishment ─→ LTD weakens synapse ─→ forms memory
[Food/water/danger stimulus] ─→ DAN neurons ─┘
```

| Step | Neuron | Mechanism |
|---|---|---|
| **① Episode encoding** | KC (Kenyon Cells, tens of thousands) | Produce a **sparse, unique activity pattern** for the current spatial environment (like a "hash"/feature vector) |
| **② Reward/punishment write** | DAN (dopaminergic neurons) | Activated when food = reward / heat source = punishment; act as the "modifying pen" at the KC→MBON junction |
| **③ Long-term plasticity** | KC→MBON synapses | Dopamine triggers **LTD (long-term depression)**, selectively weakening the currently active synapses-**memory = synaptic weights frozen by change** |

### 2.2 Retrieval Mechanism (Recall and Approach)

When returning to the environment the next day, or finding yesterday's food spot in the dark, memory is recalled via "closed-loop gating."

| Step | Mechanism |
|---|---|
| **① Match recognition** | Seeing the landmark again → the same KC pattern fires again |
| **② Signal imbalance** | Because synapses were weakened, the signal to the "escape" MBON becomes weaker and the "approach" MBON becomes relatively stronger |
| **③ Turn command** | MBON project the "good/bad" evaluation to the fan-shaped body FB |
| **④ Vector computation** | FB (containing hDelta and other grid layers) converts the "landmark memory" into a "spatial vector offset" |
| **⑤ Closed-loop control** | The FB vector is compared with the EB compass bump → target − current = angular error → fed into PEN → driving the six legs to adjust gait until the bump coincides with the target |

### 2.3 MB Key Neurons

| Neuron | Role | FlyWire query type |
|---|---|---|
| KC | Sparse episode encoding | `type: KC...` |
| DAN | Dopaminergic reward/punishment signal (the writing pen) | `type: ...DAN` / PPL1/PAM |
| MBON | Mushroom-body output (memory evaluation) | `type: MBON...` (e.g., MBON21) |

---

## Part Three: MB→CX Bridge - the Fan-Shaped Body FB

The fan-shaped body FB is the key hub that turns "memory" into "action."

| Item | Content |
|---|---|
| **Role** | The fruit-fly brain's "**action-planning dial**" |
| **Structure** | An internal multi-layer grid-like matrix (e.g., **hΔ / hDelta** neurons) |
| **Function** | Convert "visual landmark memory" into a "spatial vector offset," compared against the EB compass to compute angular error |
| **Output** | Error → PEN / descending neurons → turn control |

```
MBON (memory evaluation) ──→ FB (hDelta grid → spatial vector) ──compare──→ EB (EPG bump = current heading)
                                                                              │
                                                                  angular error → PEN → turn
```

---

## Part Four: Extracting Spatial Circuits from v783 Data

### 4.1 Retrieving Core Neurons with fafbseg

```python
from fafbseg import flywire
flywire.set_default_dataset("public")
flywire.set_default_annotation_version('v2.0.0')

# Compass neurons EPG
epg = flywire.search_annotations("type: E-PG")
print(f"EPG compass neurons: {len(epg)}")

# Mushroom-body output MBON
mbon = flywire.search_annotations("type: MBON21")

# Path integration PEN
pen = flywire.search_annotations("type: PEN")
```

### 4.2 Extracting Circuit Connections (Building the Subgraph)

```python
# How EPG connects with ER (visual input)
sample = epg['root_id'].iloc[0]
syn = flywire.get_synapses(sample, materialization=783)
print(syn.head())

# The MBON → FB memory→action bridge
outputs = flywire.get_outputs(mbon['root_id'].iloc[0], details=True)
# Filter downstream connections belonging to FB/CX
```

### 4.3 Spatial-Circuit Neuron Roster (Priority for Retention When Building Subgraphs)

| Subsystem | Neuron | superclass / neuropil |
|---|---|---|
| Compass | EPG, PEG | central / EB·PB |
| Visual anchoring | ER (Ring) | central / EB |
| Path integration | PEN, PEG | central / PB·NO |
| Global inhibition | Δ7 | central / PB |
| Memory encoding | KC | central / MB (calyx) |
| Reward/punishment | DAN (PAM/PPL1) | central / MB |
| Memory output | MBON | central / MB |
| Action planning | hΔ (hDelta) | central / FB |
| Descending output | DN (descending) | descending |

---

## Part Five: Significance for the FlyGM Reproduction

### 5.1 Scientific Basis for Subgraph Sampling

FlyGM requires "motor subgraph" sampling on M2 (see [`../rebuild-flygm/reproduction-plan.md`](../rebuild-flygm/reproduction-plan.md)). This focused guide gives an **explicit retention roster**:

> **Circuits related to turning/navigation tasks must be preserved with priority**:
> - CX: EPG / PEN / ER / Δ7 / hDelta (heading + path integration + action planning)
> - MB: KC / DAN / MBON (spatial memory, if goal-directed tasks are involved)
> - descending (DN): the motor-output trunk CX → VNC

### 5.2 Correspondence with Paper Tasks

| FlyGM task | Spatial circuits involved |
|---|---|
| **Turning** (v=3, ψ=10 rad/s) | EPG heading encoding + PEN turn estimation + asymmetric gait modulation |
| **Straight walking** (path stability) | Path integration maintains direction, bump stable |
| **Walking with vision** (binocular input) | ER visual-anchoring pathway (the binocular visual signal added in the paper) |

> FlyGM adds **binocular visual input** to the walking task, corresponding precisely to the ER neurons' visual-landmark anchoring function-a natural meeting point between connectome priors and task design.

### 5.3 Expected Reference Points for Neural-Representation Analysis

When reproducing Figure 6 (functional differentiation of neural representations), one can expect:
- During the **turning phase**, changes in representation strength of EPG / PEN-related central neurons
- **Qualitative comparison** with the bump-rotation dynamics described in [`../refer/space.md`](../refer/space.md)
- This can elevate "the emergence of functional differentiation" from a statistical phenomenon to a **phenomenon with a biological-mechanistic explanation**

---

## Part Six: Figures

| File | Content |
|---|---|
| [`spatial_circuit.svg`](spatial_circuit.svg) | The complete spatial-cognition circuit: CX (compass/path integration) + MB (memory) + FB (bridge) |

---

## Part Seven: One-Sentence Summary

Fruit-fly spatial cognition computes heading and position in real time via **CX (the EPG compass + PEN path integration + ER visual anchoring of the ellipsoid body EB)**, stores and retrieves spatial memory via **MB (KC encoding + DAN dopamine writing + MBON output)**, and the two are bridged by the **fan-shaped body FB** to form the closed loop "target direction − current heading = turn command." These circuits can all be retrieved and extracted from **FlyWire v783** by cell type; in the FlyGM reproduction they should serve as **priority-retention targets for the motor/navigation subgraph**, and as biological-mechanism anchors for the turning task and neural-representation analysis.
