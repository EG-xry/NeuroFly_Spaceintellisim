# FlyWire FAFB v783: A Comprehensive Guide

> FlyWire FAFB v783 is the **core connectome dataset** used by the FlyGM paper and by this reproduction work. This document systematically explains its origins, data organization, key fields, and how to use it.

---

## 1. Decoding the Name: What FlyWire / FAFB / v783 Each Mean

| Term | Full name | Meaning |
|---|---|---|
| **FAFB** | **F**ull **A**dult **F**ly **B**rain | An **electron-microscopy (EM) imaging dataset** of a single adult female fruit fly's whole brain (Zheng et al., 2018, *Cell*); the physical "negative" |
| **FlyWire** | - | A platform and project that performs **automated segmentation + community-crowdsourced proofreading** on top of the FAFB imagery, reconstructing the images into **neurons with connectivity relationships** |
| **v783** | materialization **version 783** | A **materialized snapshot version number** of the FlyWire data. The connectome is continuously proofread and updated; v783 is a stable version frozen at a particular point in time that can be cited reproducibly |

**In one sentence**: FAFB is the "raw EM imagery," FlyWire is the "engineering project that turns imagery into a connectome," and v783 is "the specific version snapshot we cite."

> **Why v783 is emphasized**: A neuron's `root_id` changes continuously with proofreading (merges/splits). Fixing v783 is the only way to guarantee that IDs in the neuron table, synapse table, and annotation table are aligned and that results are reproducible. The FlyGM paper (refs [1,4,28]) is built on this version.

---

## 2. The Production Chain from Imagery to Connectome

```
EM imaging (FAFB) → automated segmentation → synapse detection → community proofreading
            → cell-type / brain-region annotation → neurotransmitter prediction → materialized snapshot (v783)
```

1. **EM imaging**: Nanometer-resolution sectioning reconstructs whole-brain 3D volumetric data (Zheng 2018).
2. **Automated segmentation**: Machine learning clusters voxels into neurons (refs [7,8], synapse/segmentation detection).
3. **Synapse detection**: Automatic identification of pre- and post-synaptic sites and connections (~tens of millions to hundreds of millions of synapses).
4. **Crowdsourced proofreading**: Researchers manually correct segmentation errors on the FlyWire platform.
5. **Annotation**: Labeling of superclass, flow type, cell type, and neuropil (ref [4]).
6. **Neurotransmitter prediction**: Predicting each synapse's transmitter type from EM images (ref [28]).
7. **Materialization**: Freezing the above state into a versioned, queryable snapshot → **v783**.

---

## 3. Core Scale of the Dataset

| Metric | Magnitude | Notes |
|---|---|---|
| Total neurons | **~139,000** | Nearly complete whole-brain reconstruction |
| Total synapses | **~50 million - 130 million** | Per-synapse level, extremely large |
| Aggregated directed edges (pre-post pairs) | **~24 million** | Synapses between the same neuron pair aggregated |
| Brain regions (neuropils) | ~78 | Optic lobes, central complex, mushroom body, etc. |
| Visual-system share | optic classes **>77,000** | More than half the whole brain |
| Motor neurons | motor class **~100+** | Very few in number but critical for control |

> The extreme class imbalance (optic ~77,000 vs. motor ~100) is a key issue that must be handled during subgraph sampling and representation analysis-the FlyGM paper addresses it with **stratified downsampling** (see Appendix E).

---

## 4. The Three Core Data Tables

Reproducing FlyGM primarily uses the following three table types (v783):

### 4.1 Neuron Table (neurons)

| Field | Example | Purpose |
|---|---|---|
| `root_id` | 720575940621039744 | Unique neuron ID (version-dependent) |
| `super_class` | optic / central / sensory / motor / descending / ascending / visual_projection / visual_centrifugal / endocrine | The 9 superclasses, used for grouping and downsampling |
| `flow` | **afferent / intrinsic / efferent** | The basis for FlyGM's three-way node partition |
| `nt_type` | ACH / GABA / GLUT / SER / DA / OCT | The neuron's primary neurotransmitter |
| `cell_type` | EPG / MBON21 / ... | Fine-grained cell type |

### 4.2 Connection Table (connections)

| Field | Example | Purpose |
|---|---|---|
| `pre_root_id` | ... | Presynaptic neuron (signal sender u) |
| `post_root_id` | ... | Postsynaptic neuron (signal receiver v) |
| `syn_count` | 12 | Synapse count for this directed pair → edge-weight magnitude |
| `nt_type` | ACH | The transmitter for this connection → edge-weight **sign** |
| `neuropil` | EB / FB / ME ... | Brain region where the connection resides |

### 4.3 Neurotransmitter / Annotations (annotations)

- Transmitter prediction (ref [28]): maps each synapse/neuron to a transmitter type
- flywire_annotations: provides superclass, flow, cell type, brain-region labels, etc.

---

## 5. The Flow-Type Three-Way Split (FlyGM's Structural Foundation)

FlyWire classifies neurons into three categories by information flow-precisely the node partition of the FlyGM graph model:

| Flow type | Role | In FlyGM | Typical examples |
|---|---|---|---|
| **Afferent** | Receive external sensory input | `V_a`: observation injection points | Sensory neurons, visual input |
| **Intrinsic** | Internal information mediators within the network | `V_i`: the recurrent computation core | Most central-brain neurons |
| **Efferent** | Produce motor/glandular output | `V_e`: decoded into actions | Motor neurons, descending neurons |

```
Sensory input → [Afferent V_a] → [Intrinsic V_i large-scale recurrence] → [Efferent V_e] → Motor output
```

---

## 6. Neurotransmitters and Edge Signs (The Data Source for FlyGM Equation 1)

The v783 transmitter prediction (ref [28]) divides transmitters into:

| Category | Transmitters | FlyGM sign |
|---|---|---|
| **Excitatory** | ACh (acetylcholine), GLU (glutamate), ASP (aspartate), HIS (histamine) | **+** |
| **Inhibitory** | GABA, GLY (glycine) | **−** |
| Modulatory (no sign) | SER (serotonin), DA (dopamine), OCT (octopamine) | 0 |

Edge weight (net polarized synapse count):
```
W[v,u] = N_exc(u→v) − N_inh(u→v)
```

> This is a biological prior unique to the connectome that an MLP cannot express-it injects "excitatory/inhibitory" semantics into message passing.

---

## 7. Access Methods

| Method | Tool | Characteristics | Recommendation |
|---|---|---|---|
| **Codex download** | Web | Pre-packaged CSVs, no token needed | First choice for getting started with reproduction |
| **fafbseg-py** | Python | Wraps CAVEclient, API-friendly | See [`../refer/gemini.md`](../refer/gemini.md) |
| **CAVEclient** | Python | Low-level, most flexible | Advanced usage |

```python
# fafbseg locks to v783 (aligned with the paper)
from fafbseg import flywire
flywire.set_default_dataset("public")
syn = flywire.get_synapses(neuron_id, materialization=783)
```

---

## 8. Correspondence with the FlyGM Paper

| What FlyWire v783 provides | FlyGM usage |
|---|---|
| Neurons (nodes) | Nodes V of the graph G |
| Synaptic connections (edges + syn_count) | Edges E + weight magnitude |
| Transmitter prediction | Edge-weight sign (Equation 1) |
| Flow type | The three-way V_a / V_i / V_e partition |
| Superclass | Grouping for representation analysis (Figure 6) |
| Neuropil | Functional-circuit localization (e.g., CX, MB) |

---

## 9. Figures

White-background SVG figures generated in this folder:

| File | Content |
|---|---|
| [`fafb783_pipeline.svg`](fafb783_pipeline.svg) | The production chain from EM imagery to the v783 connectome |
| [`fafb783_dataflow.svg`](fafb783_dataflow.svg) | Data flow from the three core tables → the FlyGM graph model |
| [`fafb783_flowtype.svg`](fafb783_flowtype.svg) | The afferent/intrinsic/efferent three-way split and information flow |

---

## 10. References (matching the paper's citation numbers)

- [1] Dorkenwald et al. *Neuronal wiring diagram of an adult brain*. Nature, 2024.
- [4] Schlegel et al. *Whole-brain annotation and multi-connectome cell typing of drosophila*. Nature, 2024.
- [5] Lin et al. *Network statistics of the whole-brain connectome of drosophila*. Nature, 2024.
- [6] Zheng et al. *A complete electron microscopy volume of the brain of adult drosophila*. Cell, 2018.
- [28] Eckstein et al. *Neurotransmitter classification from EM images*. Cell, 2024.
