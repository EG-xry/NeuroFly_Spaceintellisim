# SpaceIntelliSim v2 · Embodied Spatial Intelligence Demo System

> **A complete embodied spatial-intelligence system**: a virtual fly autonomously navigates to goals and forms spatial memories in a 2D world using **11 biologically aligned neural modules** (M1-M11, all driven by the real FlyWire v783 connectome), with the neuron activation pathways visualized in real time throughout.
>
> Design basis: [`../software-design-cpu-gpu.md`](../software-design-cpu-gpu.md), [`../gui-visualization-design.md`](../gui-visualization-design.md)

---

## Running (zero dependencies)

```bash
# Recommended: cache-busting development server (loads the latest code on every refresh, opens the browser automatically)
cd sis-pc/app && python3 serve.py
# Open http://localhost:8000 (the script opens it for you)

# Or open directly (cache-busting is built in)
open sis-pc/app/index.html
```

### Browser cache-busting scheme (triple safeguard)

To prevent the browser from loading an old version after you edit the code, the project has three built-in cache-busting layers:

| Layer | Mechanism | File |
|---|---|---|
| **1. HTTP headers** | The development server returns `Cache-Control: no-store` for every request | [`serve.py`](serve.py) |
| **2. HTML meta** | `<meta http-equiv="Cache-Control" content="no-cache...">` | [`index.html`](index.html) |
| **3. Script timestamp** | Dynamically loads `core.js?v=<timestamp>`, with a unique version number on every open | [`index.html`](index.html) loader |

> **Recommended: use `python3 serve.py`** (the most thorough cache-busting); if you use `open index.html` (file://), the meta + timestamp fallbacks still guarantee the latest version is loaded each time. After editing any .js file, **just refresh the browser to see the latest result**, with no need to clear the cache manually.

---

## Feature overview

| Capability | Implementation |
|---|---|
| Neural modules | **11 in total, M1-M11** (all real v783 connectome) |
| Embodied world | **2D world**, the fly actually moves to the goal |
| Spatial memory | **MB: KC sparse coding + DAN dopamine + MBON** (landmark reward/punishment learning) |
| home vector | **path-integration home vector** |
| Activation timeline heatmap | **aligned with paper Figure 6c** |
| Neuron path tracing | **click a neuron to highlight its full upstream/downstream path** |
| Interactive goal placement | **click the world to place food / danger ** |
| Code structure | **modular** (core/world/graph/viz/app) |

---

## Implemented biologically aligned modules (corresponding to FlyWire v783) - M1-M11 all complete

| Module | Biological alignment | Data | Neurons / synapses |
|---|---|---|---|
| **M1** CompassCore | E-PG ring attractor (16 units + Δ7 global inhibition) | cx_dynamics_data.js | 153 / 2545 |
| **M2** PathIntegrator | P-EN path integration + home vector | cx_dynamics_data.js | (includes M1) |
| **M3** LandmarkAnchor | ER→EPG real inhibitory visual anchoring (99% GABA) | cx_dynamics_data.js | 278 ER / 3140 |
| **M4** SkyCompass | TuBu→ER polarized-light sky compass | cx_dynamics_data.js | 150 TuBu / 333 |
| **M5** VectorPlanner | hΔ→PFL3 goal vector (multi-goal value weighting) | steering_dynamics_data.js | 190 hΔ / 251 |
| **M6** SteeringController | PFL3 left/right populations sin(Δθ) → DNa02 steering | steering_dynamics_data.js | 24 PFL3 / 24 |
| **M7** SpatialMemory | KC sparse coding + DAN + MBON (LTD) | mb_dynamics_data.js | 120 KC + 96 MBON / 490 |
| **M8** VisualFrontend | VPN population-vector encoding → TuBu→ER | visual_frontend_data.js | 745 VPN / 16244 |
| **M9** SelfMotion | PFN → hΔ self-motion velocity encoding | self_motion_data.js | 437 PFN / 710 + 162 |
| **M10** MotorOutput | DNa02 → DN descending motor output | motor_output_data.js | 2 DNa02 / 30 |
| **M11** StateModulator | APL·ExR·OA neuromodulatory global gain | state_modulator_data.js | 32 APL/ExR/OA / 10865 |

**Full closed loop**: VPN vision → TuBu sky compass → ER visual anchoring + PEN path integration → EPG compass → MB spatial memory + hΔ vector planning → PFL3 steering → DNa02 → DN motor output; APL/ExR/OA neuromodulation modulates the gain throughout.

---

## Real-connectome-driven CX dynamics (M=W·H, already integrated)

The E-PG compass no longer uses a hand-written Gaussian bump; instead it is a **ring attractor driven by the real v783 CX connection matrix**:

| Item | Description |
|---|---|
| **Data** | [`cx_dynamics_data.js`](cx_dynamics_data.js) (`window.CX_DYNAMICS`): 153 real CX neurons (EPG 51 / PEN 42 / PEG 20 / Δ7 40) + 2545 real signed weight edges, exported from `walk_small.pt` by [`scripts/export_cx_dynamics.py`](../../scripts/export_cx_dynamics.py) |
| **Dynamics** | [`ConnectomeDynamics`](core.js): each step performs real message passing `M = Σ W[v,u]·r[u]`; Δ7 global inhibition + exponential gain implements a winner-take-all single-peak bump; the PEN population drives bump rotation via differential angular-velocity input (P-EN path integration) |
| **Phase recovery** | The EB ring phase is recovered by **spectral embedding** of the connection matrix (atan2 of the Fiedler pair) - the phase is determined by the real W topology itself, not assigned manually |
| **Biological correction** | Δ7 is annotated as GLUT in FlyWire, but glutamate in the fly CX acts inhibitorily through **GluClα chloride channels**; on export it is forced to negative weights (574 corrections), which is the key to the ring attractor's global inhibition |
| **Fallback** | When `cx_dynamics_data.js` is absent, it automatically falls back to the hand-written `CompassCore` bump |

**Measured**: under real-W drive, a 3000-step closed loop reaches **14 goals**, with bump coherence stable at **0.79** and only a **5.4°** error between the real CX decoded heading and the actual heading. The sidebar "Connectome" card shows "CX dynamics: Real W (153 neurons, M=W·H)" plus the real-time bump coherence.

### golden reference (Stage 0 exit)

[`scripts/gen_golden_reference.js`](../../scripts/gen_golden_reference.js) feeds a **standard angular-velocity stimulus** (rest → forward rotation → rest → reverse rotation → rest) into the same `core.js`, freezing 400 steps of heading/coherence/bump16/representative-neuron firing rates into [`data/golden/cx_golden.json`](../../data/golden/). It is **fully deterministic and reproducible** (consistent MD5) and serves as the gold standard for subsequent FPGA/ASIC/RRAM cross-platform validation (see [`evolution roadmap`](../../SpaceIntelliSim/evolution-roadmap-software-to-asic.md)).

### M3 ER visual anchoring (real inhibitory, already integrated)

The E-PG bump's visual anchoring is driven by real **ER ring neuron → EPG inhibition** (no longer a hand-written positive injection):

| Item | Description |
|---|---|
| **Data** | The CX data adds an ER anchoring layer: **278 ER neurons** (270 GABA inhibitory) + **3140 real ER→EPG inhibitory edges** (measured 99% inhibitory) |
| **Mechanism** | A visual landmark at azimuth θ → ERs whose receptive fields are far from θ become active → via real inhibitory weights they inhibit the corresponding EPGs → EPGs at azimuth θ are least inhibited → **the bump anchors to θ** (inhibitory anchoring, consistent with ER GABA biology) |
| **Receptive-field phase** | Each ER's visual receptive-field phase = the circular mean of the ring phases of its inhibitory target EPGs (inferred from the real connectivity) |
| **Does not affect golden** | ER is an additional anchoring layer; the internal 153-neuron W·H main dynamics are unchanged; golden uses pure path integration (anchor=null), and verify still passes 5/5 |

**Measured**: in darkness (no anchoring) the heading drifts 26° over 200 steps; with light (real ER anchoring) the heading is pulled from 128° toward the visual-landmark azimuth, with an 11° error and bump coherence maintained at **0.96**.

> **Incidental fix**: while implementing ER we found that the spectral-embedding phase was **not reproducible** (the sign/rotation of scipy `eigsh`'s Fiedler vector is random), causing a different initial bump phase on each export. This has been fixed (fixed ARPACK initial vector v0 + eigenvector sign normalization), and now two exports produce exactly identical phases - exactly the real determinism defect that the verify_golden gate caught.

### M4 SkyCompass (real TuBu→ER polarized-light pathway, already integrated)

The **upstream sky-cue source** of the ER visual anchoring is driven by the real **TuBu→ER** connectivity:

| Item | Description |
|---|---|
| **Data** | The CX data adds a sky-compass layer: **150 TuBu neurons** (145 ACH excitatory) + **333 real TuBu→ER excitatory edges** (measured 99% excitatory; TuBu's only downstream is ER) |
| **Mechanism** | Polarized-light azimuth ψ → activates TuBu with receptive field ≈ ψ → via real TuBu→ER excitatory weights → enhances the ER at the corresponding azimuth → ER inhibits via the existing ER→EPG inhibition → **the bump anchors to the sky-cue azimuth** (a global heading reference, independent of local landmarks) |
| **Two-stage pathway** | TuBu (excitatory) → ER (inhibitory) → EPG; M4 is the real upstream driver of M3's ER anchoring |
| **Interaction** | The top-bar "Sky compass" button enables it; the connectome card's "M4 sky compass" shows the real TuBu→ER status |

**Measured**: the sky compass anchors to the polarized-light azimuth ψ, with a 13° heading error and bump coherence **0.96** (gain 0.05, since the two-stage TuBu→ER→EPG pathway amplifies the gain). golden is unaffected, and the verify guard passes 5/5.

### M8 VisualFrontend (VPN population-vector encoding, now fully real )

The visual frontend (optic-lobe / visual projection neurons VPN) anchors visual azimuth features to the E-PG compass via the real **VPN→TuBu→ER→EPG** pathway:

| Item | Description |
|---|---|
| **Data source** | The aggressive visual-class downsampling of the small subgraph **cut off** VPN→TuBu (only 10 edges within the subgraph); therefore [`scripts/export_visual_frontend.py`](../../scripts/export_visual_frontend.py) completes it from the **whole-brain** connections (whole-brain measured VPN→TuBu **16244 synapses**) |
| **Tuning analysis** | **531/745 VPNs** have circular variance < 0.3 (strong azimuth selectivity); 304 VPNs project to only 1 TuBu; on average each projects to 2.0 TuBu |
| **Coverage distribution** | VPN→TuBu coverage is dense in the 0°-135° direction; sparse in 135°-315° (a real biological field-of-view limit, not a bug) |
| **Population-vector encoding** | [`core.js ConnectomeDynamics`](core.js) computes the VPN circular weighted mean θ_VPN using **cos⁴-sharpened activation + strongly-tuned VPN weight ×2** (population vector coding), with accuracy 1°-21° (10× more stable than the three-stage TuBu relay) |
| **Dual-path anchoring** | θ_VPN simultaneously drives ER inhibition (the real VPN→TuBu→ER pathway) + a supplementary positive EPG injection (the direct VPN→EPG pathway, 22 synapses), with the two paths working in concert |
| **Measured accuracy** | Well-covered azimuths: 45° = **6°**, 90° = **10°**, 270° = **10°** (meeting the <20° target); poorly-covered azimuths are limited by the field of view (≈35°-80°) |
| **Interaction** | The top-bar "Visual frontend" button enables it; it can run alone (visual-only) or jointly with the sky compass (sky+visual) |

> **Key algorithm**: VPN population-vector coding bypasses the sparsity loss of the three-stage TuBu relay - rather than relying on each TuBu's absolute activation, it uses the weighted directional mean of all strongly-tuned VPNs to directly recover the visual azimuth. This is highly consistent with the fly's real neural coding. golden is unaffected, and verify **guards 5/5**.

---

## Real-connectome-driven MB spatial memory (KC→MBON, already integrated)

The MB mushroom-body memory is likewise upgraded to be driven by the real v783 connectome:

| Item | Description |
|---|---|
| **Data** | [`mb_dynamics_data.js`](mb_dynamics_data.js) (`window.MB_DYNAMICS`): 120 sampled KC (stratified downsampling from 5177) + 96 MBON + **490 real KC→MBON synapses**, exported by [`scripts/export_mb_dynamics.py`](../../scripts/export_mb_dynamics.py) |
| **Readout** | [`ConnectomeMemory`](core.js): position → sparse KC encoding (5%) → real KC→MBON weights read out the approach/avoidance value |
| **Polarity** | MBONs follow the neurotransmitter dichotomy: **inhibitory (GABA/GLUT) = approach channel**, **excitatory (ACH) = avoidance channel** (40 approach / 56 avoidance) |
| **Learning** | DAN dopamine modulates the KC→MBON synaptic gain according to reward/punishment (LTD/LTP), implementing spatial reward/punishment memory |
| **Fallback** | When `mb_dynamics_data.js` is absent, it automatically falls back to the hand-written `SpatialMemory` |

**Measured learning**: location A after 8 punishments → valence **−0.144 (learned to avoid)**; location B after 8 rewards → valence **+0.083 (learned to approach)**; revisiting location A is still biased negative (**spatial memory specificity**). The golden reference includes this MB learning trajectory.

---

## Real-connectome-driven PFL3 steering (already integrated)

The steering output circuit is likewise upgraded to be driven by the real v783 connectome:

| Item | Description |
|---|---|
| **Data** | [`steering_dynamics_data.js`](steering_dynamics_data.js) (`window.STEERING_DYNAMICS`): **PFL3 left/right populations, 12 each** (distinguished by side) + **24 real PFL3→DNa02 synapses**, exported by [`scripts/export_steering_dynamics.py`](../../scripts/export_steering_dynamics.py) |
| **Mechanism** | [`ConnectomeSteering`](core.js): the E-PG heading is compared with the FB goal vector; the right population responds to cos(Δθ−δ) and the left to cos(Δθ+δ); the left-right population activity difference, via real PFL3→DNa02 weights → **net turning ∝ sin(Δθ)** |
| **Biology** | The PFL3 left/right populations respond asymmetrically to the same Δθ because of the PB anatomical offset ±δ; this is the real structural basis of the fly's sin steering (side: right 12 / left 12) |
| **Fallback** | When `steering_dynamics_data.js` is absent, it falls back to the hand-written `steer()` |

**Measured steering curve**: Δθ=−90°→cmd −1.0, −45°→−0.71, +45°→+0.71, +90°→+1.0, fully exhibiting sin(Δθ).

---

## Real-connectome-driven M5 FB/hΔ vector planning (already integrated)

The **goal vector** required by PFL3 steering is encoded by the real **hΔ→PFL3** connectivity (no longer purely hand-written):

| Item | Description |
|---|---|
| **Data** | The steering data adds an **hΔ vector layer**: **190 hΔ neurons** + **251 real hΔ→PFL3 synapses** (projected after integrating PFN→hΔ 710 / hΔ→hΔ 1026), exported by [`scripts/export_steering_dynamics.py`](../../scripts/export_steering_dynamics.py) |
| **Mechanism** | [`ConnectomeSteering.hdTargetDrive/decodeHDTarget`](core.js): goal direction φ → activate hΔ with preferred direction ≈ φ → via real hΔ→PFL3 weights → goal input to each PFL3 (the real FB-vector-memory → steering pathway) |
| **Phase** | Each hΔ's preferred-direction phase is inferred from the circular mean of the phases of its target PFL3s |
| **Does not break golden** | Only the hΔ encoding/decoding methods are added; the `compute` main path is unchanged; the golden steering_curve and verify 5/5 are unaffected |

**Measured**: the real hΔ→PFL3 covers 24/24 PFL3s; a goal direction encoded by the real hΔ and then decoded has a direction error of **14.4° on average, 25° maximum** (12 directions sampled uniformly) - consistent goal-vector encoding directions under the real sparse connectome.

---

## All eleven modules made fully real (Gate 0 stage complete)

All 11 modules are driven by the real v783 connectome, forming a complete fly navigation circuit:

```
[M8 VPN 745 neurons] Visual frontend
         ↓ (population vector, cos⁴ sharpening)
[M4 TuBu 150] Sky compass → [M3 ER 278] Visual anchoring
                                 ↓ inhibition
[M9 PFN 437] Self-motion velocity ─→ [M1/M2 CX 153, W·H] E-PG compass + P-EN path integration
                                 ↓
[M7 MB KC120→MBON96] Spatial memory → [M5 hΔ 190] Vector planning
                                 ↓
         [M6 PFL3 24] sin(Δθ) steering → [M10 DNa02→DN] Motor output
                                 ↑
      [M11 APL/ExR/OA] Neuromodulatory gain (modulated throughout)
```

| Circuit layer | Modules | Real data |
|---|---|---|
| Sensory frontend | M4 SkyCompass + M8 VisualFrontend | TuBu 150 / VPN 745 |
| Compass core | M1 CompassCore + M2 PathIntegrator + M3 LandmarkAnchor | CX 153 + ER 278 |
| Self-motion | M9 SelfMotion | PFN 437 |
| Spatial memory | M7 SpatialMemory | KC 120 + MBON 96 |
| Planning & steering | M5 VectorPlanner + M6 SteeringController | hΔ 190 + PFL3 24 |
| Motor output | M10 MotorOutput | DNa02 2 + DN 30 |
| Neuromodulation | M11 StateModulator | APL/ExR/OA 32 |

**Measured**: a 3000-step run reaches **15 goals**, with 15 DAN learning events and a CX bump coherence of **0.88**. The golden reference contains three trajectories - CX bump + MB learning + PFL3 steering - and is deterministically reproducible (consistent MD5).

### golden verification gate (Stage 0 exit)

[`scripts/verify_golden.js`](../../scripts/verify_golden.js) re-runs the three dynamics with the current core.js and does a **per-item tolerance comparison** against the frozen [`cx_golden.json`](../../data/golden/), outputting quantified deviations and a gate decision (exit code 0/1, for CI / stage gates):

```bash
node scripts/gen_golden_reference.js # freeze golden
node scripts/verify_golden.js # verify the current implementation matches golden
```

Tolerances: heading 1° / coherence 0.02 / bump16 0.05 / valence 0.02 / steer_cmd 0.02.
- **Self-consistency**: the current implementation has a max deviation of heading 0.005° and 0.000 for the rest - all pass
- **Gate effectiveness**: deliberately perturbing a dynamics parameter (e.g. PEN gain) makes verify detect it immediately (heading deviation 179°) and exit with code 1 - proving the gate is not a rubber stamp

> This is the hard gate for the Stage 0→1 transition of the [`evolution roadmap`](../../SpaceIntelliSim/evolution-roadmap-software-to-asic.md): subsequent FPGA/ASIC implementations feed the same stimulus and reuse this comparison logic to decide "whether they match golden within tolerance".

---

## Interface (four panels)

| Panel | Content |
|---|---|
| **Neuron activation pathway graph** (main) | Nodes = neurons (sensory / intrinsic / memory / efferent ); stronger activation = brighter and larger; highlighted edges = information flowing; **click a neuron to trace its path** |
| **Embodied world** (top right) | Virtual fly + trail + goals / danger + landmarks; **click to place a goal** |
| **CX compass** (bottom left) | E-PG bump ring + current (green) / goal (yellow) / true (gray) heading |
| **Activation timeline heatmap** (bottom center) | Neuron × time, grouped by flow type (aligned with Figure 6c) |
| **Sidebar** | connectome stats / neuron details / navigation state / MB memory (KC sparsity / MBON approach-avoidance / DAN) / home vector / legend |

### New sidebar cards (real connectome)

| Card | Content |
|---|---|
| **Connectome** | Data source (FlyWire v783), neuron count, synaptic-connection count, excitatory/inhibitory edge counts |
| **Neuron details** | After clicking a neuron, shows its **cell_type / module / real root_id / number of upstream inputs / number of downstream outputs / activation-path size**, and provides a **FlyWire Codex jump link** (to view that real neuron's 3D morphology and full connectivity on the official platform) |

> **root_id precision note**: a FlyWire root_id is an 18-digit integer that exceeds JavaScript's safe-integer limit (2⁵³); parsing it as a number truncates its precision (e.g. `...194` → `...100`), causing the Codex link to point to a wrong/nonexistent neuron. Therefore in [`connectome_viz_data.js`](connectome_viz_data.js), `rootId` is stored as a **string**, and the Codex URL uses the standard parameters `?data_version=783&root_id=<id>`.

---

## Interaction

| Control | Effect |
|---|---|
| **Place food / Place danger** | Choose the goal type placed when clicking the world (Shift+click = danger) |
| **Click the world** | Place a goal at that location; the fly autonomously navigates toward it |
| **Click a neuron** | Highlight its full upstream/downstream activation-propagation path (click again to cancel), and show its real root_id/cell_type/connection counts + Codex link in the sidebar **Neuron details** card |
| **Darkness** | Turn off visual anchoring → watch the bump drift (pure path integration) |
| **Memory ON/OFF** | Toggle MB spatial-memory modulation |
| **Speed / ⏸ / ↻** | Adjust speed / pause / reset |

---

## Recommended experience

1. **Watch autonomous navigation**: the fly automatically turns toward and walks to the food; after reaching it, a new goal is generated automatically
2. **Trace an activation path**: click a `PFL3` or `MBON` neuron and see where the information comes from and goes to
3. **Spatial memory learning**: place a danger goal and observe the DAN trigger and the rising MBON avoidance value (LTD)
4. **Darkness drift experiment**: click and watch the bump drift slowly; restoring light corrects it immediately
5. **Watch functional differentiation in the heatmap**: in the bottom heatmap, different flow types (color bands) show different activation patterns (aligned with paper Figure 6)

---

## Validation

- All 5 JS files pass `node --check` syntax validation
- A headless 2000-step closed-loop run in Node: the fly successfully reaches **8 goals**, with the bump tracking the true heading to within only **3.3°**
- Fixed a PFL3 steering-direction bug (the net steering command is now correctly proportional to sin(Δθ))

---

## File structure

```
sis-pc/app/
├── index.html # Four-panel GUI layout + controls
├── core.js # 11 biologically aligned neural classes (ConnectomeDynamics / Memory / Steering /
│ # SelfMotion / MotorOutput / StateModulator + software fallback classes)
├── world.js # 2D embodied world (agent / goals / landmarks / trail / reward)
├── graph.js # Neuron activation pathway graph (build / render / click-to-trace)
├── viz.js # Embodied view + CX compass + activation timeline heatmap
├── app.js # Main controller: 11-module closed-loop orchestration + rendering + interaction
├── serve.py # Development server (cache-busting)
│
├── cx_dynamics_data.js # M1-M4: CX 153 neurons + ER 278 + TuBu 150 (2026 signed edges)
├── mb_dynamics_data.js # M7: KC 120 + MBON 96 (490 synapses)
├── steering_dynamics_data.js# M5-M6: hΔ 190 + PFL3 24 (251+24 synapses)
├── visual_frontend_data.js # M8: VPN 745 (16244 synapses)
├── self_motion_data.js # M9: PFN 437 (710 PFN→hΔ + 162 EPG→PFN)
├── motor_output_data.js # M10: DNa02 2 + DN 30 (30 synapses)
├── state_modulator_data.js # M11: APL/ExR/OA 32 (10865 synapses)
├── connectome_viz_data.js # Visualization connection graph (88 neurons / 638 synapses)
│
└── README.md # This file
```

---

## Real FlyWire v783 connectome (already integrated)

The neuron activation pathway graph **has been upgraded from a hand-written simplified graph to a real FlyWire v783 connectome subgraph**:

| Item | Description |
|---|---|
| **Data source** | [`data/connectome/walk_small.pt`](../../data/connectome/) → exported by [`scripts/export_viz_graph.py`](../../scripts/export_viz_graph.py) |
| **Output** | [`connectome_viz_data.js`](connectome_viz_data.js) (`window.CONNECTOME`, 88 neurons / 638 synaptic connections) |
| **Authenticity** | Each node carries a **real root_id + cell_type** (e.g. `ExR1` root 720575940615101700); edges carry **real signed weights** (excitatory white / inhibitory red) |
| **Module mapping** | Real CX/MB neurons are grouped by function into 12 modules: SEN/VIS/ER/EPG/PEN/KC/DAN/MBON/FB/PFL/DN/MOT |
| **Fallback** | If `connectome_viz_data.js` is missing, [`graph.js`](graph.js) automatically falls back to the built-in hand-written graph (`buildSynthetic`) |

> When you click any neuron, the title bar shows its **real root_id and cell_type**; path tracing is based on a BFS over the upstream/downstream of the real connectome.
> To regenerate: `.venv/bin/python scripts/export_viz_graph.py` (change `--per-module` to adjust the number of neurons shown per module).

## Future evolution directions

**Completed (Gate 0 stage):**
- ~~Integrate the real FlyWire v783 connectome subgraph~~ (connectome_viz_data.js)
- ~~Make all 11 modules M1-M11 real~~ (driven by FlyWire v783)
- ~~golden reference gate verify_golden 5/5~~ (deterministically reproducible)

**Remaining Gate 0→1 items:**
- **S8 L3 alignment audit report** (write up the L1-L3 phenomena against nature_align_spec.md as a formal report)
- **Fixed-point pre-study** (Q8.8 fixed-point vs float accuracy comparison, a prerequisite study for the FPGA route)

**Subsequent large-scale work:**
- **S5 embodied closed loop** - interface with MuJoCo + flybody real 3D simulation (high cost, start on demand)
- **S6 GPU acceleration** - PyTorch parallel multi-fly population simulation
- **Gate 0→1** - FPGA Verilog compiler (connectome → RTL)
```
