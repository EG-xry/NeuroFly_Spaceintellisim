# FlyGM Reproduction Data Topic: Full Download & Processing Pipeline

> This file specifically addresses the **biggest uncertainty** in reproduction - the data layer.
>
> It covers two kinds of data:
> 1. **FlyWire connectome data** (build the graph structure G, signed weight matrix W, node partition)
> 2. **flybody simulation data** (expert policy + real fruit fly motion-capture trajectories, used for IL distillation)
>
> Target products: `walk_small.pt` / `walk_full.pt` (graphs) and `*.npz` (expert trajectories) that can be fed directly to FlyGM.

---

## 0. Data Overview

```
┌──────────────── Connectome data (determines model structure) ─────────────────┐
│ FlyWire FAFB v783 │
│ ├─ Neuron table neurons.csv (root_id, super_class, flow) │
│ ├─ Connection table connections.csv (pre, post, syn_count, nt) │
│ └─ NT prediction neurotransmitters.csv (root_id → nt) │
│ │ │
│ ▼ parse + sign + subgraph sampling │
│ walk_small.pt / walk_full.pt │
│ {edge_index, edge_weight, V_a, V_i, V_e, superclass} │
└────────────────────────────────────────────────────────────┘

┌──────────────── Simulation data (determines training signal) ─────────────────┐
│ flybody (ref [3]) │
│ ├─ Pretrained MLP expert policy (walking / flight) │
│ ├─ Real Drosophila motion-capture dataset (walk/flight reference) │
│ └─ MuJoCo physics model │
│ │ │
│ ▼ rollout + filter (>100 steps, successful) │
│ expert_traj/*.npz {obs, expert_mu, expert_sigma} │
└────────────────────────────────────────────────────────────┘
```

---

## Part 1: FlyWire Connectome Data

### 1.1 Data Source and Version (must align with the paper)

The paper uses **FlyWire FAFB v783** (ref [1,4,28]). Three official entry points:

| Entry point | Use | Address |
|---|---|---|
| **Codex** (recommended start) | Web browsing + bulk download of pre-packaged CSVs | https://codex.flywire.ai/api/download |
| **CAVEclient** | Programmatic queries (needs a token) | `pip install caveclient` |
| **FlyWire paper supplementary data** | Dumps attached to the Nature papers | each ref paper's supplementary |

> **Version consistency is an iron rule**: a neuron's `root_id` changes across versions (proofreading is continuously updated). **Lock v783 throughout**; the neuron table, connection table, and neurotransmitter predictions must be the same version, otherwise the IDs won't match.

### 1.2 Method A: Direct Download via Codex (simplest, recommended)

Codex provides pre-packaged whole-brain data dumps (CSV/feather), no token needed, best for reproduction:

```bash
mkdir -p data/connectome/raw && cd data/connectome/raw

# From the Codex download page, obtain the following files (v783):
# - neurons.csv.gz neurons + super_class + flow
# - connections.csv.gz pre/post/syn_count/nt_type
# - (optional) neuropil_synapse_table, etc.
# Download via browser, or use wget (URL per actual Codex)
wget <CODEX_URL>/neurons_783.csv.gz
wget <CODEX_URL>/connections_783.csv.gz
gunzip *.gz
```

**Key fields** (Codex naming, defer to the actual download):
- `neurons.csv`: `root_id`, `super_class` (sensory/optic/central/motor/descending/ascending/visual_projection/visual_centrifugal/endocrine), `flow` (afferent/intrinsic/efferent), `nt_type`
- `connections.csv`: `pre_root_id`, `post_root_id`, `syn_count`, `nt_type` (synapse-level neurotransmitter), `neuropil`

### 1.3 Method B: Programmatic Download via CAVEclient (needs a token, flexible)

```python
from caveclient import CAVEclient
client = CAVEclient('flywire_fafb_production')
client.auth.get_new_token() # browser authorization, token stored in ~/.cloudvolume/secrets

# Query the connection table (chunk as needed; the full table is large)
syn = client.materialize.query_table('synapses_nt_v1',
        materialization_version=783)
```

> CAVEclient suits scenarios needing custom filtering / incremental updates; to get started with reproduction, Method A is simpler.

### 1.4 In-Depth Data Scale Analysis and Download Notes

> The data size directly determines the **download time, peak memory, and whether the full graph can be processed** on the M2. Below quantifies across three layers: "raw files → memory usage → processing products".

#### (1) FlyWire v783 Raw Data Scale (download layer)

| Data item | Order of magnitude | Raw file size (est.) | Notes |
|---|---|---|---|
| Neuron table neurons.csv | ~139,000 rows | **~20-50 MB** | with id/superclass/flow/nt columns; ~5-15 MB gzipped |
| **Aggregated connection table** connections.csv | **~24M directed edges** (pre-post pairs; more rows if split by neuropil) | **~1-3 GB** (~300-800 MB gzipped) | main one for reproduction, **must download** |
| Per-synapse raw table (synapse-level) | **~130M synapses** | **~10-30 GB+** | **don't download**, M2 can't process it |
| Neurotransmitter prediction table | ~130M synapse-level or ~139k neuron-level | neuron-level ~10 MB; synapse-level ~GB | Prefer the **neuron-level** one, or the nt column already merged into connections |

> **Key judgment**: the FlyWire whole brain has about **139k neurons and roughly 50M-130M synapses**; aggregated to pre-post edges, about **24M directed edges**.
> - The edges actually usable for the walking task (after dropping weak edges and unlabeled ones) typically fall to the **few-million scale**.
> - **The per-synapse table (10-30GB) can be neither downloaded nor processed on the M2; you must use the aggregated table.**

#### (2) Memory Usage Analysis (processing layer, pandas + graph building)

| Stage | Data structure | M2 peak memory (est.) | Remarks |
|---|---|---|---|
| Read connections.csv (pandas) | DataFrame ~24M rows × 4-6 cols | **~3-6 GB** | pandas inflates 2-3× over disk; `dtype` optimization can reduce it |
| groupby aggregating signed weights | intermediate DataFrame | **+2-4 GB** | the highest peak point; needs ≥8GB available memory |
| Sparse W (CSR, full graph) | ~millions of nonzeros × (index+value) | **< 1 GB** | sparse storage, very economical |
| edge_index + edge_weight (full graph) | `2 × E` long + `E` float | ~**180 MB** at E=5M | E×(8+8+4) bytes |
| Dense W (139k×139k) | float32 | **~77 TB** | **absolutely impossible**; shown only as a counterexample for why sparse is required |

> **Dense matrix counterexample**: `139000² × 4 bytes ≈ 77 TB` - this is the fundamental reason the paper and this plan **use sparse/scatter throughout** and the M2 must **use a subgraph**.
>
> The M2 64GB peak memory for processing the **full-graph aggregated table** is about **6-12 GB** (pandas stage), feasible but note: (1) use `usecols` to read only necessary columns; (2) specify `dtype` (id as int64/category, syn as int32); (3) use `chunksize` to read in chunks if needed.

#### (3) Processing Product Sizes (disk layer)

| Product | Scale | Disk size (est.) | Use |
|---|---|---|---|
| `walk_small.pt` (subgraph ~1-2k nodes) | E ~tens of thousands-hundreds of thousands of edges | **~1-10 MB** | M2 local debugging |
| `walk_full.pt` (full graph ~139k nodes) | E ~millions of edges | **~50-200 MB** | cloud training |
| `rewired.pt` / `er.pt` (baselines, unweighted) | same order | similar to the corresponding version | comparison experiments |

#### (4) Runtime Memory (training layer, strongly correlated with data scale)

The main runtime memory of the model = **hidden state H + multi-layer message-passing intermediate activations**, growing linearly with the node count N:

| Config | N | H size `B×N×C×4B` (B=16,C=32) | 4-layer activations+gradients (est.) | Total training memory (est.) |
|---|---|---|---|---|
| small (M2 local) | ~2,000 | ~4 MB | ~50-200 MB | **< 2 GB** |
| Scheme B subgraph | ~20,000 | ~40 MB | ~0.5-2 GB | **~3-8 GB** M2 OK |
| full (cloud) | ~139,000 | ~285 MB | ~4-15 GB | **~20-40 GB** needs A100 |

> This explains the core conclusion of the "Apple M2 Adaptation" section in [`reproduction-plan.md`](reproduction-plan.md): **running the full graph on the M2 may approach/exceed 64GB runtime memory and be extremely slow, so you must reduce scale; full-graph training goes to a cloud A100 80GB.**

#### (5) Expert Trajectory Dataset Size (simulation layer)

A single observation frame obs=1253 (walking), float32 → **~5 KB/frame**.

| Dataset | # episodes | Total frames (est.) | File size (est.) | Use |
|---|---|---|---|---|
| `walk_val.npz` (local small batch) | ~20 | ~5,000-20,000 frames | **~30-100 MB** | M2 IL flow validation |
| `walk_train.npz` (cloud full) | hundreds-thousands | ~hundreds of thousands-millions of frames | **~1-10 GB** | IL distillation formal training |
| Flight task (obs=104) | - | - | about **1/12** of walking | flight is lightweight |

> Compress expert data with `np.savez_compressed`; if obs includes the vision part, consider storing as uint8 then converting to float at training time to save another ~4×.

#### (6) Total Disk/Memory Budget Quick Reference

| Resource | Local M2 (small/subgraph) | Cloud (full) |
|---|---|---|
| Download disk | raw connections ~1-3 GB + neurons ~50 MB | same (one-time; can delete the local raw after upload) |
| Processing peak memory | ~6-12 GB (pandas full-graph aggregation) | same |
| Graph product disk | ~10 MB | ~50-200 MB |
| Expert data disk | ~100 MB | ~1-10 GB |
| Training runtime memory | < 8 GB | 20-40 GB (A100) |
| **M2 64GB overall** | **ample** (bottleneck is speed, not capacity) | - |

> **Download only the "aggregated connection table"** (pre-post already aggregated by syn_count), not the per-synapse raw table (10-30GB), otherwise the M2 runs out of memory and is extremely slow.
> The peak memory of data processing (pandas aggregation, ~6-12GB) occurs in the **graph-building stage** and is one-time; once products are written to disk, training-stage memory is determined mainly by the **node count N**.

### 1.5 Parsing and Cleaning (`scripts/build_connectome.py`)

#### Step 1: Load and Standardize Fields

```python
import pandas as pd, numpy as np

neurons = pd.read_csv('data/connectome/raw/neurons.csv')
conns = pd.read_csv('data/connectome/raw/connections.csv')

# Standardize column names (different dumps name things slightly differently; map uniformly)
neurons = neurons.rename(columns={'root_id':'id',
                                  'super_class':'superclass',
                                  'flow':'flow_type'})
conns = conns.rename(columns={'pre_root_id':'pre',
                              'post_root_id':'post',
                              'syn_count':'syn',
                              'nt_type':'nt'})
```

#### Step 2: Cleaning

```python
# Drop neurons with no flow/superclass annotation
neurons = neurons.dropna(subset=['flow_type','superclass'])
valid_ids = set(neurons.id)

# Keep only edges whose both endpoints are valid
conns = conns[conns.pre.isin(valid_ids) & conns.post.isin(valid_ids)]

# Drop self-loops (optional, depending on modeling needs)
conns = conns[conns.pre != conns.post]

# Weak-edge threshold (the paper uses >25 for visualization; for modeling you can set it lower or not at all, as needed)
conns = conns[conns.syn >= 1]
```

#### Step 3: Build ID ↔ Index Mapping

```python
ids = neurons.id.tolist()
id2idx = {rid: i for i, rid in enumerate(ids)}
N = len(ids)
superclass = neurons.set_index('id').loc[ids, 'superclass'].values
flow = neurons.set_index('id').loc[ids, 'flow_type'].values
```

#### Step 4: Three-Way Node Partition (by flow_type)

```python
V_a = np.where(flow == 'afferent')[0] # afferent
V_i = np.where(flow == 'intrinsic')[0] # intrinsic
V_e = np.where(flow == 'efferent')[0] # efferent
assert len(V_a)>0 and len(V_i)>0 and len(V_e)>0
assert len(V_a)+len(V_i)+len(V_e) == N # mutually exclusive and complete
```

#### Step 5: Build the Signed Weight W (paper Equation 1, the core)

Neurotransmitter polarity comes from ref [28]:

```python
EXC = {'ACH','GLUT','GLU','ASP','HIS'} # excitatory (mind the dump spelling)
INH = {'GABA','GLY'} # inhibitory
# Note: common FlyWire nt_type labels = ACH/GABA/GLUT/SER/DA/OCT...
# SER/DA/OCT (serotonin/dopamine/octopamine) are modulators; the paper does not include them in ±, set to 0 or handle separately

import scipy.sparse as sp

def signed_weight(row):
    nt = str(row.nt).upper()
    if nt in EXC: return row.syn
    if nt in INH: return -row.syn
    return 0.0 # modulators not counted toward the sign

conns['w'] = conns.apply(signed_weight, axis=1)
agg = conns.groupby(['pre','post'], as_index=False).w.sum() # net polarized count
agg = agg[agg.w != 0]

rows = agg.post.map(id2idx).values # W[v,u]: row = postsynaptic v
cols = agg.pre.map(id2idx).values # col = presynaptic u
W = sp.csr_matrix((agg.w.values, (rows, cols)), shape=(N, N))
```

> **Correctness self-check**:
> - `W` has both positive and negative values (both excitation and inhibition exist)
> - In `W[v,u]`, v is the row (postsynaptic/receiver), consistent with the `M = W·H` semantics
> - Modulators (SER/DA/OCT) are set to 0 per the paper; you can record this simplification in the docs

#### Step 6: Convert to COO edge_index (cross-end compatible scatter)

```python
import torch
coo = W.tocoo()
edge_index = torch.tensor(np.vstack([coo.col, coo.row]), dtype=torch.long) # [src, dst]
edge_weight = torch.tensor(coo.data, dtype=torch.float32)
```

### 1.6 Subgraph Sampling (mandatory on M2, can be skipped for the full version)

```python
QUOTA_SMALL = {'motor':50,'descending':100,'ascending':80,'central':300,
               'sensory':200,'optic':200,'visual_projection':60,
               'visual_centrifugal':60,'endocrine':30} # ~1-2k nodes

QUOTA_FULL = None # keep everything (cloud)

def stratified_subgraph(neurons, quota, seed=0):
    rng = np.random.default_rng(seed)
    keep = []
    for sc, q in quota.items():
        pool = neurons[neurons.superclass == sc].id.values
        keep += list(rng.choice(pool, min(q, len(pool)), replace=False))
    # Prioritize keeping the entire motor backbone (descending→motor control pathway)
    keep += neurons[neurons.superclass.isin(['motor','descending'])].id.tolist()
    return set(keep)
```

> **Subgraph principles** (preserve methodological validity):
> 1. Keep the motor pathway (descending→motor) as complete as possible
> 2. Keep a representative of every superclass (needed for representation analysis)
> 3. Aggressively downsample the visual classes (optic ~77k)
> 4. Keep each of the afferent/intrinsic/efferent three classes non-empty

### 1.7 Save Graph Products

```python
torch.save({
    'edge_index': edge_index, 'edge_weight': edge_weight,
    'V_a': torch.tensor(V_a), 'V_i': torch.tensor(V_i), 'V_e': torch.tensor(V_e),
    'superclass': superclass, 'ids': ids, 'n_neurons': N,
    'meta': {'version':'v783', 'n_edges': len(edge_weight),
             'n_pos': int((edge_weight>0).sum()),
             'n_neg': int((edge_weight<0).sum())},
}, 'data/connectome/walk_small.pt')
```

### 1.8 Baseline Graph Generation (one-time, same format as the connectome)

```python
import networkx as nx

# DP Rewiring: random rewiring preserving in/out degree (unweighted, unit strength)
def degree_preserving_rewire(edge_index, N, seed=0):
    G = nx.DiGraph(); G.add_nodes_from(range(N))
    G.add_edges_from(edge_index.t().tolist())
    Gs = nx.directed_configuration_model(
        [d for _,d in G.in_degree()], [d for _,d in G.out_degree()], seed=seed)
    Gs = nx.DiGraph(Gs); Gs.remove_edges_from(nx.selfloop_edges(Gs))
    ei = torch.tensor(list(Gs.edges())).t()
    return ei, torch.ones(ei.shape[1]) # unit weight

# Erdős-Rényi: match node/edge count
def er_graph(N, n_edges, seed=0):
    G = nx.gnm_random_graph(N, n_edges, directed=True, seed=seed)
    ei = torch.tensor(list(G.edges())).t()
    return ei, torch.ones(ei.shape[1])
```

> Non-connectome baselines are **all unweighted (unit strength)** - paper basis GIN [32]: a trainable η + sum aggregation can already capture structure.

---

## Part 2: flybody Simulation / Expert Trajectory Data

### 2.1 Obtain flybody (ref [3])

```bash
# Prefer pip
pip install flybody
# If it fails, use source (includes pretrained policy and data)
git clone <flybody-official-repo> && cd flybody && pip install -e .
```

flybody provides (reproduction depends heavily on these):
- **MuJoCo fruit fly biomechanical model** (XML/MJCF)
- **Pretrained MLP expert policy** (walking 512×4 / flight 256×3, see paper A.3)
- **Real Drosophila motion-capture reference trajectories** (walk / flight reference dataset)

> If the flybody repo does not directly provide pretrained weights, you need to: (1) contact the authors; or (2) train an expert yourself with its training scripts. Record this risk locally first (see the risk table in the hybrid strategy).

### 2.2 Observation/Action Specs (paper Appendix B, align strictly when processing)

**Walking task** (final obs=1253, act=59):

| Component | Dimensions |
|---|---|
| accelerometer / gyro / velocimeter / world-z | 3+3+3+3 |
| actuator activations | 59 |
| appendage pose / force sensors | 21 + 18 |
| joint pos / vel | 85 + 85 |
| tactile contacts | 6 |
| reference displacement / root quaternion | 195 + 260 |
| **Subtotal (flybody default)** | **741** |
| **+ binocular vision** (left/right eye 16×16 grayscale ×2) | **+512** |
| **Total** | **1253** |

**Flight task** (obs=104, act=12): accel/gyro/veloci/world-z (3×4) + joint pos/vel (25+25) + ref displacement (18) + root quat (24) = 104; action = wing torque + head/abdomen angle + WPG frequency modulation.

### 2.3 Binocular Vision Augmentation Processing (walking task, env_wrappers)

```python
import numpy as np

def add_binocular_vision(obs_dict):
    # Left/right eye cameras 32x32x3 RGB
    left = obs_dict['left_eye'] # [32,32,3]
    right = obs_dict['right_eye']
    def to_gray16(img):
        gray = img.mean(-1) # RGB->grayscale
        # downsample to 16x16 (area average)
        g = gray.reshape(16,2,16,2).mean(axis=(1,3))
        return g.flatten() # 256
    vis = np.concatenate([to_gray16(left), to_gray16(right)]) # 512
    base = obs_dict['proprio'] # 741
    return np.concatenate([base, vis]) # 1253
```

### 2.4 Expert Rollout and Dataset Construction (`scripts/collect_expert.py`)

```python
import numpy as np

def collect(expert_policy, env, n_episodes, min_steps=100):
    episodes = []
    for _ in range(n_episodes):
        obs = env.reset(); traj = {'obs':[], 'mu':[], 'sigma':[]}
        done = False
        while not done:
            mu, sigma = expert_policy.dist(obs) # expert Gaussian parameters
            a = mu # deterministic rollout (or sample)
            traj['obs'].append(obs)
            traj['mu'].append(mu); traj['sigma'].append(sigma)
            obs, _, done, info = env.step(a)
        # Filter: successful and >100 steps (paper criterion)
        if len(traj['obs']) > min_steps and info.get('success', True):
            episodes.append({k: np.array(v) for k,v in traj.items()})
    return episodes

def save_dataset(episodes, path):
    obs = np.concatenate([e['obs'] for e in episodes])
    mu = np.concatenate([e['mu'] for e in episodes])
    sigma = np.concatenate([e['sigma'] for e in episodes])
    np.savez_compressed(path, obs=obs, mu=mu, sigma=sigma)
```

```bash
# Local small batch (validate format)
python scripts/collect_expert.py --task walk --episodes 20 \
    --out data/expert_traj/walk_val.npz
# Cloud large batch (formal IL distillation data) -- left for the cloud
```

### 2.5 Dataset Validation

```python
d = np.load('data/expert_traj/walk_val.npz')
assert d['obs'].shape[-1] == 1253
assert d['mu'].shape[-1] == 59
assert (d['sigma'] > 0).all()
print('episodes obs:', d['obs'].shape, 'mu range:', d['mu'].min(), d['mu'].max())
```

---

## Part 3: Data Pipeline Orchestration

### 3.1 One-Click Build Script

```bash
# scripts/prepare_data.sh -- one-shot local data preparation
set -e
echo "[1/4] Parse connectome + build subgraph W..."
python scripts/build_connectome.py --version 783 --scale small \
    --out data/connectome/walk_small.pt

echo "[2/4] Generate baseline graphs (Rewired / ER)..."
python scripts/build_connectome.py --baselines \
    --ref data/connectome/walk_small.pt --out data/connectome/

echo "[3/4] Collect expert trajectories (small validation batch)..."
python scripts/collect_expert.py --task walk --episodes 20 \
    --out data/expert_traj/walk_val.npz

echo "[4/4] Data validation..."
python scripts/validate_data.py
echo "Data preparation complete"
```

### 3.2 Data Validation Script (`scripts/validate_data.py`)

```python
import torch, numpy as np

def validate_graph(path):
    g = torch.load(path)
    assert g['edge_index'].shape[0] == 2
    assert g['edge_weight'].shape[0] == g['edge_index'].shape[1]
    for k in ['V_a','V_i','V_e']: assert len(g[k]) > 0, f"{k} is empty"
    # Three classes mutually exclusive
    s = set(g['V_a'].tolist()) | set(g['V_i'].tolist()) | set(g['V_e'].tolist())
    assert len(s) == len(g['V_a'])+len(g['V_i'])+len(g['V_e']), "three classes overlap"
    # Signed weights both positive and negative
    assert g['meta']['n_pos']>0 and g['meta']['n_neg']>0, "missing positive/negative edges"
    print(f"{path}: N={g['n_neurons']} E={len(g['edge_weight'])} "
          f"+{g['meta']['n_pos']}/-{g['meta']['n_neg']}")

validate_graph('data/connectome/walk_small.pt')
```

---

## Part 4: Data-Layer Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **FlyWire data download difficulty** | High | Blocks the whole pipeline | Prefer the Codex pre-packaged dump; fall back to CAVEclient; failing that, use the paper supplementary |
| **Version inconsistency (root_id mismatch)** | Medium | Edge mapping errors | Lock v783 throughout, all three tables same version; do an intersection check before building id2idx |
| **NT label spelling/missing** | Medium | Wrong signed W | Standardize nt to uppercase mapping; record the fraction of edges with missing NT, set modulators to 0 |
| **flybody has no pretrained weights** | Medium | No expert for IL | Contact authors / train an expert yourself / use the flybody training scripts |
| **Connection table too large (GB scale)** | Medium | M2 memory/speed | Download only the aggregated table; read in chunks; store sparse + subgraph after building |
| **Observation dim doesn't match 1253** | Medium | Wrong model input | Decompose strictly per Appendix B; get 741 working first, then add vision |
| **Unknown motion-capture trajectory format** | Low | Rollout fails | Reuse the flybody official env interface; don't invent your own format |

---

## Part 5: Data Preparation Execution Checklist

**Connectome**
- [ ] Confirm locking **FlyWire v783**
- [ ] Download neurons + connections (aggregated table) from Codex to `data/connectome/raw/`
- [ ] Standardize fields (id/superclass/flow_type/pre/post/syn/nt)
- [ ] Clean (drop unlabeled, both endpoints valid, weak-edge threshold)
- [ ] Build id2idx + three-way partition (V_a/V_i/V_e non-empty and mutually exclusive)
- [ ] Build the **signed W** per Equation 1 (EXC +, INH −, modulators 0)
- [ ] Convert to edge_index (COO, [src,dst])
- [ ] small subgraph sampling (motor backbone first + representatives of each class)
- [ ] Save `walk_small.pt` (incl. meta: version/edge count/positive-negative edges)
- [ ] Generate DP-Rewiring + ER baseline graphs (unweighted)
- [ ] `validate_data.py` passes

**Simulation/Expert**
- [ ] Install flybody, confirm the pretrained expert is available (or flag the risk)
- [ ] Implement the binocular vision wrapper (741→1253)
- [ ] Small-batch expert rollout (>100 steps, success filter)
- [ ] Save `walk_val.npz`, dimension assertions (1253/59, sigma>0)

**Handoff**
- [ ] Full-graph version `walk_full.pt` (for the cloud) generated
- [ ] Large-batch expert dataset generation script ready (run in the cloud)
- [ ] Data product rsync upload chain verified

---

## Part 6: Summary

The data layer's success hinges on two things: (1) the **connectome** - download the **v783 aggregated table from Codex**, build the **signed W** per **neurotransmitter polarity** (Equation 1), partition into afferent/intrinsic/efferent three classes, and do **motor subgraph sampling** on the M2; (2) the **expert trajectories** - roll out with the **flybody pretrained expert** (with binocular vision augmentation making obs=1253), filtering to episodes that are successful and >100 steps as the IL distillation data. The biggest obstacles are **FlyWire data access** (top priority to tackle) and **flybody pretrained weight availability** (if unavailable, train yourself or contact the authors). Throughout, **lock the v783 version**, align the three tables' IDs, and ensure the signed W has both positive and negative edges - these are the three lifelines of data correctness.
