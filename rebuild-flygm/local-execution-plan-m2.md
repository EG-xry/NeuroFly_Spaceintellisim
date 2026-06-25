# FlyGM Reproduction -- Local (M2) Execution Plan

> Based on: [`reproduction-plan.md`](reproduction-plan.md) (see the "Hybrid Local + Cloud GPU Strategy" section)
>
> This file focuses solely on **all the work that the "M2 local" end should handle within the hybrid strategy**, broken down into **directly executable commands, files, deliverables, and acceptance criteria**.
>
> Local goal: **get the entire pipeline working under the small configuration, verify correctness, and prepare everything that needs to go to the cloud**. Locally we **do not aim for convergence**; convergence-level training is left to the cloud.

---

## 0. Local Work Boundary (what to do / what not to do)

| Do locally (M2) | Don't do locally (leave for the cloud) |
|---|---|
| Environment setup, dependency version pinning | Full IL convergence training |
| FlyWire data download, parsing, build subgraph + signed W | PPO fine-tuning to convergence |
| Small-batch expert trajectory rollout + dataset format validation | Full-graph / all-conditions large experiments |
| Model code writing, unit tests, single-step sanity | Multi-seed / multi-baseline batch |
| Get the entire pipeline working under the small config (not for convergence) | - |
| 1-batch overfit to verify the model can learn | - |
| Representation analysis code (PCA/spectral sequencing/plotting) | - |
| Get the Git/rsync/wandb sync chain working | - |

> **Overall local acceptance**: `FLYGM_DEVICE=mps python -m flygm.smoke_test --config configs/walk_small.yaml` runs end-to-end from observation → action → loss → backward without errors, and the 1-batch overfit loss drops significantly. Once achieved, you can go to the cloud.

---

## 1. Stage Overview (5 local Phases)

| Phase | Name | Estimated effort (realistic) | Key output | Acceptance |
|---|---|---|---|---|
| **L0** | Environment & project skeleton | 2-3 days | conda environment, directory structure, device abstraction, Git repo | MPS available + MuJoCo demo runs |
| **L1** | Connectome data → subgraph + W | 3-5 days | `data/connectome/*.pt` (W, edge_index, node partition) | Subgraph stats correct, three-way partition non-empty |
| **L2** | Expert trajectories + dataset | 2-3 days | `data/expert_traj/*.npz` (small validation set) | Observation/action dimensions correct (1253/59) |
| **L3** | FlyGM model + sanity | 3-4 days | `flygm/model.py`, unit tests pass | Single-step forward dims correct, scatter correct |
| **L4** | small pipeline runs + overfit | 3-4 days | IL/PPO small runs, smoke_test passes | Loss decreases, overfit loss→0 |

> Local total: realistically about **2-3 weeks** (excluding cloud training), corresponding to "Week 1-2 + first half of Week 3" in the hybrid strategy.

---

## 2. Phase L0 - Environment & Project Skeleton

### L0.1 Create the conda environment (Apple Silicon native)

```bash
cd /Users/mac/code/FruitFly
conda create -n flygm python=3.10 -y
conda activate flygm
```

### L0.2 Install dependencies and verify MPS

```bash
pip install torch torchvision torchaudio
pip install mujoco dm_control gymnasium
pip install pytorch-lightning torch_geometric
pip install pandas numpy scipy networkx matplotlib seaborn
pip install wandb pyyaml tqdm
# flybody: try pip first; if it fails, install from source
pip install flybody || echo "flybody needs source install, see L0.5"

# Pin versions
pip freeze > requirements.txt

# Verify MPS
python -c "import torch; print('MPS:', torch.backends.mps.is_available())"
```

> Acceptance: prints `MPS: True`.

### L0.3 Set MPS fallback (avoid hard crashes on unsupported operators)

```bash
echo 'export PYTORCH_ENABLE_MPS_FALLBACK=1' >> ~/.zshrc
source ~/.zshrc
```

### L0.4 Create the project directory skeleton

```bash
mkdir -p flygm data/connectome data/expert_traj \
         configs scripts analysis checkpoints logs tests
```

Target structure:

```
FruitFly/
├── flygm/
│ ├── __init__.py
│ ├── config.py # device abstraction + config loading
│ ├── graph.py # subgraph construction, signed W, edge_index, rewired/random graphs
│ ├── model.py # FlyGM (scatter message passing)
│ ├── baselines.py # MLP / ER / Rewired / GNN / SNN
│ ├── il_trainer.py # imitation learning (Lightning)
│ ├── ppo_trainer.py # PPO
│ ├── env_wrappers.py # flybody -> gym + vision augmentation
│ └── smoke_test.py # local small end-to-end smoke test
├── analysis/
│ ├── representation.py # PCA + stratified downsampling + spectral sequencing
│ └── plots.py
├── configs/
│ ├── walk_small.yaml # local debugging
│ └── walk_full.yaml # cloud formal (placeholder first)
├── scripts/
│ ├── build_connectome.py
│ ├── collect_expert.py
│ └── sync_to_cloud.sh
├── tests/
│ └── test_model.py
├── requirements.txt
├── Dockerfile.cloud # cloud image (placeholder, written locally)
└── README.md
```

### L0.5 Device abstraction (write first, reuse globally)

`flygm/config.py`:

```python
import torch, os, yaml

def get_device():
    pref = os.environ.get("FLYGM_DEVICE", "auto")
    if pref == "auto":
        if torch.cuda.is_available(): return torch.device("cuda")
        if torch.backends.mps.is_available(): return torch.device("mps")
        return torch.device("cpu")
    return torch.device(pref)

DEVICE = get_device()

def load_config(path):
    with open(path) as f:
        return yaml.safe_load(f)
```

### L0.6 Verify the MuJoCo / flybody demo

```bash
# headless rendering setup
export MUJOCO_GL=glfw # macOS GUI; headless uses egl/osmesa
python -c "import mujoco; print(mujoco.__version__)"
# Run flybody's bundled demo (per its docs) to confirm the simulator works
```

> If flybody hard-depends on CUDA: record the issue, mark it as "handle in the cloud", and continue locally with a mock environment to push through L1-L3 (data and model don't depend on the simulator).

### L0.7 Initialize Git

```bash
git init
cat > .gitignore <<'EOF'
__pycache__/
*.pyc
data/connectome/*.pt
data/expert_traj/*.npz
checkpoints/
logs/
.DS_Store
wandb/
EOF
git add . && git commit -m "L0: project skeleton + env"
```

**L0 acceptance**: MPS True, MuJoCo importable (flybody demo runs or marked for the cloud), directory and Git ready.

---

## 3. Phase L1 - Connectome Data → Subgraph + Signed W

### L1.1 Download FlyWire data (FAFB v783)

You need three tables (via Codex / CAVEclient / public dump):
- Neuron table: `root_id, flow_type, super_class`
- Synaptic connection table: `pre_root_id, post_root_id, syn_count`
- Neurotransmitter predictions: `root_id → nt_type` (ACh/GLU/GABA/GLY/...)

Place them in `data/connectome/raw/`.

> This is the **biggest local uncertainty** (flagged in the hybrid strategy). Tackle it first; without the data, everything else is blocked.

### L1.2 Build the motor subgraph (Scheme B/C)

Core logic of `scripts/build_connectome.py`:

```python
import scipy.sparse as sp, numpy as np, torch

EXC = {'ACH','GLU','ASP','HIS'}
INH = {'GABA','GLY'}

def build_signed_W(syn_df, nt_map, id2idx, N):
    rows, cols, data = [], [], []
    for (pre, post), g in syn_df.groupby(['pre','post']):
        nt = nt_map.get(pre)
        w = g.syn_count.sum() * (1 if nt in EXC else -1 if nt in INH else 0)
        if w != 0 and pre in id2idx and post in id2idx:
            rows.append(id2idx[post]); cols.append(id2idx[pre]); data.append(w)
    return sp.csr_matrix((data,(rows,cols)), shape=(N,N))

def to_edge_index(W):
    coo = W.tocoo()
    edge_index = torch.tensor(np.vstack([coo.col, coo.row]), dtype=torch.long) # src,dst
    edge_weight = torch.tensor(coo.data, dtype=torch.float32)
    return edge_index, edge_weight
```

Subgraph sampling quota (consistent with the paper's downsampling thresholds, more aggressive for small):

```python
QUOTA_SMALL = {'motor':50,'descending':100,'ascending':80,'central':300,
               'sensory':200,'optic':200,'visual_projection':60,
               'visual_centrifugal':60,'endocrine':30} # ~1k-2k nodes
```

### L1.3 Save products + node partition

```python
torch.save({
    'edge_index': edge_index, 'edge_weight': edge_weight,
    'V_a': idx_afferent, 'V_i': idx_intrinsic, 'V_e': idx_efferent,
    'superclass': superclass_arr, 'n_neurons': N,
}, 'data/connectome/walk_small.pt')
```

### L1.4 Also generate baseline graphs (one-time output)

- **DP Rewiring**: random rewiring preserving in/out degree
- **Erdős-Rényi**: random graph matching node/edge count
(unweighted, unit strength; saved in the same format `.pt`)

```python
import networkx as nx
# degree-preserving: nx.directed_configuration_model / double_edge_swap
# ER: nx.gnm_random_graph(N, n_edges, directed=True)
```

**L1 acceptance**:
- `walk_small.pt` loads successfully, `V_a/V_i/V_e` three sets are non-empty and disjoint
- Print subgraph stats: node count, edge count, per-superclass counts, positive/negative edge ratio
- Signed W has both positive and negative edges (verify neurotransmitter polarity took effect)

---

## 4. Phase L2 - Expert Trajectories + Dataset

### L2.1 Small-batch rollout of the expert policy

`scripts/collect_expert.py`: use the flybody pretrained MLP expert to roll out **a small number** of episodes (locally just to validate the format, e.g. 10-20).

```python
# Filter: successful + >100 steps
# Save synchronized (obs, expert_mu, expert_sigma) time series
np.savez('data/expert_traj/walk_val.npz',
         obs=obs_arr, mu=mu_arr, sigma=sigma_arr)
```

> The full expert dataset (large batch) is left for the cloud; locally produce only a **small validation set** to get the IL flow working.

### L2.2 Verify observation/action dimensions

```python
d = np.load('data/expert_traj/walk_val.npz')
assert d['obs'].shape[-1] == 1253 # walking (after binocular vision augmentation)
assert d['mu'].shape[-1] == 59
```

> If you can't get vision augmentation working yet, first get it running with the 741-dim raw observation, and add the 16×16×2 vision later (see env_wrappers).

### L2.3 Vision augmentation wrapper (env_wrappers)

`flygm/env_wrappers.py`: left/right eye 32×32×3 → downsample to 16×16 grayscale → concatenate into the observation, taking 741 → 1253.

**L2 acceptance**: the small validation set loads, dimension assertions pass; the env wrapper outputs observation dim = 1253.

---

## 5. Phase L3 - FlyGM Model + Sanity Check

### L3.1 Implement scatter message passing (cross-end compatible)

`flygm/model.py`:

```python
import torch, torch.nn as nn
from torch_geometric.utils import scatter

def message_passing(H, edge_index, edge_weight, N):
    # H: [N, B, C] -> reshaping to [N, BC] here is more economical
    src, dst = edge_index
    msg = edge_weight.view(-1,1) * H[src] # M[v]=Σ W[v,u] H[u]
    return scatter(msg, dst, dim=0, dim_size=N, reduce='sum')

class FlyGM(nn.Module):
    def __init__(self, g, obs_dim, act_dim, C=32, D=16, d_enc=32, n_mp=4):
        super().__init__()
        self.register_buffer('edge_index', g['edge_index'])
        self.register_buffer('edge_weight', g['edge_weight'])
        self.V_a, self.V_e, self.N = g['V_a'], g['V_e'], g['n_neurons']
        self.C, self.n_mp = C, n_mp
        self.enc = nn.Sequential(nn.Linear(obs_dim, d_enc), nn.ReLU())
        self.gate = nn.Linear(C + d_enc, C)
        self.eta = nn.Parameter(torch.randn(self.N, D) * 0.01)
        self.f_psi = nn.Sequential(nn.Linear(C+D, C), nn.ReLU(), nn.Linear(C, C))
        self.dec_mu = nn.Sequential(nn.Linear(len(self.V_e)*C,256), nn.ReLU(),
                                     nn.Linear(256, act_dim))
        self.dec_std = nn.Sequential(nn.Linear(len(self.V_e)*C,256), nn.ReLU(),
                                     nn.Linear(256, act_dim), nn.Softplus())

    def forward(self, x, H): # x:[B,obs] H:[N,B,C]
        B = x.shape[0]
        xe = self.enc(x) # [B,d_enc]
        Ha = H[self.V_a] # [|Va|,B,C]
        inj = torch.cat([Ha, xe.unsqueeze(0).expand(len(self.V_a),-1,-1)], -1)
        H = H.clone(); H[self.V_a] = torch.tanh(self.gate(inj))
        for _ in range(self.n_mp):
            M = message_passing(H, self.edge_index, self.edge_weight, self.N)
            Hcat = torch.cat([M, self.eta.unsqueeze(1).expand(-1,B,-1)], -1)
            H = self.f_psi(Hcat)
        He = H[self.V_e].permute(1,0,2).reshape(B, -1)
        return self.dec_mu(He), self.dec_std(He)+1e-4, H
```

### L3.2 Unit tests

`tests/test_model.py`:

```python
def test_forward_shapes():
    g = torch.load('data/connectome/walk_small.pt')
    m = FlyGM(g, obs_dim=1253, act_dim=59)
    B, N, C = 4, g['n_neurons'], 32
    H = torch.zeros(N, B, C)
    mu, std, H2 = m(torch.randn(B,1253), H)
    assert mu.shape == (B,59) and std.shape == (B,59)
    assert (std > 0).all()
    assert H2.shape == (N, B, C)

def test_scatter_equals_sparse():
    # On a small graph, compare the scatter result with dense W@H to verify message-passing correctness
    ...
```

```bash
FLYGM_DEVICE=cpu pytest tests/ -v # verify numerics on CPU first
FLYGM_DEVICE=mps pytest tests/ -v # then verify compatibility on MPS
```

**L3 acceptance**: all unit tests pass; scatter matches the dense `W@H` numerically (small graph); the forward pass on MPS does not error (or falls back normally).

---

## 6. Phase L4 - small pipeline runs + overfit

### L4.1 Config file

`configs/walk_small.yaml`:

```yaml
connectome: { path: data/connectome/walk_small.pt }
model: { C: 32, D: 16, d_enc: 32, n_mp: 4 }
data: { expert: data/expert_traj/walk_val.npz, obs_dim: 1253, act_dim: 59 }
train:
  batch_size: 16
  max_steps: 200 # only verify it runs without errors
  num_envs: 4
  precision: 32
  lr: 1.0e-4
```

### L4.2 IL distillation small run

`flygm/il_trainer.py` (loss = KL + annealed MSE, paper Equation 8):

```python
def il_loss(mu_t, std_t, mu_s, std_s, step, alpha=1.0):
    kl = kl_gaussian(mu_t, std_t, mu_s, std_s)
    lam = max(0.0, 10*(1-step/100))
    mse = (mu_s-mu_t).pow(2).sum(-1) + alpha*(std_s.log()-std_t.log()).pow(2).sum(-1)
    return (kl + lam*mse).mean()
```

```bash
FLYGM_DEVICE=mps python -m flygm.il_trainer --config configs/walk_small.yaml --max-steps 200
```

> Goal: finish 200 steps without errors, with a decreasing loss trend. **Convergence is not required.**

### L4.3 1-batch overfit test (the most critical local acceptance)

Repeatedly train on a fixed batch to verify the model **has the capacity to fit**:

```bash
FLYGM_DEVICE=mps python -m flygm.il_trainer --config configs/walk_small.yaml \
    --overfit-one-batch --max-steps 500
```

> Acceptance: the overfit loss should drop quickly to near 0. **If it does not drop → there is a bug in the model/gradients, which must be fixed locally; absolutely do not go to the cloud.**

### L4.4 PPO small run

```bash
FLYGM_DEVICE=mps python -m flygm.ppo_trainer --config configs/walk_small.yaml \
    --num-envs 4 --max-steps 200
```

> Goal: the rollout (AsyncVectorEnv multi-core) + update loop runs without errors, with a reward signal. Successful startup is not required.

### L4.5 End-to-end smoke test script

`flygm/smoke_test.py`: chain together "load graph → build model → feed expert data → forward → IL loss → backward → one PPO step", verifying the whole chain in one command.

```bash
FLYGM_DEVICE=mps python -m flygm.smoke_test --config configs/walk_small.yaml
```

**L4 acceptance (= overall local acceptance)**:
- smoke_test all green
- overfit loss → 0
- IL/PPO small both run without errors, with a learning signal

---

## 7. "Cloud Handoff" Preparation After Local Completion

After local L0-L4 is complete, prepare the following handoff items (hybrid strategy SOP steps 4→5):

1. **Code** → `git push` (cloud `git pull`)
2. **Connectome products** → `data/connectome/walk_full.pt` (generate the full-graph/Scheme B version locally, rsync upload)
3. **`walk_full.yaml`** → scale up the small config's scale/steps/batch (see the hybrid strategy's "Configuration Tiers" section)
4. **`Dockerfile.cloud`** + `requirements.txt` → build a consistent environment in the cloud
5. **`scripts/sync_to_cloud.sh`** → rsync data upload + product retrieval script
6. **wandb project** → `wandb.init(project="flygm")` already wired up, train in the cloud and monitor locally

```bash
# scripts/sync_to_cloud.sh
rsync -avzP ./data/connectome/ $CLOUD:/workspace/data/connectome/
rsync -avzP ./data/expert_traj/ $CLOUD:/workspace/data/expert_traj/
# Retrieval:
# rsync -avzP $CLOUD:/workspace/checkpoints/ ./checkpoints/
```

> Handoff acceptance: after the cloud `git pull` + rsync data, you can start training with `walk_full.yaml` (reusing the same device-agnostic code).

---

## 8. Local Execution Checklist (tick item by item)

**L0 Environment**
- [ ] conda environment + dependencies installed, `requirements.txt` version-pinned
- [ ] MPS verified True; `PYTORCH_ENABLE_MPS_FALLBACK=1` set
- [ ] MuJoCo importable; flybody demo runs (or marked for cloud handling)
- [ ] Project directory skeleton + `flygm/config.py` device abstraction
- [ ] Git initialized + `.gitignore` + first commit

**L1 Connectome**
- [ ] FlyWire three tables downloaded to `data/connectome/raw/`
- [ ] Build motor subgraph + signed W + edge_index
- [ ] Save `walk_small.pt` (incl. V_a/V_i/V_e, superclass)
- [ ] Generate DP-Rewiring + ER baseline graphs
- [ ] Subgraph stats validated (three sets non-empty, both positive and negative edges)

**L2 Data**
- [ ] Small-batch expert rollout → `walk_val.npz`
- [ ] Dimension assertions pass (1253 / 59)
- [ ] Vision augmentation env wrapper (741→1253)

**L3 Model**
- [ ] `model.py` (scatter message passing) implemented
- [ ] Unit tests: dims correct + scatter≈dense W@H
- [ ] CPU and MPS both pass

**L4 pipeline**
- [ ] `walk_small.yaml` config
- [ ] IL small runs (loss decreases)
- [ ] 1-batch overfit loss → 0
- [ ] PPO small runs (AsyncVectorEnv multi-core)
- [ ] `smoke_test.py` all green

**Cloud handoff**
- [ ] Code pushed, `walk_full.pt` generated, `walk_full.yaml` written
- [ ] `Dockerfile.cloud` + `sync_to_cloud.sh` ready
- [ ] wandb project wired up, cloud can start `walk_full.yaml` training

---

## 9. Summary

The local (M2) mission is to **"get the entire pipeline working under the small config and verify it is correct"** - the point is not to train a result, but to **use a zero-cost, breakpoint-debuggable environment to eliminate all dimension/gradient/compatibility bugs**, and to prepare the connectome products, expert data, device-agnostic code, and sync chain. The **two hardest gates** are: (1) the **FlyWire data access** in L1 (biggest uncertainty, top priority); (2) the **1-batch overfit loss→0** in L4.3 (the gold standard for model correctness; do not go to the cloud until it passes). Pass these two gates and you can confidently hand convergence-level training to the cloud GPU.
