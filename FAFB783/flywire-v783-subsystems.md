# FlyWire FAFB v783: An Introduction to Subsystem Partitioning

> The FlyWire FAFB v783 whole-brain connectome classifies its ~139,000 neurons at multiple levels according to their **functional and anatomical roles**. This document introduces the core **subsystem (superclass) partition**-the foundation for FlyGM node grouping, subgraph sampling, and representation analysis.
>
> Companion documents: [`flywire-fafb-v783-overview.md`](flywire-fafb-v783-overview.md), [`fafb783_flowtype.svg`](fafb783_flowtype.svg)

---

## 0. Two Orthogonal Classification Dimensions

FlyWire applies **two complementary classification systems** to neurons; they are often confused, so it is worth clarifying them first:

| Dimension | # Categories | Meaning | In FlyGM |
|---|---|---|---|
| **Flow type (information-flow type)** | **3 categories** | By direction of information flow: afferent / intrinsic / efferent | Three-way node split V_a / V_i / V_e |
| **Superclass (subsystem)** | **9 categories** | Grouping by functional-anatomical system | Grouping for representation analysis, subgraph-sampling quotas |

> **This document focuses on the 9 superclass subsystems** (what is usually meant by "FlyWire subsystems"); for the flow-type three-way split see [`fafb783_flowtype.svg`](fafb783_flowtype.svg).

---

## 1. Overview of the 9 Major Superclass Subsystems

| # | Superclass | Magnitude | Information-flow role | Core function |
|---|---|---|---|---|
| 1 | **Sensory** | thousands-tens of thousands | afferent | Receive external senses (except vision) |
| 2 | **Optic** | **>77,000** | intrinsic/afferent | Visual information processing (over half the whole brain) |
| 3 | **Visual Projection** | thousands | intrinsic | Visual bridge: optic lobes → central brain |
| 4 | **Visual Centrifugal** | hundreds | intrinsic | Feedback control: central brain → optic lobes |
| 5 | **Central** | tens of thousands | intrinsic | Integration, decision-making, navigation, memory |
| 6 | **Ascending** | hundreds-thousands | afferent | VNC (ventral nerve cord) → brain |
| 7 | **Descending** | ~1,300 | efferent | Brain → VNC, conveying motor commands |
| 8 | **Motor** | **~100+** | efferent | Drive muscles directly |
| 9 | **Endocrine** | dozens | efferent | Release hormones, regulate physiological state |

> Extreme imbalance: **Optic (>77,000)** vs. **Motor (~100)**, nearly a thousandfold difference-this is the fundamental reason subgraph sampling and representation analysis require **stratified downsampling** (see paper Appendix E).

---

## 1b. Precise Statistics by Neuron Count

> The table below gives the **neuron count and proportion** for each superclass in FlyWire FAFB v783 (based on the official FlyWire network statistics, Lin et al. 2024, ref [5]; the whole brain has approximately **139,255** neurons, with near left-right hemispheric symmetry). The exact values fluctuate slightly with proofreading/version; here we take v783 magnitudes.

| Rank | Superclass subsystem | Neuron count (approx.) | Share of whole brain | Magnitude characteristic |
|---|---|---|---|---|
| 1 | **Optic** | **~77,500** | **~55.6%** | Dominant, more than half the brain |
| 2 | **Central** | **~35,500** | ~25.5% | Second largest, the computation core |
| 3 | **Sensory** | **~18,500** | ~13.3% | Third largest, external input |
| 4 | **Visual Projection** | **~4,500** | ~3.2% | Optic → central bridge |
| 5 | **Ascending** | **~2,300** | ~1.7% | VNC → brain |
| 6 | **Descending** | **~1,300** | ~0.9% | Brain → VNC motor trunk |
| 7 | **Visual Centrifugal** | **~600** | ~0.4% | Central → optic feedback |
| 8 | **Endocrine** | **~80** | ~0.06% | Hormonal regulation |
| 9 | **Motor** | **~100** | ~0.07% | Drive muscles directly, the fewest |
| - | **Whole-brain total** | **~139,255** | 100% | - |

### Key Observations on the Count Distribution

| Observation | Data | Meaning |
|---|---|---|
| **Vision-dominated** | Optic + Visual Projection + Visual Centrifugal ≈ **59%** | Nearly 60% of all neurons serve vision |
| **Computation core** | Central ≈ 25% | A quarter for integration / decision / navigation / memory |
| **Highly asymmetric input vs. output** | Sensory classes (Optic+Sensory+VP+Ascending) ≈ 74% vs. motor-output classes (Descending+Motor) ≈ 1% | **Input-side neurons outnumber output-side ones by ~70×** |
| **Largest/smallest disparity** | Optic (~77,500) ÷ Endocrine (~80) ≈ **969×** | Spanning nearly 3 orders of magnitude |
| **Motor bottleneck** | Descending (~1,300) + Motor (~100) = ~1,400, only **1%** | Massive computation ultimately outputs through an extremely narrow motor bottleneck |

> **Core insight**: The fruit fly brain is a **"wide-input, narrow-output" funnel**-over 70% of neurons are devoted to perception (especially vision), yet only about 1% of neurons (descending + motor) turn decisions into actions. This is precisely the biological basis for FlyGM having V_a (input side) far larger than V_e (output side).

---

## 2. Detailed Introduction to Each Subsystem

### 1. Sensory - afferent

| Item | Content |
|---|---|
| **Function** | Receive all kinds of external sensory input except vision |
| **Includes** | Olfaction (antennal olfactory receptor neurons), taste, mechanosensation (touch/vibration), temperature, humidity, proprioception |
| **Information flow** | Afferent; one of the network's "input ports" |
| **FlyGM relevance** | Maps to V_a, corresponding to the proprioceptive and mechanosensory input of the paper's walking task |

### 2. Optic - the largest subsystem

| Item | Content |
|---|---|
| **Function** | Process visual information, including all visual computation layers downstream of the retina |
| **Structure** | Medulla, lobula, lobula plate, etc. |
| **Scale** | **>77,000 neurons**, more than half the whole brain-vision is extremely important to the fly |
| **Characteristics** | Highly repeated columnar structure (one circuit per "pixel"), motion detection, feature extraction |
| **FlyGM relevance** | The paper **adds binocular visual input** to the walking task, processed precisely through this system; **aggressively downsampled** during subgraph sampling (paper threshold optic 1500) |

### 3. Visual Projection (VPN)

| Item | Content |
|---|---|
| **Function** | **Project** visual information processed by the optic lobes **to the central brain** |
| **Representatives** | LC (Lobula Columnar) neurons-e.g., LPLC2 detects looming (approaching objects, key for obstacle avoidance) |
| **Role** | The information bridge from vision → decision/navigation |
| **FlyGM relevance** | The pathway by which visual landmark information enters the CX navigation circuit (upstream of ER input) |

### 4. Visual Centrifugal

| Item | Content |
|---|---|
| **Function** | **Project back to the optic lobes** from the central brain, providing top-down control/feedback |
| **Role** | Visual attention, gain modulation, state-dependent visual processing |
| **Scale** | Relatively small (hundreds) |

### 5. Central - the computation core

| Item | Content |
|---|---|
| **Function** | The whole brain's **hub for integration, decision-making, navigation, and learning/memory** |
| **Key brain regions included** | Central complex CX (EB/FB/PB/NO, spatial navigation), mushroom body MB (KC/MBON, learning and memory), lateral horn (LH), etc. |
| **Representative neurons** | EPG, PEN, ER (navigation); KC, MBON, DAN (memory) |
| **FlyGM relevance** | The bulk of V_i, carrying most of the recurrent computation; the core system of the spatial-topic documents |

### 6. Ascending - afferent

| Item | Content |
|---|---|
| **Function** | **Upload information from the ventral nerve cord (VNC) to the brain** |
| **Content conveyed** | Body state, gait feedback, high-level summaries of proprioception |
| **Role** | The ascending pathway that closes the "brain-body" sensory loop |
| **FlyGM relevance** | The pathway by which body feedback enters the brain during walking (the paper's proprioceptive feedback) |

### 7. Descending (DN) - efferent

| Item | Content |
|---|---|
| **Function** | **Send the brain's motor commands down to the VNC**; the "main thoroughfare" by which the brain controls the body |
| **Scale** | ~1,300 (few in number but extremely critical-a control bottleneck) |
| **Representatives** | Command neurons controlling walking, turning, takeoff, and escape |
| **FlyGM relevance** | A key part of V_e; the output port for "CX computation → actual movement"; **must be preserved during subgraph sampling** |

### 8. Motor - efferent, the smallest subsystem

| Item | Content |
|---|---|
| **Function** | **Innervate muscles directly**, producing actual movement |
| **Scale** | **~100+** (the fewest in the whole brain, but indispensable for motor control) |
| **Note** | Most motor neurons are in the VNC (ventral nerve cord); only head/neck-related motor neurons reside within the brain |
| **FlyGM relevance** | The core of V_e, decoded into the flybody's joint actions; **prioritized for full preservation** during subgraph sampling |

### 9. Endocrine - efferent

| Item | Content |
|---|---|
| **Function** | Release **neurohormones/neuropeptides**, regulating physiological state (hunger, rhythm, stress) |
| **Scale** | Dozens |
| **Role** | Do not control movement directly, but **modulate** the state of the entire network (e.g., hunger enhances foraging) |
| **FlyGM relevance** | A source of state-modulation signals (corresponding to the "rhythm/state modulation" in the spatial-supplement document) |

---

## 3. Information-Flow Topology of the Subsystems

```mermaid
flowchart LR
    subgraph IN[Sensory input: afferent]
        SEN["Sensory"]
        OPT["Optic<br/>>77,000"]
        ASC["Ascending<br/>(from VNC)"]
    end

    subgraph CENTRAL[Central processing: intrinsic]
        VP["Visual Projection"]
        VC["Visual Centrifugal<br/>(feedback)"]
        CEN["Central<br/>(CX/MB)"]
    end

    subgraph OUT[Motor output: efferent]
        DN["Descending<br/>~1,300"]
        MOT["Motor<br/>~100"]
        END["Endocrine<br/>(state modulation)"]
    end

    OPT --> VP --> CEN
    CEN --> VC --> OPT
    SEN --> CEN
    ASC --> CEN
    CEN --> DN --> MOT
    CEN --> END
    MOT --> BODY["Body / muscles"]
```

---

## 4. Subsystem-Count Summary

| Classification dimension | # Subsystems | Notes |
|---|---|---|
| **Superclass (functional subsystem)** | **9 categories** | The main subject of this document: sensory / optic / visual_projection / visual_centrifugal / central / ascending / descending / motor / endocrine |
| Flow type (information flow) | 3 categories | afferent / intrinsic / efferent |

> **Answering the core question**: FlyWire FAFB v783 divides neurons into **9 subsystems by superclass**; by flow type (information flow) it splits into 3 categories.

---

## 5. Significance for the FlyGM Reproduction

| Subsystem | Sampling strategy (M2 subgraph) | Paper downsampling threshold (Appendix E) |
|---|---|---|
| Optic | Aggressive downsampling (share too large) | 1500 |
| Sensory | Moderate retention | 400 |
| Central | Priority retention (navigation/memory core) | 400 |
| Ascending | Retain | 200 |
| Visual Projection | Moderate | 120 |
| Visual Centrifugal | Moderate | 120 |
| **Descending** | **Prioritize full retention** (motor trunk) | 120 |
| **Motor** | **Prioritize full retention** (fewest, most critical) | 100 |
| Endocrine | Retain a small amount | 60 |

> **The golden rule of subgraph sampling**: The **motor pathway (Descending → Motor) must be preserved completely**, the visual class (Optic) is aggressively pruned, and at least a representative of each class is kept so that representation analysis can observe functional differentiation (paper Figure 6).

---

## 6. One-Sentence Summary

FlyWire FAFB v783 divides the whole brain's ~139,000 neurons by functional-anatomical role into **9 superclass subsystems**-Sensory, Optic (the largest, >77,000), Visual Projection, Visual Centrifugal, Central (containing CX navigation + MB memory), Ascending, Descending (~1,300), Motor (~100, the smallest), and Endocrine; they are organized along the "sensory input → central processing → motor output" information flow, forming a complete sensorimotor closed loop. In the FlyGM reproduction these 9 subsystems are both the natural grouping for neural-representation analysis and the basis for M2 subgraph-sampling quotas-where the **motor trunk (Descending → Motor) must be preserved with priority, and the visual class must be aggressively downsampled**.
