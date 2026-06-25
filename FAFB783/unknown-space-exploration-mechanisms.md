# The Fruit Fly Facing Unknown Space: Neural Processing from "First Entry" to "Building Cognition"

> This document focuses on one specific and crucial cognitive scenario: **how the brain processes spatial information from scratch when a fruit fly enters a completely unfamiliar space for the first time, with no prior memory whatsoever**.
>
> This is **complementary to, but distinct from**, the earlier topic of "navigating by recalling existing spatial memory" ([`spatial-neurons-and-mechanisms.md`](spatial-neurons-and-mechanisms.md))-the former is "reading an existing map," while this document is about "**building a map starting from a blank sheet**."
>
> Data foundation: the FlyWire FAFB v783 whole-brain connectome.

---

## 0. The Core Question: With No Memory, What Does the Brain Rely On?

When the fly first enters an unknown space, it has **no synaptic memory whatsoever about this environment** (no corresponding KC→MBON weakened weights in the MB). The brain now faces three fundamental tasks:

| Task | Meaning | Responsible region |
|---|---|---|
| **① Establish a reference frame** | "Which way am I facing?"-there must first be an internal directional baseline | CX ellipsoid body EB |
| **② Active sampling** | "What is here?"-actively explore through movement, gathering information | CX + motor system |
| **③ Real-time mapping** | "Store what I see"-write landmarks/paths into memory while walking | MB + CX |

Key insight: **exploration is not passive reception but "active inference"**-the fly actively generates sensory input through its own movement, then uses that input to anchor its internal state. This is an **active-inference process within a sensorimotor closed loop**.

---

## Part One: Stage One - the "Cold Start" of the Internal Reference Frame

### 1.1 Spontaneous Initialization of the Compass (the Birth of the Bump)

When the fly first enters an unknown space, **the EPG activity bump in the EB does not come from the outside world but forms spontaneously within the network**.

| Mechanism | Explanation |
|---|---|
| **Intrinsic dynamics of the ring attractor** | The ring attractor network formed by EPG neurons will, even without external input, spontaneously condense a bump due to **local excitation + global inhibition** |
| **Arbitrary initial phase** | On first entry, **the angle at which the bump rests is arbitrary**-the "heading" it represents at this moment is an **internally agreed zero point**, not yet bound to the outside world |
| **Δ7 global inhibition** | The Δ7 neurons in the PB provide global ring inhibition, ensuring there is only **a single** bump around the ring (not multiple), preserving representational uniqueness |

> The essence of this step: **there must first be an internal coordinate system (even one with a random phase) before one can speak of "heading."** The brain cannot wait for the environment to tell it the direction; it must first establish a baseline of its own.

### 1.2 At This Point "Heading" Is Still Only Relative

- Just after startup, the bump's angle **corresponds only to the internal coordinate system**, not yet linked to "north/south/east/west" or "landmark A is on my left."
- The subsequent exploration is precisely about binding this **internal phase** to **external landmarks/motion**.

---

## Part Two: Stage Two - Active Exploration and Multimodal Information Collection

The fly does not wait in place; it **moves actively** to sample the environment. This stage is the core of "unknown-space processing."

### 2.1 Self-Motion Drives the Bump (Path Integration Comes First)

Even before any landmark is clearly seen, as soon as the fly starts walking/turning, the **PEN neurons** go to work first:

```mermaid
flowchart LR
    A["Fly turns head/body"] --> B["Visual flow +<br/>vestibular/mechanosensation"]
    B --> C["PEN activated"]
    C --> D["Asymmetric push of<br/>the EPG bump"]
    D --> E["Bump phase updates<br/>with the turn"]
```

| Point | Explanation |
|---|---|
| **Angular-velocity integration** | PEN integrate instantaneous turning velocity into cumulative heading change, and the bump rotates accordingly |
| **Independent of landmarks** | This step relies purely on self-motion (proprioception/visual flow) and works in darkness or in a brand-new environment |
| **Odometer prototype** | Combined with speed information, path integration of "how far walked, how much turned" begins-the basis for constructing a spatial metric |

### 2.2 The "First Binding" of Visual Landmarks (the Critical Learning Moment)

When the fly sees a stable visual feature during exploration (e.g., a bright spot, a vertical line), the **ER neurons** convey it to EPG, and a **first Hebbian binding** occurs:

| Step | Mechanism |
|---|---|
| **① ER encodes landmark bearing** | ER neurons respond to visual features at specific bearings in the environment |
| **② The current bump phase and the landmark co-activate** | At this moment the bump is at some phase and ER fires to some landmark; the two are **simultaneously active** |
| **③ Hebbian plasticity ("fire together, wire together")** | The ER→EPG synapses are strengthened/reshaped, **welding "this landmark" to "this internal phase"** |
| **④ Reference frame anchored** | The internal coordinate system is now pinned to an external landmark-the compass is upgraded from "relative" to "absolute" |

> **This is the single most critical step in unknown-space processing**: through **plasticity from the first co-activation**, the originally arbitrary internal phase is aligned to a real-world landmark. Thereafter, even if the visual scene shifts, the compass can use this binding to recalibrate.

### 2.3 Multimodal Fusion: Information-Flow Convergence During Exploration

In unknown space the fly simultaneously integrates multiple information streams to reduce uncertainty:

| Information source | Neural pathway | Function |
|---|---|---|
| **Visual landmarks** | optic lobes → ER → EPG | Provide absolute bearing anchors |
| **Optic flow / motion vision** | optic lobes → PEN | Estimate own turning/translation |
| **Proprioception/mechanosensation** | sensory neurons → ascending → CX | Internal feedback of gait and turning |
| **Wind/odor** (if present) | antennae → olfactory pathway | Additional directional cues |

> The essence of exploration is to **use movement to actively manufacture alignable multimodal cues**, then use plasticity to integrate them into CX's unified heading representation.

---

## Part Three: Stage Three - Mapping While Exploring (Real-Time Memory Writing)

While exploring, the fly begins to write "what is where" into the MB, preparing for the next revisit.

### 3.1 Sparse Encoding of a New Environment (KC Generates an "Environmental Fingerprint")

| Mechanism | Explanation |
|---|---|
| **KC sparse firing** | On entering a new scene, only a small handful of the tens of thousands of KC in the mushroom body are activated, forming a **sparse encoding unique to that space** (like a hash/feature vector) |
| **High capacity, low interference** | Sparsity ensures the encodings of different spaces barely overlap, so **a new environment does not overwrite old memories** |

### 3.2 The "Pending Write" State of Exploration-Phase Memory

- On first entry, because there is **no reward/punishment signal yet (DAN not strongly activated)**, the KC→MBON synaptic weights mostly remain at their initial state-**the memory is "neutral/unlabeled."**
- Once food (reward) or danger (punishment) is encountered during exploration, **DAN dopamine** is triggered and applies **LTD to the currently active KC→MBON synapses**, etching "this location = good/bad" into the weights.
- That is, in unknown space the **memory write is event-driven**: an "environmental fingerprint (KC)" is continuously generated first, and only upon encountering a meaningful event is it "stamped (DAN)."

### 3.3 Switching Between Exploration and Exploitation

| State | Behavior | Neural signature |
|---|---|---|
| **Exploration (unknown)** | Wide-ranging sampling, frequent turning, sensitive to novel stimuli | DAN baseline activity, KC continuously generating new fingerprints, no strong MBON bias |
| **Exploitation (known)** | Goal-directed, walking familiar routes | MBON output imbalance drives approach, FB gives a definite vector |

> Processing a new space leans toward "exploration" early on, gradually transitioning to "exploitation" as landmark binding and memory accumulate.

---

## Part Four: The Overall Closed Loop - the Complete Data Flow of Unknown-Space Processing

```mermaid
flowchart TB
    subgraph CX["Direction line (CX)"]
        direction LR
        L1["Visual landmark (new)"] --> OPTIC["optic lobes"] --> ER["ER"]
        ER -->|"Hebbian first binding"| EPG["EPG (EB bump)"]
        SM["Self-motion"] --> PEN["PEN"]
        PEN -->|"asymmetric push<br/>(path integration)"| EPG
    end

    subgraph MB["Memory line (MB)"]
        direction LR
        EF["Environmental features"] --> KC["KC (sparse fingerprint)"]
        KC -->|"on reward/punishment<br/>DAN → LTD"| MBON["MBON (pending write)"]
    end

    CX --> MOTOR["Turn/gait adjustment"]
    MB --> MOTOR
    MOTOR --> VIEW["Change viewpoint"]
    VIEW --> NEWOBS["Generate new sensory input"]
    NEWOBS -.->|"loop: movement→sensation→update internal state"| L1
    NEWOBS -.-> SM
    NEWOBS -.-> EF
```

**Three parallel processing lines**:
1. **Direction line (CX)**: bump cold start → PEN path integration → ER first binding → absolute heading established
2. **Memory line (MB)**: KC continuously generates environmental fingerprints → event-driven DAN write
3. **Motor line**: active exploration produces new viewpoints, closing the loop that keeps the first two lines updating

---

## Part Five: Verifying This Mechanism from the v783 Connectome

The circuits of unknown-space processing can all be verified in FlyWire v783:

```python
from fafbseg import flywire
flywire.set_default_dataset("public")
flywire.set_default_annotation_version('v2.0.0')

# 1) Verify the ER → EPG plasticity-binding pathway (visual anchoring)
er = flywire.search_annotations("type: ER") # Ring neurons
epg = flywire.search_annotations("type: E-PG")
# Check whether ER's downstream projects to EPG
out = flywire.get_outputs(er['root_id'].iloc[0], details=True)

# 2) Verify PEN's asymmetric connections to the two sides of EPG (path integration)
pen = flywire.search_annotations("type: PEN")

# 3) Verify Δ7 global inhibition (ensuring a single bump)
delta7 = flywire.search_annotations("type: Delta7") # PB neurons
```

| Mechanism | Verifiable connection | Neurons |
|---|---|---|
| Compass cold start | EPG ring interconnection + Δ7 global inhibition | EPG, Δ7 |
| Path integration | PEN asymmetric connection to two sides of EPG | PEN, PEG |
| First visual binding | ER → EPG (source in optic lobes) | ER, EPG |
| Environmental fingerprint | Fan-out connections from projection neurons → KC | PN, KC |
| Event write | DAN → KC/MBON junction | DAN, MBON |

---

## Part Six: Significance for FlyGM Reproduction and Embodied Intelligence

### 6.1 Why This Matters for FlyGM

When FlyGM's virtual fly starts out in a **newly initialized environment/task**, it essentially faces an "unknown-space cold start":

| Biological mechanism | FlyGM counterpart |
|---|---|
| Bump cold start (internal reference frame) | Initialization of the recurrent hidden state H (cleared at sequence start, internal representation built up step by step) |
| PEN path integration | The connectome recurrent dynamics' cumulative encoding of self-motion |
| ER first visual binding | The **binocular visual input** added to the walking task is injected via afferents and aligned by network learning |
| Exploration→exploitation switch | The two-stage training of IL (imitating the expert = exploiting priors) + PPO (exploration to improve) |

> The paper's **two-stage IL+PPO** corresponds exactly to the biological "first have priors, then actively explore and optimize": IL is like "recalling existing motor memory," and PPO is like "actively exploring in a new task."

### 6.2 Inspiration for Embodied Intelligence

- **Active inference > passive perception**: the fly uses movement to actively manufacture alignable input, suggesting that an RL agent should **actively explore to reduce spatial uncertainty** (echoing the intrinsic-goals study on the virtual zebrafish, ref [15]).
- **Sparse encoding + event-driven writing**: a high-capacity, interference-resistant memory scheme, instructive for continual learning.
- **Mapping with a few hundred neurons**: an energy/compute efficiency far surpassing SLAM, a direct demonstration of the value of connectome priors.

---

## Part Seven: Figures

| File | Content |
|---|---|
| [`unknown_space_exploration.svg`](unknown_space_exploration.svg) | Timing and circuit diagram of the three stages of unknown-space processing (cold start → active exploration → real-time mapping) |

---

## Part Eight: One-Sentence Summary

When a fruit fly enters an unknown space for the first time, the brain **first spontaneously condenses a compass bump of arbitrary phase in the ellipsoid body EB (cold-starting the internal reference frame)**, then through **active movement** has **PEN perform path integration** to drive the bump's rotation, and upon encountering a stable visual landmark, the **first Hebbian binding of ER→EPG** anchors the internal phase to the external world (upgrading from relative to absolute heading); meanwhile, the **mushroom-body KC continuously generates a sparse "fingerprint" of that environment**, and once a reward/punishment event is encountered, **DAN dopamine triggers LTD to write the memory**. The whole process is an active-inference closed loop of **movement → sensation → update internal state**-using a few hundred neurons, event-driven, to "build a reusable spatial map from a blank sheet." Its efficiency is precisely the core value of the connectome prior that the FlyGM reproduction seeks to draw on.
