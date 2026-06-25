# Paper Deep Dive: *Whole-Brain Connectomic Graph Model Enables Whole-Body Locomotion Control in Fruit Fly*

**Authors**: Zehao Jin, Yaoye Zhu, Chen Zhang, Yanan Sui (Tsinghua University) | arXiv:2602.17997v3 | Project page: https://lnsgroup.cc/research/FlyGM

---

## 1. Core Idea (One-Sentence Summary)

This paper takes the **whole-brain connectome of the adult fruit fly (Drosophila)**-the actual mapped wiring diagram of every neuron in the brain-and **uses it directly as a neural network architecture**. Through deep reinforcement learning it trains a controller called **FlyGM (Fly-connectomic Graph Model)** that drives a physically simulated fruit-fly body to perform whole-body locomotion tasks such as walking, turning, and flying.

Central thesis: **the biological brain's "wiring diagram" is itself a powerful architectural prior (inductive bias)**. Instantiating the static anatomical connectivity map as a dynamic functional network is more efficient and more interpretable than hand-designed MLPs, random graphs, or standard GNNs.

---

## 2. The Scientific Problem to Solve

The paper opens by pointing out a fundamental challenge:

> How can a **static connectome** be transformed into a **dynamic functional model** capable of reproducing complex, adaptive locomotor behavior?

This requires bridging two research threads:

1. **Mechanistic modeling**: leveraging whole-brain connectivity (connectomics)
2. **Learning framework**: capable of controlling high-dimensional whole-body motion (embodied RL)

Prior connectome-constrained models were mostly limited to **specific subsystems** (e.g., the visual system, or leg-wing coordination in the ventral nerve cord) or **simple behaviors**. No one had verified whether "whole-brain connectivity can generate realistic embodied locomotor control."

---

## 3. Method - the Core of the Paper

### 3.1 Modeling the Connectome as a Directed Graph

- Graph `G = (V, E)`, where nodes `V` are neurons and edges `E` are synaptic connections.
- Borrowing the linear-dynamics perspective of the "effectome," the synaptic weight matrix `W` acts as a **fixed recurrent state-transition operator** that governs information flow.

**Neurotransmitter polarity (a key biological detail)**: based on neurotransmitter predictions from EM data, transmitters are split into two classes:

- **Excitatory** `S_exc`: acetylcholine (ACh), glutamate (GLU), aspartate (ASP), histamine (HIS)
- **Inhibitory** `S_inh`: GABA, glycine (GLY)

Edge weights are defined by the **net polarized synapse count** (Equation 1):

```
W_vu = N_exc(u,v) − N_inh(u,v)
```

This ensures that message passing `M_t = W·H_t` respects the **sign-preserving / sign-flipping** characteristic of biological signal propagation.

### 3.2 Three Neuron Classes (by FlyWire flow type)

- **Afferent neurons** `V_a`: receive external sensory input
- **Intrinsic neurons** `V_i`: mediate signals within the network
- **Efferent neurons** `V_e`: produce motor output

The three are mutually disjoint: `V = V_a ∪ V_i ∪ V_e`.

### 3.3 Forward Computation Pipeline (Algorithm 1)

At each time step:

1. **Observation encoding**: `x̃_t = Enc_θ(x_t)`, compressed to a low dimension (e.g., `d_enc=32`), Equation (3)
2. **Injection into afferent neurons**: written into the state of `V_a` via a gated mapping, Equation (4)
3. **Synaptic aggregation (message passing)**: `M_t = W·H_t`, Equation (5) - each neuron receives the weighted sum of its presynaptic partners' states
4. **Neuron state update**: a shared MLP `f_ψ`, conditioned on each neuron's trainable **intrinsic descriptor `η_v`** (which captures cellular properties absent from the connectome data, such as excitability and gain), Equation (6)
5. **Efferent decoding**: `a_t = Dec_φ(H_{t+1}[V_e])`, Equation (7)
6. The action drives the flybody model in MuJoCo, closing the sensorimotor loop

### 3.4 Two-Stage Training Pipeline

1. **Imitation learning (IL)**: initialized with trajectories from a pretrained MLP expert. Loss = KL divergence + an annealed MSE regularizer (Equation 8); the decaying `λ(t)` makes distribution matching dominate in later stages.
2. **Reinforcement learning (RL)**: fine-tuned with **PPO** to directly optimize the task reward (Equation 9); the value network is a simple MLP, with parallel rollouts + DDP distributed training.

This design balances "fast initialization from demonstration data" with "preserving the capacity for adaptive improvement."

---

## 4. Experiments and Key Conclusions

### 4.1 Four Locomotion Tasks

Three terrestrial tasks (**gait initiation, straight walking, turning**) plus one **flight** task, all run inside the flybody physics simulator. The walking tasks additionally **add binocular visual input** (left/right eye 16×16 grayscale images), achieving multimodal feedback (proprioception + mechanosensation + vision), with a final observation dimension of **1,253** and an action dimension of **59**.

### 4.2 Inductive Bias of Connectome Topology (the core evidence)

Comparison against four baselines (under a unified IL+PPO pipeline):

- **FlyGM** (connectome)
- **DP Rewiring** (degree-preserving random rewiring)
- **Erdős-Rényi random graph** (matched node/edge count)
- **MLP** (4×512 hidden layers, more parameters than FlyGM)

**Table 1 angular-error results (lower is better)**:

| Model | v=2,ψ=0 | v=3,ψ=0 | v=3,ψ=4 | v=3,ψ=7 (hardest) |
|---|---|---|---|---|
| **FlyGM** | **4.96** | **5.57** | **6.36** | **8.29** |
| DP Rewiring | 7.84 | 7.77 | 9.72 | 13.55 |
| Erdős-Rényi | 12.11 | 11.33 | 17.45 | **125.36 (catastrophic collapse)** |
| MLP | 6.76 | 7.18 | 8.85 | 13.90 |

**Key findings**:

- **The more complex the task, the larger the structural advantage of the connectome**
- During imitation learning, FlyGM **converges faster with lower loss** (Figure 3), i.e., it has **higher sample efficiency**
- Despite having more parameters, the MLP loses to FlyGM under every condition

### 4.3 Locomotion Task Performance

- **Gait initiation**: transitions from rest to a stable rhythmic gait within roughly the first 80 ms
- **Straight walking**: stable forward progression exhibiting the classic **tripod gait**-left T1/T3 and right T2 are in phase, with the contralateral side in antiphase (Appendix C)
- **Turning**: smooth curved trajectories emerge naturally through **asymmetric modulation of stride**, with no additional control rules needed
- **Flight**: acts as a high-level controller modulating the output of the **wing pattern generator (WPG)** to maintain stable flight

### 4.4 Neural Representation Analysis (Interpretability)

Using PCA to compress the multi-channel neural state into a single "representation intensity" scalar (Appendix E), information flow is visualized (Figure 6):

> **Functional segregation emerges spontaneously**: sensory, central, and motor neuron populations exhibit heterogeneous responses, while responses within the same superclass are consistent-this differentiation is driven by graph-structure constraints and is consistent with findings in experimental neuroscience.

**Control experiment**: applying the same analysis to an Erdős-Rényi random graph (Figure 8) yields **no class differentiation whatsoever**, proving that the emergent functional segregation originates from the **connectome-specific wiring** rather than from the analysis pipeline itself.

---

## 5. Ablations and Additional Comparisons (Appendix Highlights)

1. **Appendix F - SNN baseline**: spiking neural networks (LIF neurons) completely fail to learn a usable gait (angular error 94-133, one to two orders of magnitude higher than all other baselines). **Conclusion: biological plausibility at the single-neuron level cannot substitute for the structural prior at the connectome level.**

2. **Appendix G - Edge-weight and descriptor ablations** (Table 3):
   - **The connectome is the dominant prior**: even with the intrinsic descriptors removed (No Desc), every variant still outperforms all non-connectome baselines
   - **Signed edge weights provide complementary information**: under the hardest high-yaw condition, the weighted version is clearly better (8.29 vs 11.00)

3. **Appendix H - Comparison against 5 standard GNNs** (GCN/EdgeCNN/GAT/GraphSAGE/PNA, Table 4):
   - FlyGM's average reward is **334.34**, more than double that of the runner-up PNA (145.33)
   - **Key argument**: FlyGM's advantage **does not come from "graph-structured computation" per se or from the parameter budget**, but **specifically from the biological connectivity structure of the fruit-fly connectome**

---

## 6. Contribution Summary (as stated by the authors)

1. **Connectome-Structured Architecture**: the first instantiation of the whole-brain fruit-fly connectome as a dynamic graph neural controller
2. **Diverse Embodied Locomotion**: whole-body biomechanical control across tasks in a high-fidelity physics simulation
3. **Evidence of Structural Inductive Bias**: the biological connectome delivers higher sample efficiency and performance

---

## 7. Limitations and Future Directions

1. Biological fidelity could be improved with more complete connectome data (updated synapse detection, cell-type / sex-specific annotations)
2. Compared with an MLP, **single-step computation is slower and memory usage is higher**
3. Needs to be extended to behaviors beyond locomotion to more comprehensively test the generality of connectome-based control

---

## 8. Assessment and Insights

**The most valuable point of this paper lies in a paradigm shift**:

- **Traditional view**: the connectome is a "static anatomical map," and neural network architectures are designed by hand or searched via NAS.
- **This paper's claim**: the **biological wiring diagram, polished by hundreds of millions of years of evolution, is itself a high-quality architectural prior** that can be "used directly off the shelf"-providing a **biological anchor point** for neural architecture search.

**Methodological cleverness**:

- Treating the connectome weight matrix `W` as a **fixed recurrent operator** (not training `W`), and training only the encoder, decoder, intrinsic descriptors `η_v`, and update MLP `f_ψ`. This both preserves the biological structure and grants enough learnable degrees of freedom.
- Assigning signs to edges via **neurotransmitter polarity**, injecting the biological excitation/inhibition semantics into message passing-this is a connectome-specific prior that an MLP cannot express.

**The most rigorous experimental design** progressively rules out alternative explanations:

- Degree-preserving rewiring → rules out "is it just the degree distribution?"
- Random graph → rules out "would any random graph do?"
- A larger MLP → rules out "is it just the parameter count?"
- Standard GNNs → rules out "is it graph computation itself?"
- Random-graph representation control → rules out "is the functional segregation an artifact of the analysis pipeline?"

Each layer of control precisely attributes the credit to **"the specific wiring of the fruit-fly connectome,"** making the argument chain very solid.

**Potential criticisms**:

- The expert trajectories come from a pretrained MLP, so FlyGM is essentially "distillation + fine-tuning," and its ceiling may be limited by the expert policy
- The "emergent functional segregation" explanation is somewhat qualitative, lacking quantitative alignment with real fruit-fly neural recordings
- The high computational cost and the choice to keep `W` fixed (untrained) may limit expressiveness, a point the paper does not explore in depth

Overall, this is a **pioneering work bridging neuromechanics and embodied intelligence**, providing a computable research platform for "more naturally aligned intelligent systems (nature-aligned AI)."
