# Code and Data Availability Survey

> By extracting the full text of the 20 PDFs under [`space/`](.), we scanned for code repositories (GitHub/GitLab, etc.), data repositories (Zenodo/OSF, etc.), and "code/data availability" statements. The results are summarized below.
>
> Scanning script: [`scan_code_data.py`](scan_code_data.py) (PDF text extraction + regex matching).

---

## 1. Papers with explicitly open code/data (7 papers)

| # | arXiv | Title (short) | Open content | Link |
|---|---|---|---|---|
| 1 | [2512.06934](https://arxiv.org/abs/2512.06934) | Visual Function Profiles (Drosophila visual function atlas) | **Code + data** | `github.com/jumping321/VFP` - original: "data and source code are publicly available" |
| 2 | [2602.06405](https://arxiv.org/abs/2602.06405) | Neuromorphic insect visual system | **Code + pretrained weights** | `github.com/AdamDHines/ApiaViz` - original: "model weights ... open-sourced and publicly available" |
| 3 | [2006.07429](https://arxiv.org/abs/2006.07429) | Manifold GPLVMs (non-Euclidean manifolds in neural data) | **Code + dataset notes** | `github.com/tachukao/mgplvm-pytorch` - includes dataset download and examples |
| 4 | [2601.16806](https://arxiv.org/abs/2601.16806) | Insect-inspired Point-goal Navigation | **Code + analysis** | `github.com/InsectRobotics/insect-inspired-point-goal-navigation` |
| 5 | [2405.20135](https://arxiv.org/abs/2405.20135) | Bifurcation / olfactory temporal encoding | **Code** | `github.com/emonetlab/bifurcation-temporal-information` |
| 6 | [1409.3272](https://arxiv.org/abs/1409.3272) | Behavioral individuality | **Code + experimental data** | `lab.debivort.org/neuronal-control-of-locomotor-handedness/` |
| 7 | [1910.06840](https://arxiv.org/abs/1910.06840) | FlyNet / Visual Place Recognition | **Project page (with code)** | `mchancan.github.io/projects/FlyNet` |

---

## 2. Partially open / by request (1 paper)

| # | arXiv | Title (short) | Status |
|---|---|---|---|
| 8 | [2003.01087](https://arxiv.org/abs/2003.01087) | Insect brain circuit on III-V nanowire | The "Data availability" statement reads **"available from the corresponding author upon request"** (must be requested from the corresponding author, not directly open) |

---

## 3. No explicit code/data link detected in the main text (12 papers)

> These papers provide no public repository link in their main text (they may be purely theoretical/review/behavioral papers, or the data is not open).

| arXiv | Title (short) |
|---|---|
| [1408.6896](https://arxiv.org/abs/1408.6896) | Locomotor handedness in Drosophila |
| [1506.08391](https://arxiv.org/abs/1506.08391) | Space Neophobia in Drosophila |
| [1512.08339](https://arxiv.org/abs/1512.08339) | Local processing unit by network theory |
| [1811.07433](https://arxiv.org/abs/1811.07433) | Non-Hermitian Ring Attractor Networks |
| [1912.10189](https://arxiv.org/abs/1912.10189) | Head direction system via RNN optimization |
| [2106.12903](https://arxiv.org/abs/2106.12903) | Compass-free migratory navigation |
| [2201.03630](https://arxiv.org/abs/2201.03630) | The two body problem (proprioception/motor control) |
| [2303.08109](https://arxiv.org/abs/2303.08109) | Vision-based route following (only mentions the concept of "source code", no link) |
| [2401.00473](https://arxiv.org/abs/2401.00473) | Emulating insect brains for navigation |
| [2404.../2405.10112](https://arxiv.org/abs/2405.10112) | Spatial Cognition: a Wave Hypothesis |
| [2409.01969](https://arxiv.org/abs/2409.01969) | Connectivity & dynamics of RNNs |
| [2604.13411](https://arxiv.org/abs/2604.13411) | Dynamical system: Drosophila orientation |

> Note: "not detected" does not mean "definitely absent" - some papers may provide it in an appendix, footnote, or later version, or host code on the author's personal homepage where the regex did not reach. For papers of interest, we recommend checking their arXiv page directly or contacting the authors.

---

## 4. Open resources most valuable for reproducing FlyGM (recommended)

| Paper | Why it is useful | Resource |
|---|---|---|
| **[2006.07429](https://arxiv.org/abs/2006.07429)** mGPLVM | Discovers **ring/non-Euclidean manifold structure** in neural data; directly applicable to analyzing EB-type neuron representations after FlyGM training (verifying the emergence of bump/ring structure) | `github.com/tachukao/mgplvm-pytorch` (PyTorch, runs directly) |
| **[2601.16806](https://arxiv.org/abs/2601.16806)** Point-goal Nav | Complete code for insect-inspired **goal-directed navigation**, aligned with FlyGM's navigation/turning task ideas | `github.com/InsectRobotics/...` |
| **[2602.06405](https://arxiv.org/abs/2602.06405)** ApiaViz | Insect **visual-system neuromorphic model + pretrained weights**; useful as a reference for visual front-end processing | `github.com/AdamDHines/ApiaViz` |
| **[2512.06934](https://arxiv.org/abs/2512.06934)** VFP | Code + data for **neuron-level visual responses** in the Drosophila brain, complementary to connectome analysis | `github.com/jumping321/VFP` |

---

## 5. Summary statistics

| Category | Count | Share |
|---|---|---|
| Explicitly open code/data | **7 papers** | 35% |
| By request | 1 paper | 5% |
| Not detected | 12 papers | 60% |

> **Conclusion**: Of the 20 papers, **7 provide directly accessible open code/data** (mostly recent computational/AI papers). Among them, the four repositories **mGPLVM, Point-goal Navigation, ApiaViz, and VFP** are most directly valuable for FlyGM reproduction in terms of representation analysis, navigation tasks, and the visual front end. Most early (2014-2018) and purely theoretical/behavioral papers do not release code.
