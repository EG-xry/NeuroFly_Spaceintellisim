# FlyGM Paper Reproduction Plan

> This document consolidates three prior planning docs: the full reproduction plan, the Apple M2 adaptation, and the hybrid local + cloud GPU strategy.
>
> Reproduction target: *Whole-Brain Connectomic Graph Model Enables Whole-Body Locomotion Control in Fruit Fly* (FlyGM, arXiv:2602.17997v3)
>
> Build a graph neural controller from the fruit fly whole-brain connectome (FlyWire), train it with IL + PPO, and drive the flybody physics simulation to perform walking / turning / flight.

---

## 0. Overall Roadmap (4 Milestones)

| Milestone | Content | Acceptance Criteria |
|---|---|---|
| **M1 Environment & Data** | Get the flybody simulation running + download/parse the FlyWire connectome | Can roll out the expert MLP; can build a sparse graph `W` with signed weights |
| **M2 Model Implementation** | Implement the FlyGM forward pass (Algorithm 1) | Single-step forward produces correct action dimensions (walking 59 / flight 12) |
| **M3 Training Pipeline** | Two-stage IL (distillation) + PPO | Walking task Eval KL converges; can stand up and start walking |
| **M4 Experiments & Comparisons** | 4 baselines + ablations + representation analysis | Reproduce the Table 1 trend: FlyGM < MLP < Rewired < ER |

---

## 1. Environment Setup

### 1.1 Hardware & Software

- **GPU**: The paper uses an NVIDIA A100 80GB (the connectome has ~130k neurons + sparse edges; GPU memory is the bottleneck). To get started, a single A100/40GB or a smaller connectome subset works.
- **CPU**: Multi-core (for parallel rollout).
- **OS**: Linux (friendly to MuJoCo / flybody).

### 1.2 Dependency Stack

```bash
# Core
conda create -n flygm python=3.10 -y
conda activate flygm

# Physics simulation
pip install mujoco # MuJoCo physics engine
pip install flybody # Fruit fly whole-body simulation (Vaxenburg et al. 2025, ref [3])
                            # If there is no pip package, install from the official repo source
pip install dm_control gymnasium

# Deep learning
pip install torch torchvision # PyTorch
pip install pytorch-lightning # Distributed training for the IL stage
pip install torch_geometric # GNN baseline (Section H comparison)
pip install spikingjelly # SNN baseline (Section F comparison)

# Connectome data processing
pip install pandas numpy scipy networkx
pip install fafbseg caveclient # FlyWire data access (optional)

# Visualization
pip install matplotlib seaborn
```

### 1.3 Key External Resources

1. **flybody** physics model + pretrained MLP expert policy + real fruit fly motion-capture dataset (ref [3])
2. **FlyWire FAFB v783** connectome data (ref [1,4]):
   - Neuron table (with superclass and flow type annotations)
   - Synaptic connection table (presyn→postsyn, synapse counts)
   - Neurotransmitter predictions (ref [28], used for the excitatory/inhibitory polarity of edges)

---

## 2. Data Preparation (M1)

### 2.1 Parsing the FlyWire Connectome

```
Goal: build the directed weighted graph G=(V,E) and the signed weight matrix W
```

**Steps**:

1. **Load the neuron node table** → obtain `|V|` neurons, recording for each neuron:
   - `flow_type` ∈ {afferent, intrinsic, efferent}
   - `superclass` (sensory/ascending/optic/central/visual_projection/visual_centrifugal/descending/motor/endocrine)
2. **Partition into three node sets**:
   - `V_a` = afferent (receives sensory input)
   - `V_i` = intrinsic
   - `V_e` = efferent (emits motor commands)
3. **Build signed edge weights** (paper Equation 1):
   - For each directed edge `u→v`, bucket synapses by neurotransmitter type:
     - Excitatory `S_exc` = {ACh, GLU, ASP, HIS}
     - Inhibitory `S_inh` = {GABA, GLY}
   - `W[v,u] = N_exc(u,v) − N_inh(u,v)`
4. **Store as a sparse matrix** (`scipy.sparse.csr` or `torch.sparse`), because the graph is extremely sparse; you must never use a dense matrix (130k×130k).

```python
# pseudocode
import scipy.sparse as sp

def build_signed_W(synapse_df, nt_pred, n_neurons, id2idx):
    rows, cols, data = [], [], []
    for (pre, post), grp in synapse_df.groupby(['pre_id', 'post_id']):
        n_exc = grp[grp.nt.isin(['ACH','GLU','ASP','HIS'])].count_syn.sum()
        n_inh = grp[grp.nt.isin(['GABA','GLY'])].count_syn.sum()
        w = n_exc - n_inh
        if w != 0:
            rows.append(id2idx[post]) # W[v,u]: row = postsynaptic v
            cols.append(id2idx[pre]) # col = presynaptic u
            data.append(w)
    return sp.csr_matrix((data, (rows, cols)), shape=(n_neurons, n_neurons))
```

### 2.2 Collecting Expert Trajectories (IL Dataset)

1. Use the pretrained MLP expert policy provided by flybody to roll out on the corresponding real fruit fly biological trajectories.
2. **Filter**: keep only successful episodes with >100 steps.
3. Save as synchronized **observation-action time series** (including the expert's output Gaussian parameters `μ_s, σ_s`, which IL distillation needs).

### 2.3 Observation/Action Definitions (paper Appendix B)

**Walking task** (observation 1253-dim):
- Default flybody proprioception/exteroception 741-dim: accelerometer (3), gyro (3), velocimeter (3), world z-axis (3), actuator activations (59), appendage pose (21), force sensors (18), joint position (85) + velocity (85), tactile contacts (6), reference displacement (195), root quaternion (260)
- **Added binocular vision**: left/right eye cameras 32×32×3 RGB → downsampled to two 16×16 grayscale images
- Action 59-dim (adhesion, head/abdomen movement, all leg joints)

**Flight task** (observation 104-dim):
- Accelerometer (3), gyro (3), velocimeter (3), world z-axis (3), joint position (25) + velocity (25), reference displacement (18), root quaternion (24)
- Action 12-dim (instantaneous wing torque, head/abdomen angle, WPG frequency modulation)

---

## 3. Model Implementation (M2)

### 3.1 FlyGM Core Components

```python
import torch, torch.nn as nn

class FlyGM(nn.Module):
    def __init__(self, W, V_a, V_e, n_neurons,
                 obs_dim, act_dim, C=32, D=16, d_enc=32,
                 n_mp_layers=4):
        super().__init__()
        self.register_buffer_sparse('W', W) # fixed sparse operator, not trained
        self.V_a, self.V_e = V_a, V_e
        self.C = C

        # Input normalization (online running mean/var)
        self.norm = RunningNorm(obs_dim)
        # Encoder: obs -> low-dim -> ReLU
        self.enc = nn.Sequential(nn.Linear(obs_dim, d_enc), nn.ReLU())
        # Injection gate (W_g, b_g), Equation (4)
        self.gate = nn.Linear(C + d_enc, C)
        # Trainable intrinsic descriptor η ∈ R^{|V|×D}
        self.eta = nn.Parameter(torch.randn(n_neurons, D) * 0.01)
        # Shared update MLP f_ψ, Equation (6): [M||η] -> C
        self.f_psi = nn.Sequential(
            nn.Linear(C + D, C), nn.ReLU(), nn.Linear(C, C))
        # Decoder: efferent state -> action μ, σ
        self.dec_mu = nn.Sequential(nn.Linear(len(V_e)*C, 256),
                                     nn.ReLU(), nn.Linear(256, act_dim))
        self.dec_std = nn.Sequential(nn.Linear(len(V_e)*C, 256),
                                     nn.ReLU(), nn.Linear(256, act_dim),
                                     nn.Softplus())
        self.n_mp = n_mp_layers

    def forward(self, x, H):
        # x: [B, obs_dim], H: [B, |V|, C] (recurrent hidden state)
        x = self.norm(x)
        x_enc = self.enc(x) # Equation (3)
        # Inject afferent, Equation (4)
        Ha = H[:, self.V_a, :]
        inj = torch.cat([Ha, x_enc.unsqueeze(1).expand(-1, len(self.V_a), -1)], -1)
        H[:, self.V_a, :] = torch.tanh(self.gate(inj))
        # Multi-layer message passing
        for _ in range(self.n_mp):
            M = torch.sparse.mm(self.W, H.reshape(...)) # Equation (5) M=W·H
            Hcat = torch.cat([M, self.eta.expand(B, -1, -1)], -1)
            H = self.f_psi(Hcat) # Equation (6)
        # Decode efferent, Equation (7)
        He = H[:, self.V_e, :].reshape(B, -1)
        mu, std = self.dec_mu(He), self.dec_std(He) + 1e-4
        return mu, std, H
```

> **Implementation notes**:
> - `W` is a **fixed buffer** (no gradient); only `enc / gate / eta / f_psi / dec` are trained.
> - You must use `torch.sparse.mm`, otherwise GPU memory blows up.
> - `H` is the recurrent hidden state maintained across time steps, propagated continuously during rollout; it is zeroed at the start of each sequence.
> - Number of message-passing layers is 4 (the paper's configuration).

### 3.2 Configuration (paper Appendix A.3)

| Item | Walking | Flight |
|---|---|---|
| Observation dim | 1253 | 104 |
| Action dim | 59 | 12 |
| Learning rate | 1e-4 | 1e-5 |
| Node channels C | 32 | 32 |
| Message-passing layers | 4 | 4 |

---

## 4. Training Pipeline (M3)

### 4.1 Stage One: Imitation Learning (Distillation)

**Loss function** (paper Equation 8):

```
L_t = D_KL( N(μ_t, σ_t²) || N(μ_s, σ_s²) )
      + λ(t) · [ ||μ_s − μ_t||² + α·||logσ_s − logσ_t||² ]
```

- `(μ_s, σ_s)`: expert policy output; `(μ_t, σ_t)`: FlyGM output
- `λ(t)` decays over training (so KL dominates the distribution matching later on); the paper's SNN section gives a reference weight `max(0, 10(1−step/100))`
- Use **PyTorch Lightning** for distributed training

```python
def il_loss(mu_t, std_t, mu_s, std_s, step, alpha=1.0):
    kl = kl_gaussian(mu_t, std_t, mu_s, std_s)
    lam = max(0.0, 10 * (1 - step / 100))
    mse = (mu_s - mu_t).pow(2).sum(-1) + alpha * (std_s.log() - std_t.log()).pow(2).sum(-1)
    return (kl + lam * mse).mean()
```

**Optimizer**: AdamW + `ReduceLROnPlateau` (factor 0.5, patience 5, based on validation loss) + gradient clipping.

### 4.2 Stage Two: PPO Fine-tuning

**Objective** (paper Equation 9, standard PPO clip):

```
L_PPO = E[ min(r_t·Â_t, clip(r_t, 1±ε)·Â_t) ]
        − c_v·(V_θ(s_t) − R_t)² # value loss
        + c_e·H[π_θ(·|s_t)] # entropy regularization
```

- `r_t = π_θ(a|s) / π_θ_old(a|s)`, `Â_t` uses GAE
- **Value network**: a simple MLP
- Wrap the MuJoCo environment in a gym interface, use **parallel rollout** to boost throughput, and **DDP** for distributed training
- Initialize with the IL-trained policy to preserve the connectome inductive bias

### 4.3 Recommended Training Order

1. First run only **straight walking** (v=3, ψ=0) to get the full pipeline working
2. Then extend to gait initiation and turning (v=3, ψ=4/7)
3. Finally tackle the flight task (note WPG residual control: the policy learns corrections to a nominal wingbeat template)

---

## 5. Experiments & Comparisons (M4)

### 5.1 The Four Core Baselines (reproducing Table 1)

| Baseline | Construction | Expected Result |
|---|---|---|
| **FlyGM** | Real connectome + signed weights | Best (lowest angle error) |
| **DP Rewiring** | Randomly rewire edges preserving each node's in/out degree | Medium, degrades at high yaw |
| **Erdős-Rényi** | Random graph matching node/edge count | Catastrophic collapse at high yaw |
| **MLP** | 4×512 hidden layers (more parameters than FlyGM) | Suboptimal, more params but loses |

> For non-connectome graph baselines: **all edges set to unweighted (unit strength)**, relying on the trainable `η` + sum aggregation to capture structure (paper basis: GIN [32]). All graph models use a unified latent dim of 32.

**Validation metric**: angle error (degrees), evaluated under the four conditions (v=2,ψ=0)/(v=3,ψ=0)/(v=3,ψ=4)/(v=3,ψ=7), with mean±std over multiple seeds.

### 5.2 Ablations (reproducing Appendix G, Table 3)

- **Edge weights**: Weighted vs Unweighted (all set to unit strength)
- **Intrinsic descriptor**: Full per-neuron vs Shared (shared within the same superclass) vs No Desc (removed)
- Verify two conclusions: (1) connectome topology is the dominant prior; (2) signed edge weights provide complementary information at high yaw (8.29 vs 11.00)

### 5.3 Additional Comparisons

- **SNN baseline** (Appendix F): SpikingJelly LIF neurons (τ=2.0, arctan surrogate gradient), structure mirroring the MLP with only the activation swapped. Expected: fails to learn a gait.
- **Standard GNN** (Appendix H): GCN/EdgeCNN/GAT/GraphSAGE/PNA, with the same FlyWire node partition and the same IL+PPO pipeline. Expected: all significantly weaker than FlyGM.

### 5.4 Neural Representation Analysis (reproducing Figure 6)

1. Record neural states during simulation, obtaining a `T×N×C` tensor
2. **PCA** to compress along channels into a single channel → clip to the 5-95 percentile → min-max normalize to [0,1]
3. **Stratified downsampling** (per-superclass thresholds: sensory 400 / optic 1500 / motor 100 ...)
4. **Spectral sequencing**: build the similarity matrix S (Equation 10, β=0.7) → normalized Laplacian L (Equation 11) → argsort of the Fiedler vector (Equation 12) to reorder neurons
5. **Control**: run the same analysis on an ER random graph to verify that functional differentiation is connectome-specific (not a pipeline artifact)

---

## 6. Reproduction Risks & Mitigations

| Risk | Description | Mitigation |
|---|---|---|
| **Connectome data access** | FlyWire data access/format is complex | Start with a public dump; if needed, contact the authors or use CAVEclient/Codex |
| **flybody expert policy** | Reproduction depends heavily on the official pretrained MLP and motion-capture data | First confirm the ref [3] repo is available; otherwise train an expert yourself |
| **GPU memory blowup** | Full graph of 130k nodes | Strictly use sparse operators; start with a connectome subgraph to validate the pipeline |
| **Slow single-step compute** | The paper already notes it is slower than MLP with higher memory | Batch-parallel rollout; mixed precision; cache the sparse structure |
| **Hyperparameter alignment** | Some hyperparameters are in the appendix but incomplete | Follow Appendix A; grid-search missing items |
| **IL upper bound limited** | FlyGM is essentially distilling the expert | Do sufficient PPO fine-tuning; watch whether it can surpass the expert |

---

## 7. Suggested Directory Structure

```
flygm/
├── data/
│ ├── connectome/ # FlyWire node table, synapse table, neurotransmitter predictions
│ └── expert_traj/ # Expert rollout dataset
├── flygm/
│ ├── graph.py # Build W, node partition, rewired/random graphs
│ ├── model.py # FlyGM main model (Algorithm 1)
│ ├── baselines.py # MLP / GNN / SNN baselines
│ ├── il_trainer.py # Imitation learning (Lightning)
│ ├── ppo_trainer.py # PPO (DDP)
│ └── env_wrappers.py # flybody -> gym interface + vision augmentation
├── analysis/
│ ├── representation.py # PCA + downsampling + spectral sequencing
│ └── plots.py
├── configs/
│ ├── walk.yaml
│ └── flight.yaml
├── scripts/
│ ├── build_connectome.py
│ ├── collect_expert.py
│ ├── train_il.py
│ ├── train_ppo.py
│ └── eval.py
└── README.md
```

---

## 8. Phased Execution Checklist

- [ ] **Step 0**: Install MuJoCo + flybody, get the official walking demo running
- [ ] **Step 1**: Download and parse the FlyWire connectome, build the signed sparse `W` and the three-way node partition
- [ ] **Step 2**: Roll out the expert MLP, filter to generate the IL dataset
- [ ] **Step 3**: Implement the FlyGM forward pass, single-step sanity check (action dimensions, correct sparse mm)
- [ ] **Step 4**: IL distillation training, monitor Eval KL convergence
- [ ] **Step 5**: PPO fine-tuning, walking task can start and stabilize
- [ ] **Step 6**: Implement the 4 baselines (Rewired/ER/MLP), reproduce the Table 1 trend
- [ ] **Step 7**: Ablations (edge weights/descriptors), reproduce Table 3
- [ ] **Step 8**: SNN + standard GNN comparisons (Tables 2/4)
- [ ] **Step 9**: Neural representation analysis, reproduce Figure 6 functional differentiation + ER control
- [ ] **Step 10**: Extend to the flight task, organize results and visualizations

---

## Apple M2 Adaptation & Time Estimates

> Target hardware: **Apple Silicon M2 / 64GB unified memory / macOS**
>
> Original paper hardware: NVIDIA A100 80GB PCIe + Intel Xeon Gold 6348 (CUDA ecosystem)
>
> This section systematically adapts the plan to the three fundamental constraints of the M2 and provides an end-to-end time estimate.

### The Three Fundamental M2 Constraints (recognize these first)

| Constraint | Impact | Overall Strategy |
|---|---|---|
| **No CUDA, only MPS/CPU** | PyTorch can only use the `mps` backend; MPS has **very incomplete sparse-operator support** (`torch.sparse.mm` on MPS often errors out or falls back to CPU) | Put sparse message passing on **CPU**, or rewrite it as a **blocked dense / index gather** scheme |
| **64GB unified memory (CPU/GPU shared)** | No dedicated 80GB GPU memory; 64GB must hold the OS + data + model simultaneously | **You must shrink the connectome scale**; you cannot run the full 130k nodes + all synapses |
| **No NVLink/DDP multi-GPU** | The paper's parallel rollout + DDP does not apply | Switch to **single-process multi-environment vectorization** (CPU multi-core) + gradient accumulation |

> **Core conclusion**: On the M2 you **cannot reproduce the paper's scale 1:1**. The pragmatic route is a **"scaled reproduction"** - use a connectome subgraph to validate the methodology and qualitative conclusions (connectome beats random graph/MLP, functional differentiation emerges), rather than chasing the paper's absolute numbers.

### M2 Environment Setup (macOS / Apple Silicon)

#### PyTorch + MPS

```bash
conda create -n flygm python=3.10 -y
conda activate flygm

# PyTorch natively supports Apple MPS (arm64)
pip install torch torchvision torchaudio # ships with the MPS backend

# Verify MPS
python -c "import torch; print(torch.backends.mps.is_available())" # expect True
```

#### MuJoCo / flybody on macOS

```bash
pip install mujoco # MuJoCo natively supports macOS arm64
pip install dm_control gymnasium

# flybody: prefer pip; if you need source, watch for CUDA-only dependencies
pip install flybody # if it fails, git clone the official repo and install from source
```

> **macOS MuJoCo rendering note**: headless rendering needs EGL/osmesa or MuJoCo's built-in offscreen rendering; for visualization use `mjpython` (MuJoCo's macOS GUI launcher).

#### Remaining Dependencies

```bash
pip install pytorch-lightning torch_geometric # GNN baseline
pip install spikingjelly # SNN baseline (runs on CPU)
pip install pandas numpy scipy networkx
pip install matplotlib seaborn
pip install caveclient fafbseg # FlyWire data (optional)
```

#### Device Selection Strategy (key engineering decision)

```python
def pick_device(tensor_role):
    # Sparse message passing, connectome operators -> CPU (MPS sparse support is poor)
    # Dense MLPs (enc/dec/value/f_psi) -> MPS (M2 GPU acceleration is effective)
    if tensor_role in ("sparse_mp", "connectome_W"):
        return torch.device("cpu")
    return torch.device("mps") if torch.backends.mps.is_available() else torch.device("cpu")
```

> **Hybrid execution**: keep the sparse `W·H` on CPU and move the dense parts to MPS. But frequent CPU↔MPS copies have overhead and must be benchmarked; if copy overhead > MPS gain, running **the whole model on CPU** can actually be faster (common with small subgraphs).

### M2 Optimization 1: Connectome Scale Reduction (most important)

The full connectome has ~130k neurons; the optic class alone has >77k. Running the full graph + recurrent hidden state (`|V|×C×B`) + multi-layer message-passing intermediate activations on a 64GB M2 will **almost certainly OOM or be unusably slow**.

#### Three-Tier Scaling Scheme (choose by compute budget)

| Scheme | Node-retention strategy | Scale | Use case |
|---|---|---|---|
| **A Whole brain (not recommended)** | Keep everything | ~130k | A100 only; abandon on M2 |
| **B Motor-related subgraph (recommended main line)** | Keep motor/descending/ascending/central + necessary sensory, **heavily downsample optic visual classes** | ~10k-30k | M2 main reproduction |
| **C Minimal validation subgraph** | Prune further down to the core motor circuit | ~2k-5k | Quickly get the pipeline working |

**Subgraph construction principles** (preserve methodological validity):

1. **Preserve the three-way partition semantics**: keep representative neurons in each of afferent / intrinsic / efferent
2. **Keep the motor pathway intact**: the descending (brain→VNC) → motor control backbone must be preserved
3. **Aggressively prune the visual classes** following the paper's downsampling thresholds (optic 1500, visual_projection 120, etc.)
4. **Preserve superclass diversity**: representation analysis (functional differentiation) needs every class represented
5. Use a **synapse-strength threshold** (e.g. >25 synapses, the same threshold the paper uses for visualization) to drop weak edges

```python
def build_motor_subgraph(neurons_df, synapse_df, keep_quota):
    # keep_quota: {'motor':100,'descending':500,'central':2000,
    # 'optic':1500,'sensory':400,...} paper's downsampling thresholds
    kept = stratified_sample(neurons_df, by='superclass', quota=keep_quota,
                             prioritize=['motor','descending','ascending'])
    sub_syn = synapse_df[synapse_df.pre.isin(kept) & synapse_df.post.isin(kept)]
    sub_syn = sub_syn[sub_syn.count_syn > 25] # strength threshold to prune edges
    return build_signed_W(sub_syn, ...)
```

#### Memory Budget Estimate (Scheme B, 20k nodes)

| Item | Estimate | Notes |
|---|---|---|
| Sparse `W` | < 1GB | CSR, ~million-scale edges |
| Hidden state `H` | `B × |V| × C × 4B` = `64×20000×32×4` ≈ 164MB | batch 64 |
| Multi-layer activations (4 layers × backward) | ~1-2GB | gradients + intermediate values |
| Model parameters | < 100MB | enc/dec/f_psi/η |
| flybody simulation + data | ~several GB | |
| **Total** | **~8-15GB** | 64GB memory is **ample**; can increase batch size |

> The benefit of 64GB unified memory: it fits; the bottleneck is **speed, not capacity**.

### M2 Optimization 2: Sparse Message Passing on M2

MPS does not support / is unstable with `torch.sparse.mm`, so it must be worked around:

#### Option 1: CPU sparse (most stable)

```python
# Put both W (CSR) and H on CPU; message passing happens on CPU
M = torch.sparse.mm(W_cpu, H_cpu.reshape(N, B*C)).reshape(N, B, C)
# Then move M to MPS for f_psi
```

#### Option 2: scatter-gather (MPS-compatible)

```python
# Represent the sparse edges as edge_index + edge_weight; aggregate via index_add
# Equivalent to message passing; torch_geometric's MessagePassing takes this path too
from torch_geometric.utils import scatter
M = scatter(edge_weight.unsqueeze(-1) * H[src], dst, dim=0,
            dim_size=N, reduce='sum') # M[v] = Σ_u W[v,u]·H[u]
```

> **Option 2 recommended**: use `edge_index` (COO) + `scatter`. This runs on MPS, unifies with the torch_geometric GNN baseline code (convenient for comparison experiments), and `scatter` performance is acceptable at subgraph scale.

### M2 Optimization 3: Training Pipeline Adaptation (no DDP)

#### Alternative Parallelization

| Paper's approach | M2 substitute |
|---|---|
| Multi-GPU DDP | **Single process**, drop DDP |
| Parallel rollout (multi-GPU) | **CPU multi-process vectorized environments** (`gym.vector.AsyncVectorEnv`, 6-8 workers; M2 performance cores suffice) |
| Large batch | **Gradient accumulation** to simulate a large batch (accumulate 4-8 steps) |

#### IL Stage (PyTorch Lightning)

```python
trainer = pl.Trainer(
    accelerator="mps", # dense parts on MPS; sparse layers switch to CPU internally
    devices=1,
    precision="32", # MPS fp16/bf16 support is unstable; use fp32 first
    accumulate_grad_batches=4,
    gradient_clip_val=1.0,
)
```

> **Known MPS pitfalls**:
> - Mixed precision (amp) on MPS is immature; **use fp32 first**
> - Some operators have no MPS implementation and will error; set `PYTORCH_ENABLE_MPS_FALLBACK=1` to fall back to CPU
> - `ReduceLROnPlateau` + AdamW + grad clip, consistent with the paper

#### PPO Stage

- Drop DDP, single-process PPO
- Use `AsyncVectorEnv` for rollout (CPU multi-core parallel environments)
- Put the value network (MLP) on MPS

### Scaled Experiment Plan (pragmatic version)

| Experiment | Paper scale | M2 scaled version | Scientific conclusion preserved |
|---|---|---|---|
| Main result (Table 1) | Whole brain + 4 tasks | Subgraph + **first only straight walking + turning** | The **relative trend** FlyGM < MLP < Rewired < ER |
| Ablation (Table 3) | All conditions | Edge weight + descriptor ablation (same subgraph) | Topology dominates + signed weights complement |
| SNN/GNN comparison | Full set | Optional (GCN/GAT + SNN) | Connectome beats generic graph/spiking |
| Representation analysis (Fig 6) | Whole brain | Subgraph (preserve superclass diversity) + ER control | Functional differentiation emerges vs no differentiation in random graph |
| Flight task | Done | **Optional/last** (observation only 104-dim, relatively light) | Cross-domain generalization |

> **Trade-off in scaling down**: M2 reproduction aims for **qualitative credibility and trend consistency**, not absolute numerical matching. Prioritize getting the two core arguments out: "connectome > random baselines" and "functional differentiation emerges".

### ⏱End-to-End Time Estimate (Apple M2 64GB)

> Assumptions: Scheme B subgraph (~20k nodes), one full-time person, scatter scheme, fp32.
> Time includes debugging and pitfalls, given in three tiers: **optimistic / realistic / pessimistic**.

#### Per-Stage Effort

| Stage | Task | Optimistic | Realistic | Pessimistic | Main uncertainty |
|---|---|---|---|---|---|
| **P0 Environment** | Install MPS/MuJoCo/flybody, get demo running | 1 day | 3 days | 1 week | Whether flybody has CUDA-only deps; macOS rendering pitfalls |
| **P1 Connectome data** | Download FlyWire + parse + build subgraph + signed W | 2 days | 5 days | 2 weeks | **Data access and format** is the biggest variable |
| **P2 Expert trajectories** | Roll out pretrained MLP + filter dataset | 1 day | 3 days | 1 week | Whether the official expert policy is available |
| **P3 Model implementation** | FlyGM forward + scatter message passing + sanity | 2 days | 4 days | 1 week | MPS operator compatibility debugging |
| **P4 IL training** | Get distillation running + tune to KL convergence | 2 days | 5 days | 2 weeks | Training speed, convergence stability |
| **P5 PPO fine-tuning** | Walking can start and stabilize | 3 days | 1 week | 2-3 weeks | RL tuning is the most time-consuming and uncertain |
| **P6 Baselines** | Implement + train Rewired/ER/MLP | 2 days | 5 days | 1.5 weeks | Each baseline must be retrained |
| **P7 Ablations** | Edge weights/descriptors | 1 day | 3 days | 1 week | Multiple retraining runs |
| **P8 Comparisons** | SNN + 1-2 GNNs | 2 days | 4 days | 1 week | Optional, can be compressed |
| **P9 Representation analysis** | PCA + spectral sequencing + visualization + ER control | 2 days | 4 days | 1 week | Analysis code is relatively self-contained and easy |
| **P10 Flight (optional)** | Train the flight task | 2 days | 5 days | 2 weeks | Can be cut |

#### Total Time Summary

| Scope | Optimistic | Realistic | Pessimistic |
|---|---|---|---|
| **Minimal credible reproduction** (P0-P5 + P6 core baselines + P9 representation) | **~2.5 weeks** | **~5-6 weeks** | **~10 weeks** |
| **Fairly complete reproduction** (incl. all baselines/ablations/comparisons) | ~4 weeks | ~8 weeks | ~14 weeks |
| **Full set incl. flight task** | ~5 weeks | ~10 weeks | ~16 weeks |

#### Single-Run Training Time Estimate (M2 vs A100, Scheme B subgraph)

| Stage | A100 reference | M2 realistic estimate | Slowdown factor |
|---|---|---|---|
| IL distillation (convergence) | a few hours | **0.5-2 days** | ~5-15× |
| PPO single-task convergence | a few hours - 1 day | **1-4 days** | ~5-10× |

> **Main causes of slowdown**: (1) no CUDA high throughput; (2) MPS sparse must fall back to CPU; (3) CPU rollout throughput is limited; (4) no multi-GPU parallelism.
> **If you use the full 130k-node graph**: a single step on M2 may be 50-100× slower, and PPO is basically infeasible → this is the hard reason **you must reduce the scale**.

#### Key Time Risks (ranked by probability)

1. **FlyWire data access and parsing** (P1) - most likely to slip; tackle it **first**
2. **flybody availability on macOS** (P0) - if it hard-depends on CUDA, you may need to change environments or go to the cloud
3. **PPO tuning convergence** (P5) - the inherent uncertainty of RL; largest time variance
4. **MPS operator compatibility** (P3-P4) - many pitfalls but usually a fallback solution exists

### Acceleration Tips (under M2 constraints)

1. **Small before large**: first use the Scheme C minimal subgraph (2-5k nodes) to get the **entire pipeline** working, then scale up to Scheme B.
2. **Cache everything cacheable**: sparse structure, edge_index, normalization statistics, and expert trajectories all written to disk.
3. **Run the whole model on a CPU baseline first**: at small scale, CPU may be faster than "MPS + frequent copies"; benchmark before deciding.
4. **Lower the rollout frequency**: reduce environment steps / episode length for fast iteration, then turn it all the way up once you have verified the convergence trend.
5. **Hybrid cloud strategy (recommended fallback)**: let the M2 handle **development, debugging, data processing, visualization, small-scale validation**; rent a single cloud A100/4090 for the real **large-scale training (full graph / all conditions)** for a few hours - this is often more time- and cost-efficient than grinding away for days on the M2. (See the next section for the full hybrid strategy.)
6. **Turn off unnecessary precision demands**: during evaluation/debugging use shorter training and fewer seeds; fill in the statistics when finalizing.

### M2 Reproduction Execution Checklist (by priority)

- [ ] **P0**: MPS verification + MuJoCo/flybody macOS demo running (incl. `PYTORCH_ENABLE_MPS_FALLBACK=1`)
- [ ] **P1**: FlyWire data landed → build the **motor subgraph** (Scheme B) + signed sparse `W` + edge_index
- [ ] **P2**: Roll out the expert → IL dataset
- [ ] **P3**: FlyGM implementation (**scatter message passing**) + single-step sanity (start with 2-5k node Scheme C)
- [ ] **P4**: IL distillation (fp32 + gradient accumulation), Eval KL converges
- [ ] **P5**: PPO (AsyncVectorEnv multi-core rollout), walking starts and stabilizes
- [ ] **P6**: Core baselines (MLP + ER + Rewired) reproduce the relative trend
- [ ] **P9**: Representation analysis + ER control (functional differentiation emerges)
- [ ] **P7/P8**: Ablations + SNN/GNN comparisons (when time permits)
- [ ] **P10**: Flight task (optional)
- [ ] **Fallback**: consider cloud GPU for large-scale / all-conditions training

### M2 Section Summary

On an **Apple M2 64GB** you **cannot reproduce the paper's whole-brain scale 1:1**, but through three core adaptations - **(1) reducing the connectome to a motor subgraph, (2) using scatter to replace MPS sparse ops, (3) single-process multi-core rollout + gradient accumulation** - you can complete a **qualitatively credible scaled reproduction** in a **realistic ~5-8 weeks**, validating the two core conclusions "connectome structural prior beats random/MLP baselines" and "functional differentiation emerges". If you need to match the paper's absolute numbers or run the full graph, use the hybrid **M2-development + cloud-GPU-training** strategy described next.

---

## Hybrid Local + Cloud GPU Strategy

> Core idea: **use the right tool for the right job**
>
> - **Apple M2 (64GB)**: development, debugging, data processing, visualization, small-scale validation - fast iteration, zero cost, low latency
> - **Cloud GPU (A100/4090)**: large-scale training, full-graph experiments, multi-seed batch runs - high throughput, pay-as-you-go, parallel
>
> The key challenge is not "whether it can be done" but **how to make the two ends connect seamlessly and avoid repeated rework**.

### Why a Hybrid Strategy (decision rationale)

| Dimension | Pure M2 | Pure cloud | **Hybrid (recommended)** |
|---|---|---|---|
| Iteration speed | Fast (local) | Slow (connect/queue each time) | **Fast** (local debugging) |
| Large-scale training | Infeasible (50-100× slower) | Strong | **Strong** (scale up on demand) |
| Cost | Zero | Continuous burn | **Lowest** (pay only while training) |
| Debugging experience | Good | Poor (remote) | **Good** (local breakpoint debugging) |
| Data privacy/control | Strong | Weak | **Strong** (data local, upload on demand) |

**In one sentence**: 90% of the development/debugging time is on the M2 (free, smooth); 10% of the heavy compute time goes to the cloud (expensive but fast).

### Responsibility Allocation Matrix

| Task | M2 local | Cloud GPU | Notes |
|---|---|---|---|
| Environment setup / dependency management | Primary | Mirror | Both ends use the same `requirements.txt` / Docker |
| FlyWire data download and parsing | Primary | - | Data processing is CPU-intensive; do it locally; upload the products |
| Build connectome subgraph / signed W | Primary | - | One-time product; cache to disk then upload |
| Expert trajectory rollout (small batch) | Validate | Large batch | Validate the flow locally; run the full volume in the cloud |
| **Model code writing / unit tests** | Primary | - | Local breakpoint debugging is most efficient |
| **Single-step forward / sanity check** | Primary | - | Validate correctness locally with a minimal subgraph (2-5k nodes) |
| **Small-scale overfit test** | Primary | - | Overfit 1 batch to verify the model can learn |
| **Full IL training (convergence)** | Slow | Primary | Run in the cloud |
| **PPO fine-tuning (convergence)** | Slow | Primary | Run in the cloud; most compute-hungry |
| **Full-graph / all-conditions large experiments** | | Primary | Cloud only |
| **Multi-seed / multi-baseline batch** | | Primary | Cloud parallel |
| Result download / visualization / analysis | Primary | - | Download checkpoints + logs to analyze locally |
| Representation analysis (PCA/spectral sequencing/plotting) | Primary | - | Record states, then analyze locally |
| Paper writing / figure preparation | Primary | - | Local |

### Unified Environment: Consistency Across Both Ends (key to the hybrid strategy's success)

> **The biggest pitfall**: works locally but errors in the cloud (or vice versa). You must guarantee a **reproducible environment** from the start.

#### Use Docker to Unify the Cloud Environment (recommended)

```dockerfile
# Dockerfile.cloud -- cloud CUDA image
FROM pytorch/pytorch:2.3.0-cuda12.1-cudnn8-runtime
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# MuJoCo headless rendering dependencies
RUN apt-get update && apt-get install -y libgl1-mesa-glx libosmesa6-dev
ENV MUJOCO_GL=egl
COPY . .
```

#### Use conda Locally (MPS), but Pin Versions

```bash
# requirements.txt -- shared by both ends (torch version aligned)
torch==2.3.0
mujoco==3.x
flybody==x.x
pytorch-lightning==2.x
torch_geometric==2.x
numpy==1.26.x
scipy==1.x
# ...
```

#### Device-Agnostic Code Design (core engineering principle)

The code **must never hardcode `cuda` or `mps`**; drive it uniformly from config:

```python
# config.py
import torch, os

def get_device():
    pref = os.environ.get("FLYGM_DEVICE", "auto")
    if pref == "auto":
        if torch.cuda.is_available(): return torch.device("cuda") # cloud
        if torch.backends.mps.is_available(): return torch.device("mps") # M2
        return torch.device("cpu")
    return torch.device(pref)

DEVICE = get_device()
```

```bash
# local
FLYGM_DEVICE=mps python train_il.py --config configs/walk_small.yaml
# cloud
FLYGM_DEVICE=cuda python train_il.py --config configs/walk_full.yaml
```

#### Cross-End Sparse-Operator Compatibility

```python
# Use scatter uniformly (COO edge_index); runs on both ends
# - M2: runs on MPS
# - cloud: torch_scatter is highly optimized on CUDA
from torch_geometric.utils import scatter

def message_passing(H, edge_index, edge_weight, N):
    src, dst = edge_index
    return scatter(edge_weight.unsqueeze(-1) * H[src], dst,
                   dim=0, dim_size=N, reduce='sum')
```

> This way the **same model code** runs on both M2 and cloud, only differing in scale and speed.

### Configuration Tiers: Local Small / Cloud Large

Use the same code + different configs to switch scale:

```yaml
# configs/walk_small.yaml -- M2 local debugging
connectome:
  scale: "tiny" # 2-5k node subgraph
  subgraph_quota: {motor: 50, descending: 100, central: 300, optic: 200}
train:
  batch_size: 16
  max_steps: 200 # only run a few steps to verify no errors
  num_envs: 4 # 4 CPU cores
  precision: 32

# configs/walk_full.yaml -- cloud formal training
connectome:
  scale: "full" # full 130k nodes, or Scheme B 20k subgraph
  subgraph_quota: null
train:
  batch_size: 256
  max_steps: 1000000
  num_envs: 32
  precision: 32 # or amp (CUDA support is good in the cloud)
```

> **Iron rule**: get the entire pipeline working locally with `*_small` (don't aim for convergence, only **no errors, correct dimensions, decreasing loss**); confirm it's correct before going to the cloud to run `*_full` to convergence.

### Cloud Platform Selection

| Platform | GPU | Use case | Billing | Notes |
|---|---|---|---|---|
| **AutoDL / Matpool** (China) | 4090/A100 | Best value, first choice | Hourly | Fast access in China, pre-installed PyTorch images |
| **Vast.ai** (overseas) | 3090/4090/A100 | Cheap | Spot bidding | High value, stability is luck-dependent |
| **RunPod** | A100/4090 | Easy to use | Hourly/Serverless | Supports persistent volumes, templates |
| **Lambda Labs** | A100/H100 | Large scale | Hourly | Established ML cloud |
| **Colab Pro+ / Kaggle** | A100 (limited)/T4 | Lightweight validation | Subscription | Good for initial dabbling; disconnects, unsuitable for long training |

**Recommended combination**:
- For dabbling/debugging in the cloud: **RunPod or AutoDL** (fast startup, hourly billing)
- For long formal training: **single A100** (subgraph scheme needs only a few hours) or spot instances to save money

### Data and Artifact Synchronization

#### What to Sync

| Direction | Content | Tool | Frequency |
|---|---|---|---|
| Local → cloud | Code | **Git** (GitHub/private repo) | Every change |
| Local → cloud | Connectome products (W, edge_index), expert dataset | rsync / object storage | One-time (when data changes) |
| Cloud → local | Checkpoints, training logs, recorded neuron states | rsync / scp / wandb | After training |

#### Recommended Sync Toolchain

```bash
# 1) Code: Git (cloud git pull)
git push origin main
# cloud: git clone / git pull

# 2) Large data files: rsync incremental sync
rsync -avzP ./data/connectome/ user@cloud:/workspace/data/connectome/
rsync -avzP ./data/expert_traj/ user@cloud:/workspace/data/expert_traj/

# 3) Send training products back
rsync -avzP user@cloud:/workspace/checkpoints/ ./checkpoints/
rsync -avzP user@cloud:/workspace/logs/ ./logs/
```

#### Experiment Tracking (strongly recommended)

```python
# Use Weights & Biases; viewable both locally and in the cloud, auto cloud-stores metrics
import wandb
wandb.init(project="flygm", config=cfg)
wandb.log({"il/kl": kl, "ppo/reward": reward})
# Checkpoints can also be stored as wandb artifacts, downloadable locally
```

> W&B solves the core pain point of "train in the cloud, monitor locally": real-time curves, comparing multiple experiments, remote checkpoint management.

#### Object Storage (when data is large)

- Put raw connectome data + expert trajectories in **S3 / OSS / Qiniu**
- Pull from object storage when the cloud instance starts, avoiding a slow upload from local each time

### Standard Workflow (end-to-end SOP)

```
┌─────────────────── M2 local (dev loop, minute-scale iteration) ───────────────────┐
│ 1. Write/modify model code + unit tests │
│ 2. Run pipeline with configs/*_small.yaml (not for convergence, for "no errors + correct dims") │
│ 3. 1-batch overfit test: confirm the model can learn (loss→0) │
│ 4. git commit + push │
└────────────────────────────────┬───────────────────────────────────────────────────┘
                                  │ go to cloud only after confirming correct
┌─────────────────── Cloud GPU (formal training, hour-scale) ─────────────────────────┐
│ 5. Start instance → docker run / git pull → rsync data │
│ 6. Formal training with configs/*_full.yaml (IL → PPO), real-time wandb monitoring │
│ 7. After training → send checkpoints/logs/states back or store as wandb artifacts │
│ 8. Shut down / release the instance (stop billing!) │
└────────────────────────────────┬───────────────────────────────────────────────────┘
                                  │ download products
┌─────────────────── M2 local (analysis, free) ──────────────────────────────────────┐
│ 9. Download checkpoints + recorded neuron states │
│ 10. Do representation analysis locally (PCA/spectral sequencing), plot, reproduce Table/Figure │
│ 11. Write paper/report → go back to step 1 when issues are found │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

> **Key discipline**:
> - **Must pass local small before going to the cloud** - avoid debugging dimension bugs on an expensive GPU
> - **Shut down immediately after training** - the biggest hidden cost in the cloud is "forgetting to shut down"
> - **Use wandb/tensorboard for remote monitoring** - no need to keep SSHing in to watch

### Cost Estimate and Control

#### Rough Cloud Training Cost (subgraph Scheme B)

| Experiment | GPU | Single duration | Unit price (est.) | Single cost |
|---|---|---|---|---|
| IL distillation (walking) | A100 | 2-4h | ~¥8-15/h | ~¥30-60 |
| PPO single task | A100 | 4-8h | ~¥8-15/h | ~¥60-120 |
| 1 baseline full pipeline | A100 | 6-12h | - | ~¥100-180 |
| **Main result full set** (FlyGM + 3 baselines × multi-seed) | A100 | ~3-6 days cumulative machine time | - | **~¥600-1500** |

> Using **spot/preemptible instances** can save another 50-70%. Full-graph experiments cost several times more but are still far cheaper than buying a card.

#### Cost-Saving Checklist

1. **Debug thoroughly with local small**; never debug on the GPU
2. **Spot instances** + checkpoint-resumed training (can recover from preemption)
3. **Shut down right after training**; use a script to auto-shutdown (`shutdown` after train)
4. **Use object storage for data** to avoid repeated slow uploads eating machine time
5. **Use one multi-GPU machine or a queue for multi-seed**; don't spin up multiple idle machines
6. **Get a single task working first** before fanning out all experiments

#### Auto-Shutdown Script

```bash
# train_and_shutdown.sh -- auto shutdown after training to prevent burning money
python train_il.py --config configs/walk_full.yaml && \
python train_ppo.py --config configs/walk_full.yaml && \
rsync -avzP ./checkpoints/ user@backup:/flygm/ && \
echo "done, shutting down" && sudo shutdown -h now
```

### Checkpoint-Resumed Training and Fault Tolerance (essential for spot instances)

```python
# Training loop supports resume to handle spot-instance preemption
def save_ckpt(model, opt, step, path):
    torch.save({"model": model.state_dict(), "opt": opt.state_dict(),
                "step": step}, path)

def maybe_resume(model, opt, path):
    if os.path.exists(path):
        ck = torch.load(path, map_location=DEVICE)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
        return ck["step"]
    return 0
```

> Save a checkpoint to object storage every N steps; after preemption a new instance auto-resumes from the latest checkpoint.

### Phased Plan (combined with the hybrid strategy)

| Phase | Where | Output |
|---|---|---|
| **Week 1: Environment + data** | M2 | Align Docker/conda environments on both ends; FlyWire subgraph + W written to disk |
| **Week 2: Model + sanity** | M2 (small) | FlyGM forward running; 1-batch overfit passes; git ready |
| **Week 3: First cloud IL** | M2 tune → cloud train | Walking IL distillation KL converges; pipeline works |
| **Weeks 4-5: PPO + baselines** | Cloud primary | Walking PPO starts and stabilizes; MLP/ER/Rewired baselines |
| **Week 6: Analysis + ablation** | Cloud train + M2 analysis | Table 1 trend; representation analysis Figure 6 + ER control |
| **Week 7+: Extensions (optional)** | Cloud | Turning/flight/full-graph/SNN/GNN comparisons |

> Compared to the realistic 5-8 weeks of pure M2, the hybrid strategy compresses **long training from days to hours**, making the overall timeline more controllable with a better development experience.

### Hybrid Strategy Summary

The essence of the hybrid strategy: **the M2 is the "cockpit" (write code, debug, small-scale validation, analysis, visualization - free and smooth), and the cloud GPU is the "engine" (go to the cloud on demand to run convergence-level training, then leave).** The three keys to success are: **(1) device-agnostic + scatter-compatible unified code, (2) config tiering (small local / full cloud), (3) seamless sync and remote monitoring with Git + rsync + wandb.** Achieve these three and you can complete a high-quality FlyGM reproduction at the lowest cost with the best experience.
