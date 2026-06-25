# Which Subsystems Is Spatial Function Distributed Across?

> This document maps the fruit fly's **spatial-cognition functions** (heading, navigation, path integration, spatial memory, vector turning, obstacle avoidance) onto the **9 superclass subsystems** of FlyWire FAFB v783, answering "which subsystems actually carry out this thing called space."
>
> Companion documents: [`flywire-v783-subsystems.md`](flywire-v783-subsystems.md), [`spatial-neurons-and-mechanisms.md`](spatial-neurons-and-mechanisms.md), [`spatial-mechanisms-supplement.md`](spatial-mechanisms-supplement.md)

---

## 0. The One-Sentence Answer

Spatial function is **mainly concentrated in the `Central` (central-brain) subsystem** (the core of the core), and is accomplished cooperatively by **`Optic` + `Visual Projection` (visual input), `Sensory` + `Ascending` (self-motion/proprioceptive input), and `Descending` + `Motor` (motor output)**. **Space is not the function of a single subsystem but a cross-subsystem pathway running through "input → central computation → output."**

---

## 1. Overview Table of Spatial Function Across Subsystems

| Subsystem | Spatial-function role | Key spatial neurons/structures | Importance |
|---|---|---|---|
| **Central** | **Spatial-computation core** | CX (EB/FB/PB/NO): EPG/PEN/ER/PFL/hΔ; MB: KC/DAN/MBON | Decisive |
| **Optic** | Visual spatial-cue processing | Motion detection, optic flow, landmark feature extraction | High |
| **Visual Projection** | Vision→navigation bridge | LC neurons, visual landmarks into CX, looming (LPLC2) | High |
| **Sensory** | Multimodal spatial cues | Mechanosensation, wind direction, polarized light (DRA) | Medium-high |
| **Ascending** | Self-motion feedback | Gait/proprioception upload, for path integration | Medium-high |
| **Descending** | Spatial-command output | Turn/navigation DN, CX→VNC turn commands | Decisive (output) |
| **Motor** | Spatial-behavior execution | Drive legs/wings to turn and approach | Essential (terminal) |
| **Visual Centrifugal** | Visual spatial-attention control | Feedback regulation of optic-lobe gain | Auxiliary |
| **Endocrine** | State modulation of spatial behavior | Hunger/rhythm affect navigation strategy | Modulatory |

> **Core**: The "brain" of spatial function is in **Central**, but it must be fed cues by the visual/sensory subsystems and output actions through the descending/motor subsystems-it is **full-chain collaboration**.

---

## 2. Decomposing the "Three Elements of Spatial Cognition" to Subsystems

### 2.1 Heading Encoding ("Which way am I facing?") → Mainly in Central

| Stage | Subsystem | Neuron |
|---|---|---|
| Heading bump (compass) | **Central** (CX-EB) | EPG |
| Visual landmark anchoring | **Visual Projection** → **Central** | ER (receives landmarks from the optic lobes) |
| Polarized-light global compass | **Sensory** (DRA) → **Central** | polarized-light pathway → EB |
| Path-integration update | **Ascending/Sensory** → **Central** | PEN (using self-motion signals) |

### 2.2 Spatial Memory ("What is where?") → Mainly in Central

| Stage | Subsystem | Neuron |
|---|---|---|
| Environmental sparse encoding | **Central** (MB) | KC |
| Reward/punishment write | **Central** (MB) | DAN |
| Memory output | **Central** (MB) | MBON |

### 2.3 Vector Navigation and Output ("How to get there?") → Central → Descending → Motor

| Stage | Subsystem | Neuron |
|---|---|---|
| Target-vector computation | **Central** (CX-FB) | hΔ |
| Angular difference → turning | **Central** (CX-PB) | PFL2/PFL3 |
| Turn command downlink | **Descending** | turn DN |
| Execute the turn | **Motor** | leg/wing motor neurons |

---

## 3. Spatial Information Flow: the Complete Cross-Subsystem Pathway

```mermaid
flowchart LR
    subgraph IN[Input subsystems]
        OPT["Optic<br/>vision/optic flow"]
        VP["Visual Projection<br/>landmark projection"]
        SEN["Sensory<br/>polarized light/mechanosensation"]
        ASC["Ascending<br/>self-motion feedback"]
    end

    subgraph CEN["Central (spatial-computation core)"]
        direction TB
        ER["ER visual anchoring"] --> EPG["EPG compass bump"]
        PEN["PEN path integration"] --> EPG
        KC["KC environmental fingerprint"] --> MBON["MBON memory"]
        DAN["DAN write"] --> MBON
        MBON --> FB["hΔ target vector"]
        EPG --> PFL["PFL3 angular difference → turning"]
        FB --> PFL
    end

    subgraph OUT[Output subsystems]
        DN["Descending<br/>turn command"]
        MOT["Motor<br/>leg/wing execution"]
    end

    OPT --> VP --> ER
    SEN --> EPG
    SEN --> KC
    ASC --> PEN
    PFL --> DN --> MOT --> BODY["Body turns/approaches"]
    BODY -.feedback.-> ASC
```

---

## 4. Why Spatial Function Is "Concentrated in Central"

| Reason | Explanation |
|---|---|
| **CX is in Central** | The central complex (EB/FB/PB/NO)-compass, path integration, vector navigation are all here, a substructure of Central |
| **MB is in Central** | The mushroom body-the hub of spatial-memory writing/retrieval, also part of Central |
| **Integration hub** | Central receives input from all sensory subsystems, integrates them, and issues motor commands-spatial decision-making naturally occurs at the integration layer |
| **Numerical support** | Central has ~35,500 neurons (~25%), enough compute to carry complex spatial computation |

> This also explains why [`flywire-v783-subsystems.md`](flywire-v783-subsystems.md) lists Central as the "computation core"-**spatial cognition is one of Central's most important functions**.

---

## 5. Significance for the FlyGM Reproduction

### 5.1 The Subgraph for Spatial Tasks Must Span Subsystems

If the reproduction involves spatial/navigation/turning tasks, subgraph sampling **cannot retain only Central**; it must guarantee the complete pathway:

| Subsystem | Spatial-task retention strategy |
|---|---|
| **Central** | Priority retention of CX (EB/FB/PB) + MB-related neurons |
| **Visual Projection** | Retain ER upstream, LC (landmark/looming) |
| **Optic** | Retain the necessary visual processing (the paper's binocular visual-input pathway), downsample the rest |
| **Sensory** | Retain polarized light/mechanosensation |
| **Ascending** | Retain (path integration needs self-motion feedback) |
| **Descending** | Must retain turn DN (output bottleneck) |
| **Motor** | Must retain (the execution terminal) |

### 5.2 Correspondence with Paper Tasks

| FlyGM task | Spatial-subsystem pathway involved |
|---|---|
| **Turning** (v=3, ψ=10) | Central (EPG+PFL3) → Descending → Motor |
| **Walking with vision** | Optic → Visual Projection → Central (ER→EPG) |
| **Stable straight walking** | Ascending → Central (PEN path integration) → Descending |

> The paper **adds binocular visual input** to the walking task, which essentially activates this visual-spatial pathway: **Optic → Visual Projection → Central**.

---

## 6. One-Sentence Summary

The fruit fly's spatial function is **at its core concentrated in the `Central` (central-brain) subsystem**-the central complex CX (heading, path integration, vector navigation) and the mushroom body MB (spatial memory) are both within it; but spatial cognition is a **cross-subsystem full-chain pathway**: `Optic`/`Visual Projection` provide visual landmarks, `Sensory` (including DRA polarized light)/`Ascending` provide self-motion and multimodal cues, `Central` performs the core computation, `Descending`→`Motor` output the turning action, and `Visual Centrifugal`/`Endocrine` handle attention and state modulation. Therefore, when FlyGM reproduces spatial tasks, subgraph sampling must **preserve this complete pathway along "visual/sensory input → Central computation → descending/motor output,"** rather than taking only a single subsystem.
