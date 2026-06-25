# Supplementing Fruit-Fly Spatial Mechanisms: Topics Not Yet Covered in This Project

> The project's earlier spatial documents have already covered:
> - **CX compass** (EB / EPG / PEN / ER) - heading encoding, visual anchoring, path integration
> - **MB spatial memory** (KC / DAN / MBON) - writing and retrieval
> - **FB bridge** (hΔ) - turning memory into action
> - **Unknown-space cold-start exploration** - the active-inference closed loop
>
> This document **fills in the remaining important fruit-fly spatial mechanisms and neurons**, giving for each topic: what it is, the neural basis, its relation to existing content, and its significance for the FlyGM reproduction.
>
> Data foundation: FlyWire FAFB v783.

---

## Contents

1. Vector navigation: FB's target-direction vector and PFL turn output
2. Distance and odometry: encoding the spatial metric
3. Spatial scale, boundaries, and geometry
4. Polarized-light sky compass (global reference frame)
5. Spatial working memory vs. long-term memory
6. Multi-target spatial decision-making and value maps
7. Three-dimensional space and flight navigation
8. Spatial attention and salience
9. Obstacle avoidance and defensive spatial representation
10. Social space and group navigation
11. Time-space integration (circadian modulation of navigation)
12. Summary: the complete spatial-cognition puzzle

---

## 1. Vector Navigation: FB's Target-Direction Vector and PFL Turn Output

> **Earlier we only discussed "FB turns memory into a vector," but not "how the vector is precisely turned into a turn command"-this is the "last mile" of spatial navigation.**

### 1.1 PFL Neurons: the Converter from Vector to Movement

| Neuron | Function |
|---|---|
| **PFL2** | Modulate forward **speed/gain**-the better aligned with the target, the faster the forward movement |
| **PFL3** | Compute the **turn command**-compare current heading (bump) with target direction, output a left/right asymmetric signal |
| **PFL1** | Auxiliary pathway involved in direction comparison |

### 1.2 The Core Computation of Vector Navigation (a Sine Look-Up Mechanism)

What the fruit-fly brain performs is an **elegant trigonometric operation**:

```
target direction (FB-encoded) − current heading (EB bump) = angular difference Δθ
PFL3 left/right populations output ∝ sin(Δθ ± offset)
→ the difference between left and right turn signals drives turning until Δθ → 0
```

| Point | Explanation |
|---|---|
| **Phase subtraction** | The FB target phase and the EB current phase undergo a "phase difference" operation on PFL |
| **Sine output** | The activity of PFL3's left and right populations approximates a sine curve, naturally implementing "the larger the error, the sharper the turn" |
| **Stable convergence** | This is a **proportional controller**, ensuring smooth approach to the target without oscillation |

> **Significance for FlyGM**: PFL3's "sin(Δθ) turning" is a **biologically implemented proportional control law**. When FlyGM reproduces the turning task, this EB→FB→PFL→DN pathway in the connectome is precisely the hardware basis for "angular error → turning," corresponding to the paper's turning task where "asymmetric stride modulation emerges naturally" at the neural level.

---

## 2. Distance and Odometry: Encoding the Spatial Metric

> **Earlier we discussed "heading" (angle), but space also has the dimension of "distance/position"-barely touched on so far.**

### 2.1 How the Fly Estimates How Far It Has Walked

| Mechanism | Neural basis |
|---|---|
| **Optic-flow integration** | Optic lobes process translational optic-flow velocity → integration over time gives displacement |
| **Step/gait counting** | Proprioceptive feedback accumulates stride |
| **FB distance memory** | Some FB neurons (e.g., certain hΔ subtypes) can encode the "remaining distance vector to target" |

### 2.2 Vector Memory = Direction + Distance

The fly's path integration records not only "which way" but also "how far"-forming a **home vector**:

```
home vector = Σ(direction × distance of each displacement segment)
```

> Path-integration studies in bees/desert ants are the most classic; the fly has a similar **2D vector accumulator** in the FB. This lets the fly take a "straight shortcut home" even after a long detour.

> **For FlyGM**: The distance dimension implies-if the reproduction involves a "reach a target point" task, it needs not only the heading circuit but also a distance-integration circuit (the FB vector accumulator).

---

## 3. Spatial Scale, Boundaries, and Geometry

> **Space is not just "direction + distance" but also "the shape/boundary of the environment"-not touched on before at all.**

| Concept | The fly's processing |
|---|---|
| **Boundaries/walls** | Perceived through vision (the wall's visual angle expanding) + touch (antennal contact), affecting exploration range |
| **Spatial geometry** | The fly can use the environment's geometric shape (e.g., the corners of a rectangular arena) to aid localization, akin to a rudimentary version of mammalian boundary vector cells |
| **Scale adaptation** | Use panoramic landmarks in large spaces and local cues in small spaces-exploration strategy adapts to scale |

> Mammals have dedicated **border cells / grid cells**; though the fly has no exact equivalent, the grid-like arrangement of FB hΔ is thought to be a **functionally simplified grid prototype**, achieving an approximate spatial metric with far fewer neurons.

---

## 4. Polarized-Light Sky Compass (Global Reference Frame)

> **The earlier "visual anchoring" covered only local landmarks, but the fly also has a sky-based global compass-not mentioned before.**

| Mechanism | Explanation |
|---|---|
| **Polarized-light perception** | The Dorsal Rim Area (DRA) of the compound eye specifically senses the polarization pattern of the sky |
| **Solar-bearing compass** | Polarized light + sun position → provides an **absolute geographic direction** (one that does not shift with local landmarks) |
| **Input to CX** | Polarization information feeds into the EB compass via specific visual pathways, serving as a more stable global reference than local landmarks |

> This explains how the fly maintains a stable heading during long-distance migration-**local landmarks change, but the sky compass is globally invariant**. It is a second calibration system beyond ER local anchoring.

---

## 5. Spatial Working Memory vs. Long-Term Memory

> **Earlier we discussed MB long-term memory, but there is also "short-term spatial working memory," with a different mechanism.**

| Type | Time scale | Neural basis |
|---|---|---|
| **Spatial working memory** | Seconds | CX persistent activity maintains "where the target just was"-even if the target temporarily disappears, the bump/vector persists |
| **Spatial long-term memory** | Hours-days | MB synaptic weights (LTD) consolidate landmark-reward/punishment associations |

**A classic phenomenon-"target persistence"**: a fly chasing a target that is briefly occluded will still continue toward the target's original direction-this is the **spatial working memory maintained by CX persistent activity**.

> **For FlyGM**: CX persistent activity corresponds precisely to FlyGM's **maintenance of the recurrent hidden state H across time steps**-the connectome's recurrent structure naturally implements spatial working memory.

---

## 6. Multi-Target Spatial Decision-Making and Value Maps

> **In reality there are often multiple targets (food vs. danger vs. mate); how is spatial decision-making done? Not addressed before.**

| Mechanism | Explanation |
|---|---|
| **Multi-MBON competition** | Different MBON encode different values such as "approach/avoid," and their outputs compete downstream |
| **Value-weighted direction** | FB takes a weighted sum of multiple targets' "direction × value" to obtain a combined action vector |
| **DAN-modulated motivational state** | When hungry, the food DAN gain is high and the FB vector biases toward food; under threat, the avoidance pathway dominates |

> This is a **biological version of multi-target weighted decision-making**: the spatial direction is not singular but the synthesis of multiple valued target vectors.

> **For embodied intelligence**: suggests that an RL agent's "goal" should be a **value-weighted vector field**, not a single target point.

---

## 7. Three-Dimensional Space and Flight Navigation

> **Earlier we emphasized ground walking (2D heading), but FlyGM also reproduces a flight task; 3D spatial navigation was not explored in depth.**

| Dimension | Ground walking | Flight |
|---|---|---|
| Heading (yaw) | EB compass | EB compass (applies equally) |
| **Pitch/roll** | Largely not involved | Need extra stabilization, relying on **haltere mechanosensation** |
| **Altitude** | - | Visual expansion rate + optic-flow estimation |
| **3D optic flow** | - | Optic lobes process full-field optic flow to estimate 3D self-motion |

**Halteres**: the fly's vestigial hindwings, a **biological gyroscope** providing high-speed angular-velocity feedback, crucial for attitude stabilization in flight.

> **For FlyGM**: the paper's flight task uses a **WPG (wing pattern generator)** + policy residual correction, corresponding to the fly's flight "base rhythm (WPG) + CX/haltere modulation" hierarchical control. 3D spatial navigation adds three degrees of freedom-pitch/roll/altitude-beyond 2D.

---

## 8. Spatial Attention and Salience

> **In complex scenes the fly will "selectively attend" to a particular spatial location-not addressed before.**

| Mechanism | Explanation |
|---|---|
| **Visual salience** | Moving, high-contrast objects preferentially attract attention and are preferentially encoded into the spatial representation |
| **Spatial selection** | The central brain can "weight up" a specific bearing, akin to a spatial attentional spotlight |
| **Inhibitory competition** | With multiple stimuli, lateral inhibition selects the "most salient" one as the current target |

> This determines **where to look first, what to remember first** during unknown-space exploration-the attention mechanism is the "pre-filter" of spatial information collection.

---

## 9. Obstacle Avoidance and Defensive Spatial Representation

> **Space is used not only for approach but also for "avoidance"-not addressed before.**

| Mechanism | Explanation |
|---|---|
| **Loom detection** | The optic lobes have neurons dedicated to detecting "rapidly approaching objects (looming)" (e.g., the LC series, such as LPLC2) |
| **Escape-direction computation** | Threat bearing detected → compute an **escape vector away from the threat** → descending neurons trigger flight/takeoff |
| **Spatial defense** | Mark a "danger zone" into the spatial representation, avoiding that area in subsequent exploration |

> **LC (Lobula Columnar) neurons** are visual feature detectors; LPLC2 and others specifically process looming, key for spatial obstacle avoidance. This is the "negative" use of spatial representation.

> **For FlyGM**: obstacle avoidance corresponds to negative rewards/safety constraints in RL; the looming-detection pathway is the hardware implementation of "danger bearing → escape vector."

---

## 10. Social Space and Group Navigation

> **The fruit fly is gregarious, with a social-space dimension-not touched on before at all.**

| Mechanism | Explanation |
|---|---|
| **Inter-individual distance** | Visually perceive the positions of conspecifics, maintaining appropriate social distance |
| **Courtship spatial tracking** | The male tracks the female's position (sexually dimorphic neurons are involved, see ref [37], the sexually dimorphic connectome) |
| **Group cues** | Use conspecifics' spatial distribution as environmental information (e.g., food-location cues) |

> Sexually dimorphic neurons (ref [37]) play a key role in social-space behavior and are one of the "future, finer annotations" directions mentioned in the FlyGM paper.

---

## 11. Time-Space Integration (Rhythmic Modulation of Navigation)

> **Spatial navigation is modulated by time/state-not addressed before.**

| Modulating factor | Effect on spatial behavior |
|---|---|
| **Circadian rhythm** | Spatial strategies for exploration/foraging differ by time of day |
| **Hunger/satiety state** | Hunger enhances the retrieval weight of food-related spatial memory |
| **Sleep** | Affects the consolidation of spatial memory |

> Spatial cognition is not isolated-it is **continuously modulated by internal state (hunger, rhythm, sleep)**, and these state signals are broadcast to CX/MB via neuromodulators (e.g., dopamine, octopamine).

---

## 12. Summary: The Complete Spatial-Cognition Puzzle

```mermaid
mindmap
  root((Fruit-fly spatial cognition))
    Covered
      CX compass
        EPG bump heading
        PEN path integration
        ER visual anchoring
      MB spatial memory
        KC sparse encoding
        DAN dopamine writing
        MBON output
      FB bridge
      Unknown-space cold start
    Supplemented here
      Vector navigation
        PFL3 turn output
        sin phase-difference control
      Spatial metric
        Distance/odometry integration
        home vector
      Global reference
        Polarized-light sky compass DRA
      Memory hierarchy
        CX working memory persistent activity
        MB long-term memory LTD
      Higher-order
        Multi-target value map
        Spatial attention salience
      3D flight
        Halteres gyroscope
        3D optic flow
      Defense
        Loom detection LC/LPLC2
        Escape vector
      Context
        Social space sexual dimorphism
        Rhythm/state modulation
```

---

## 13. Overall Implications for the FlyGM Reproduction

| Supplemented topic | Value for the reproduction |
|---|---|
| PFL3 turn control | The neural substrate of the turning task (angular error → turning); the subgraph should retain PFL |
| Distance/home vector | A distance-integration circuit is needed for a "reach a target point" task |
| CX persistent activity | Corresponds to FlyGM's recurrent hidden state H; the implementation of spatial working memory |
| Halteres / 3D optic flow | Attitude-stabilization inputs for the flight task |
| Loom / LC detection | The sensory pathway for obstacle avoidance / safety constraints |
| Polarized-light compass | A global reference frame, for stable heading over long distances |

> **Supplementary subgraph-sampling recommendation**: beyond the original EPG/PEN/ER/KC/DAN/MBON/hΔ, the **turning/navigation task should also retain PFL (PFL2/PFL3) and the necessary descending neurons DN**, because they are the output bottleneck of "CX computation → actual turning movement."

---

## 14. One-Sentence Summary

Fruit-fly spatial cognition goes far beyond "compass + memory": it also includes **PFL3 turning the angular difference into a sin-proportional turn (the last mile of vector navigation)**, **the FB vector accumulator encoding a home vector of direction + distance (spatial metric)**, the **DRA polarized-light sky compass (global reference frame)**, **spatial working memory maintained by CX persistent activity**, a **value-weighted direction field formed by multi-MBON competition (multi-target decision-making)**, **flight navigation supported by the haltere gyroscope and 3D optic flow**, and the **escape vector for obstacle avoidance driven by LC/LPLC2 looming detection**. Together these mechanisms constitute a **complete spatial-intelligence system implemented with a few hundred neurons, far surpassing SLAM in efficiency**-of which the PFL turning circuit and CX persistent activity are of the most direct value to FlyGM's reproduction of the turning task and to understanding its recurrent hidden state.
