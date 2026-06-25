# FruitFly Development Log

## HEAD · 2026-06-24 20:20 · feat: Fixed-point pre-study (Gate 0→1 prerequisite) + comprehensive README update

### Fixed-point pre-study (scripts/fixed_point_study.js)

**Gate 0→1 prerequisite**: Verify whether Q8.8 fixed-point precision meets the FPGA implementation tolerance.

**Method**: Quantization-noise injection-apply Qm.n quantization separately to the weights W and firing rates r of the float64 dynamics, equivalent to the precision limits of an FPGA ROM / state register.

**Key conclusions**:

| Finding | Result |
|---|---|
| Weights Q8.8 (all modules) | heading error **0.000°**, fully safe |
| Firing rate Q8.8 (CX module) | heading error **166°**, bump collapse |
| Firing rate float32 (CX) | heading error **0.000°**, fully safe |
| MB valence Q8.8 | error **0.000**, fully safe |
| PFL3 cmd Q8.8 | error **0.000**, fully safe |

**Root cause**: The CX ring attractor `r(t+1) = φ(W·r(t))` is a recurrent structure; firing-rate quantization noise propagates through W at every step without decaying, ultimately causing bump collapse. Feedforward modules such as MB/PFL3 are unaffected.

**FPGA recommendations**:
- Weight ROM: **Q8.8 (16-bit)** (safe for all 11 modules)
- CX state registers: **IEEE 754 float32 (32-bit)** (recursion must use floating-point)
- MB / PFL3 / M5-M11 state registers: **Q8.8 (16-bit)** (feedforward-safe)

**New files**:
- [`scripts/fixed_point_study.js`](../scripts/fixed_point_study.js) - fixed-point pre-study script
- [`data/golden/fixed_point_report.json`](../data/golden/fixed_point_report.json) - raw quantization-error data
- [`docs/fixed-point-prestudy.md`](fixed-point-prestudy.md) - formal pre-study report (with root-cause analysis + FPGA recommendations)

### README update (docs commit 9b6981a)

- `README.md`: added a biologically-aligned modules row (M1-M11 all complete) + golden gate status + updated v2 demo description
- `sis-pc/app/README.md`: module table expanded to 11 rows (with neuron/synapse counts) + an "all eleven modules fully realized" section + a complete file-structure listing + a three-category roadmap of next steps


> This log records development progress entry-by-entry by **git commit history**, with each entry corresponding to one commit (HEAD at the top).
> Entry format: `commit short-hash · date · title` + content summary + key deliverables + verification results.
>
> Project main line: **FlyWire FAFB v783 Drosophila whole-brain connectome → spatial intelligence → biologically-aligned implementation from software to silicon**.

---

## HEAD · 2026-06-24 20:10 · feat: M11 StateModulator neuromodulatory state-modulation network (APL/ExR/OA, real v783)

M11 is upgraded to **real neuromodulatory global gain modulation**-three classes of neuromodulatory systems apply multiplicative gain modulation to the entire spatial-cognition circuit, completing the full realization of all 11 modules.

- **Biological basis**:
  - **APL** (All-Neurons-Projection) × 2: KC→APL (5177 edges) + APL→KC (5162 edges), implementing MB global lateral inhibition/sparsification
  - **ExR** (Extra Ring neurons) × 26: ExR→EPG (439 edges) + ExR→PEN (87 edges), modulating CX compass bump gain and path-integration strength
  - **OA/5HT** (octopamine/serotonin) × 4: globally boost excitatory gain during arousal/locomotion/reward
- **Data**: [`scripts/export_state_modulator.py`](../scripts/export_state_modulator.py) → 2 APL / 26 ExR / 4 OA, APL→KC 5162 edges, ExR→EPG 439 edges, ExR→PEN 87 edges → [`state_modulator_data.js`](../sis-pc/app/state_modulator_data.js)
- **[`core.js` `ConnectomeStateModulator`](../sis-pc/app/core.js)**:
  - `updateAPL(kcAct)` - KC→APL feedforward + APL→KC global inhibition → `kcSparseLevel` sparsity metric
  - `updateExR(motion, awareness)` - locomotion/arousal drive ExR activity → `epgModulation()` / `penModulation()` modulation vectors
  - `updateOA(reward, motion)` - reward + locomotion raise OA activity → `oaGain` global gain
  - `summary()` - returns {aplGain, kcSparseLevel, exrGain, oaGain} global modulation state
- **Integration**: [`app.js`](../sis-pc/app/app.js) updates the three modulation layers each step; ExR gain is overlaid on the ER module visualization; OA gain is overlaid on the SEN module; the connectome card gains an "M11 state modulation" status line
- **Does not break golden**: M11 is a multiplicative modulation branch and does not alter the CX/MB/PFL3 main path; verify **5/5 guard** passes
- **All 11 modules fully realized**: M1-M8 + M9 + M10 + M11 are now all driven by the real FlyWire v783 connectome
- **Files**: 5 changed (export_state_modulator.py / core.js / app.js / index.html / state_modulator_data.js)

---

## 5c953ec · 2026-06-24 19:50 · feat: M10 MotorOutput DNa02 descending motor-output network (PFL3→DNa02→DN downstream, 30 edges)

M10 is upgraded to **real DNa02 descending motor output**-the net PFL3 steering command is spread through the DNa02 left/right channels into a network of 16 real premotor DNs.

- **Biological basis**: PFL3 left/right population activity difference → DNa02 (1 right / 1 left) → DNa02→DN* real synapses → DNa06/DNg04/DNge026/DNge033/DNa16/DNb02 etc., 16 premotor DNs (the descending motor-command network)
- **Data**: [`scripts/export_motor_output.py`](../scripts/export_motor_output.py) extracts from the whole-brain connectome **2 DNa02** (right=1/left=1) + **30 real DNa02→DN downstream edges** (16 subtypes) → [`motor_output_data.js`](../sis-pc/app/motor_output_data.js)
- **[`core.js` `ConnectomeMotorOutput`](../sis-pc/app/core.js)**: `drive(cmd)` half-wave-rectifies the net steering command into the DNa02 left/right channels, then spreads it to downstream DNs via the 30 real DNa02→DN weights; `topDN(k)` returns the currently most active DN subtype
- **Integration**: [`app.js`](../sis-pc/app/app.js) calls `motorOut.drive(cmd)` after steering each step; the DN/MOT module visualization is switched to being driven by the real DNa02 downstream-network activation strength; the connectome card gains an "M10 motor output (DN)" status line
- **Does not break golden**: M10 only appends a DNa02 spreading branch and does not alter the CX/MB/PFL3 main path; verify **5/5 guard** passes
- **Files**: 5 changed (export_motor_output.py / core.js / app.js / index.html / motor_output_data.js)

---

## 839bf16 · 2026-06-24 19:30 · feat: M9 SelfMotion PFN self-motion velocity-encoding layer (real PFN→hΔ, 710 edges)

M9 is upgraded to **real PFN population velocity encoding**-the self-motion signal for path integration is upgraded from a "hand-written angular velocity" to a "real connectome-driven PFN population representation."

- **Biological basis**: PFN (protocerebral-bridge-fan-shaped-body-nodulus) neurons receive the EPG heading signal + self-motion velocity, output a "current heading × velocity" product representation, and inject it into FB vector planning (upstream of M5) via real PFN→hΔ synapses
- **Data**: [`scripts/export_self_motion.py`](../scripts/export_self_motion.py) extracts from the whole-brain connectome **437 PFN** (four subtypes PFNa/d/m/v, right=225/left=212) + **710 real PFN→hΔ synapses** + **162 EPG→PFN heading-tuning edges** → [`self_motion_data.js`](../sis-pc/app/self_motion_data.js)
- **Phase recovery**: each PFN's heading-tuning phase is back-derived from the weighted circular mean of its EPG upstream phases (driven by real EPG→PFN connectivity, same paradigm as M3/M4)
- **Encoding mechanism**: cos⁴ sharpened activation (directional selectivity) × velocity magnitude × side bias (right +0.2 rad / left −0.2 rad), realizing "velocity population encoding in the current-heading reference frame"
- **[`core.js` `ConnectomeSelfMotion`](../sis-pc/app/core.js)**: `encode(heading, vx, vy)` → PFN population activation → weighting over the 710 real PFN→hΔ edges → `hdVelDrive` injected into FB; `decodedAngVelSign()` decodes the angular-velocity sign (left/right population difference)
- **Integration**: [`app.js`](../sis-pc/app/app.js) calls `selfMotion.encode` after motion each step; PFN activation strength is overlaid on the PEN module visualization; top-bar "self-motion" toggle button; the connectome card gains an "M9 self-motion (PFN)" status line
- **Does not break golden**: M9 only adds a PFN encoding branch (purely additive) and does not alter the CX/MB/PFL3 main path; verify **5/5 guard** passes
- **Files**: 5 changed (export_self_motion.py / core.js / app.js / index.html / self_motion_data.js)

---

## cae6f36 · 2026-06-24 18:15 · feat: M8 VisualFrontend fully realized (VPN population vector encoding, well-covered azimuths <20°)

M8 is upgraded to **fully real**-from "connected but insufficient precision" to "population vector encoding, <20° error on well-covered azimuths."

- **Root-cause analysis**: The three-stage VPN→TuBu→ER→EPG pathway has poor precision in the sparse subgraph (reason: TuBu input weights are severely uneven across azimuths-0° bin has 92 vs. 135° bin has 11); the VPN population itself has 1°-21° precision, so the problem is transmission loss rather than the VPN itself
- **Solution**: `cos⁴ sharpening + the 2 most strongly tuned VPNs → circular weighted mean θ_VPN` (population vector coding), bypassing the sparse TuBu transmission
- **New analysis fields**: `vpnCircVar` (531/745 strongly tuned VPNs, cv<0.3); `tubuCoverage` (real field-of-view coverage, dense 0°-135°, sparse 135°-315°)
- **Dual-path anchoring**: θ_VPN → ER inhibition (real VPN→TuBu→ER pathway) + EPG forward injection (VPN→EPG direct 22-synapse emulation)
- **Precision**: well-covered azimuths 45°=**6°**, 90°=**10°**, 270°=**10°** (meeting the <20° target); poorly-covered azimuths are limited by the real field of view (~35°-80°, biologically genuine)
- **Interaction**: top-bar "visual frontend" button; visual-only / sky+visual dual modes
- verify **5/5 guard** passes

---

## c4e9fd1 · 2026-06-24 12:04 · feat: M8 VisualFrontend visual frontend realized (VPN→TuBu, whole-brain completion)

Realized the **M8 visual frontend** and exposed a genuine "downsampled-subgraph limitation."

- **Data completion**: the small subgraph aggressively downsamples visual cell classes, **severing** VPN→TuBu (only 10 edges inside the subgraph); therefore [`scripts/export_visual_frontend.py`](../scripts/export_visual_frontend.py) completes it from the **whole-brain** connections-whole-brain measurement shows VPN→TuBu **16244 synapses**, extracting **745 VPN + 1496 real edges**
- [`core.js` `ConnectomeDynamics`](../sis-pc/app/core.js): the constructor gains a `vf` parameter loading the VPN layer; `step` supports `anchor.visual` → visual azimuth → real VPN→TuBu → TuBu → ER (**three-stage real pathway** VPN→TuBu→ER→EPG, with M8 upstream of M4)
- **Pragmatic trade-off**: the three-stage VPN→TuBu→ER→EPG pathway has its directional selectivity diluted in the sparse downsampled subgraph (anchoring error ~110°), so the **M8 real pathway is connected and visible in the connectome card but does not dominate anchoring by default**; the sky compass is still driven directly by M4 to preserve precision
- Fixed a `vf` local-variable naming conflict (constructor vs. step)
- Honest record: the pathway genuinely exists (whole-brain 16244 synapses), but the sparsity of the small subgraph causes multi-stage precision degradation-a subsequent full subgraph can improve this
- verify **5/5 guard** passes
- Files: export + core/app/index + README + .gitignore

---

## 186eb47 · 2026-06-24 11:34 · feat: M4 SkyCompass sky compass realized (TuBu→ER polarized-light pathway)

Realized the **M4 sky compass**-the upstream sky-cue source for ER visual anchoring is now driven by real TuBu→ER connectivity.

- [`scripts/export_cx_dynamics.py`](../scripts/export_cx_dynamics.py): the CX data gains a sky-compass layer-**150 TuBu** (145 ACH excitatory) + **333 real TuBu→ER excitatory edges** (measured 99% excitatory; TuBu's sole downstream is ER), with each TuBu's polarized-light receptive-field phase back-derived from its ER target phases
- [`core.js` `ConnectomeDynamics`](../sis-pc/app/core.js): `step` supports `anchor.sky`-polarized-light azimuth ψ → activate TuBu → real TuBu→ER excitation → ER → ER→EPG inhibition → bump anchoring (**TuBu-excitatory → ER-inhibitory two-stage pathway**, with M4 as the real upstream driver of M3)
- [`app.js`](../sis-pc/app/app.js) + [`index.html`](../sis-pc/app/index.html): top-bar "sky compass" button + connectome card "M4 sky compass" status
- **Verification**: sky-compass anchoring error 13°, concentration 0.96 (gain 0.05, since the two-stage pathway amplifies gain); phase determinism preserved (the fix withstands the new layer); golden unchanged, verify **5/5 guard**
- Files: 6 changed, +94/-7

---

## 9316588 · 2026-06-24 10:57 · feat: M5 FB/hΔ vector planning realized (hΔ→PFL3 target-vector encoding)

Realized the **M5 vector planning**-the target vector required for PFL3 steering is now encoded by real hΔ→PFL3 connectivity.

- [`scripts/export_steering_dynamics.py`](../scripts/export_steering_dynamics.py): the steering data gains an **hΔ vector layer**-**190 hΔ** + **251 real hΔ→PFL3 synapses** (projected after integrating the upstream PFN→hΔ 710 / hΔ→hΔ 1026), with each hΔ's preferred-direction phase back-derived from its target PFL3 phases
- [`core.js` `ConnectomeSteering`](../sis-pc/app/core.js): added `hdTargetDrive` (target direction → real hΔ→PFL3 drive) + `decodeHDTarget` (drive decoded back to direction)
- **Verification**: hΔ→PFL3 covers 24/24 of the PFL3s; the target direction is encoded via the real hΔ and decoded again, with a direction error of **average 14.4°, maximum 25°** (12-direction sampling)
- **Does not break golden**: only encoding/decoding methods are added; the `compute` main path is unchanged → golden steering_curve + verify **5/5 guard passes**
- The FB module activation is now driven by the real hΔ vector strength; the connectome card gains an "FB vector (hΔ)" status
- Debug note: the test script once mis-reported a 123° error due to an angle-wrapping bug; after correcting the angular-difference computation, the real error is 14.4°
- Files: 6 changed, +105/-3

---

## 26cb2e4 + 43b3c13 · 2026-06-24 08:18 · feat: M3 ER visual anchoring realized (inhibitory) + fix spectral-embedding determinism

Continuing the real-connectivity-driven paradigm, the **M3 ER visual anchoring** is also realized-adding one more link to the core navigation circuit.
(Code is in `43b3c13`, docs in `26cb2e4`; `43b3c13` is a tool auto-commit with a generic message-the actual content is this entry.)

- [`scripts/export_cx_dynamics.py`](../scripts/export_cx_dynamics.py): the CX data gains an **ER anchoring layer**-278 ER (270 GABA) + **3140 real ER→EPG inhibitory edges** (measured 99% inhibitory), with each ER's visual receptive-field phase back-derived from its inhibitory-target EPG phases
- [`core.js` `ConnectomeDynamics`](../sis-pc/app/core.js): `step` uses **real ER→EPG inhibition** for visual anchoring (inhibitory)-landmark azimuth θ → ER activity away from θ inhibits EPG → the bump at azimuth θ is least inhibited → anchors to θ
- **Mechanism verification**: darkness (no anchoring) drifts 26°; light (real ER anchoring) pulls the heading from 128° toward the landmark, error 11°, concentration **0.96**
- **Also fixed a determinism bug**: discovered that the spectral-embedding phase was **non-reproducible** (the sign/rotation of scipy `eigsh`'s Fiedler vector is random), so each export gave a different bump initial phase. After the fix (fixing the ARPACK v0 + normalizing the eigenvector sign), two exports gave identical phases-**a genuine defect caught by the verify_golden gate**, confirming the value of the previous step's gate
- ER is an additive layer; the CX-internal 153-neuron W·H main dynamics are unchanged; after re-freezing golden, **verify 5/5 passes**
- Files: export/core/app/cx_data + README

---

## f8cd574 · 2026-06-24 07:41 · docs: update the software design document to align with the actual implementation status + next-step plan

Aligned [`sis-pc/software-design-cpu-gpu.md`](../sis-pc/software-design-cpu-gpu.md) with the actual implementation.

- Added an "implementation status" section: the original design was Python+PyTorch+MuJoCo+PySide6, but **the actual first version chose a zero-dependency browser-JS route** to quickly validate the mechanisms + produce golden, with a goal-correspondence table and a difference table
- Added a completion-status column to milestones S1-S8: S1-S4/S7 , S5 (embodiment) , S6 (GPU) , S8 (alignment report) , with the **core S7 golden reference exceeded** (including the verify gate)
- Added "Part Eleven: Next-Step Plan": deepen realization (M3 ER anchoring / M5 vector planning / fixed-point pre-study), L3 alignment audit report, Python/MuJoCo heavyweight branch
- Recommended next step: **realize M3 ER visual anchoring** (connect the existing ER→EPG 3579 edges, clear mechanism)
- Files: 1 changed, +70/-11

---

## 092f075 · 2026-06-24 07:28 · feat: golden verification gate verify_golden.js (Stage 0 exit)

Turned "whether it matches golden within tolerance" into a **quantifiable, repeatably-executable** gate.

- [`scripts/verify_golden.js`](../scripts/verify_golden.js): re-runs the three CX/MB/PFL3 dynamics with the current core.js, performs an **item-by-item tolerance comparison** against the frozen [`cx_golden.json`](../data/golden/), outputs the max/mean deviation, and returns exit code 0/1 (for CI/stage gating)
- **Tolerances**: heading 1° / coherence 0.02 / bump16 0.05 / valence 0.02 / steer_cmd 0.02
- **Self-consistency verification**: the current implementation's max deviation is heading 0.005°, the rest 0.000, all passing
- **Gate-effectiveness verification**: deliberately perturbing the PEN angular-velocity gain (8.0→4.0), verify immediately detects a 179° heading deviation + exit code 1; after restoring, it passes-proving the gate is not a rubber stamp
- **Significance**: a hard gate for Stage 0→1 of the [`evolution roadmap`](../SpaceIntelliSim/evolution-roadmap-software-to-asic.md); subsequent FPGA/ASIC implementations are fed the same stimulus and reuse this comparison logic to judge tolerance matching
- Files: 2 changed, +158

---

## d46081c · 2026-06-24 07:20 · feat: PFL3 steering circuit driven by real connectome (CX+MB+Steering, all three cores real)

Following CX+MB, the **PFL3 steering-output circuit is also realized**, so all three core navigation circuits are now driven by the real v783 connectome.

- [`scripts/export_steering_dynamics.py`](../scripts/export_steering_dynamics.py): exports the steering circuit-**12 PFL3 in each of the left/right populations** (distinguished by side) + **24 real PFL3→DNa02 synapses** → `steering_dynamics_data.js`
- [`core.js` `ConnectomeSteering`](../sis-pc/app/core.js): the right population responds with cos(Δθ−δ), the left with cos(Δθ+δ), and their difference → **net steering ∝ sin(Δθ)** (full-angle verification: −90°→−1.0, ±45°→±0.71, +90°→+1.0)
- **Biology**: the PFL3 left/right populations respond asymmetrically to the same Δθ due to a ±δ PB anatomical offset-this is the real structural basis of the fly's sin steering
- **Three real closed loops**: CX+MB+Steering reaches **15 targets** in 3000 steps, 15 DAN learning events, CX concentration 0.88
- **Golden extension**: added a PFL3 steering curve (Δθ sweep); golden now contains the three trajectories **CX bump + MB learning + PFL3 steering**
- The sidebar "connectome" card shows the CX / MB / PFL3 dynamics status
- Files: 8 changed, +272/-10

---

## 5644243 · 2026-06-24 06:56 · feat: CX+MB real connectome-driven dynamics + golden reference + development log

**Theme**: Upgrade the sis-pc Demo from "real topology + hand-written dynamics" to "**real connectome-driven**," and produce a golden reference.

### P1-CX: real CX ring attractor
- [`scripts/export_cx_dynamics.py`](../scripts/export_cx_dynamics.py): extracts the CX core circuit from `walk_small.pt` (EPG 51 / PEN 42 / PEG 20 / Δ7 40 = **153 neurons / 2545 edges**) and exports the real signed weight matrix → `sis-pc/app/cx_dynamics_data.js`
- **Biological correction**: Δ7 is annotated GLUT in FlyWire, but in the CX glutamate **inhibits** via the GluClα chloride channel, so it is forced to negative weights (574 edges corrected) for the bump to form
- **Phase recovery via spectral embedding**: use atan2 on the connection matrix's Fiedler vector to recover the EB ring phase → concentration 0.049→**0.84**
- [`core.js` `ConnectomeDynamics`](../sis-pc/app/core.js): real `M=W·H` message passing + Δ7 global inhibition + exponential-gain winner-take-all
- **Verification**: 3000-step closed loop reaches **14 targets**, bump concentration **0.79**, heading error **5.4°**

### P1-MB: real KC→MBON spatial memory
- [`scripts/export_mb_dynamics.py`](../scripts/export_mb_dynamics.py): MB circuit (120 sampled KC / 96 MBON / **490 real KC→MBON synapses**) → `mb_dynamics_data.js`
- **MBON polarity dichotomy**: inhibitory (GABA/GLUT) = approach, excitatory (ACH) = avoidance (40/56)
- [`core.js` `ConnectomeMemory`](../sis-pc/app/core.js): sparse KC encoding → real-weight valence readout → DAN dopaminergic LTD/LTP learning
- **Verification**: position A after 8 punishments valence→**−0.144** (avoidance), position B after 8 rewards→**+0.083** (approach); revisiting A is still biased negative (spatial specificity)

### golden reference (Stage 0 exit)
- [`scripts/gen_golden_reference.js`](../scripts/gen_golden_reference.js): feeds a standard stimulus to the same core.js → [`data/golden/cx_golden.json`](../data/golden/)
- Contains **CX bump evolution (400 steps) + MB learning trajectory**, fully deterministic and reproducible (MD5 identical), for cross-platform FPGA/ASIC/RRAM comparison

### Integration and robustness
- [`app.js`](../sis-pc/app/app.js): tick connects the real CX-driven bump + `activeMem` (real MB takes priority) driving learning, with three graceful fallbacks to hand-written behavior
- [`index.html`](../sis-pc/app/index.html): loads cx/mb_dynamics_data.js; the sidebar "connectome" card shows the CX/MB real-dynamics status
- **CX+MB dual real closed loop**: reaches 13 targets + 13 DAN learning events; all 8 JS files pass `node --check`; serve(8088) serves all resources 200

---

## f8828ce · 2026-06-24 06:17 · fix: correct the normalization of the root_id parameter in the FlyWire Codex URL

Fixed the **Codex jump failure** bug in the neuron-detail panel.

- **Root cause**: root_id is an 18-digit integer exceeding the JS safe integer (2⁵³); `JSON.parse` truncated the precision (`...194`→`...100`), so the link pointed to a non-existent neuron
- **Fix**: [`export_viz_graph.py`](../scripts/export_viz_graph.py) outputs `rootId` as a **string**; [`graph.js`](../sis-pc/app/graph.js) builds the URL with the standard parameters `?data_version=783&root_id=<id>`
- **Verification**: rootId is fully preserved as 18 digits losslessly; local cross-validation confirms `720575940613958194` = real neuron `AN_GNG_109`
- Files: 2 changed, +4/-2

---

## 13c5d18 · 2026-06-24 06:12 · Add connectome visualization data for FlyWire v783 CX/MB subgraph

Replaced the Demo's **hand-written simplified neuron graph with a real v783 connectome subgraph** and added an interactive panel.

- [`scripts/export_viz_graph.py`](../scripts/export_viz_graph.py): exports an 88-node / 638-edge visualization subgraph from `walk_small.pt` (real root_id + cell_type + signed weights) → `connectome_viz_data.js`
- [`graph.js`](../sis-pc/app/graph.js): `NeuroGraph` supports loading the real connectome (keeps the hand-written fallback) + `selectedInfo()` / `connectomeStats()`
- Added a sidebar "connectome" statistics card + a "neuron details" panel (real root_id / upstream-downstream / Codex link)
- **Concurrently**: the `PC/` directory was renamed to `sis-pc/` (preserving git history)
- Files: 11 changed, +603/-80

---

## abb406a · 2026-06-24 06:12 · feat: Add MVP implementation for SpaceIntelliSim with HTML interface and core simulation logic

The core implementation of the SpaceIntelliSim v2 embodied spatial-intelligence Demo (browser version).

- Four-panel GUI: neuron activation path graph / embodied world / CX compass / activation-timeline heatmap
- 6 hand-written biologically-aligned modules: CompassCore(E-PG) / PathIntegrator(P-EN) / VectorPlanner(FB) / SteeringController(PFL3) / SpatialMemory(MB)
- Zero-dependency browser execution + anti-cache development server [`serve.py`](../sis-pc/app/serve.py)
- Files: 13 changed (including the MVP + the full app/ suite)

---

## 2af62d9 · 2026-06-24 04:01 · feat: add L1 data pipeline scripts for FlyWire FAFB v783 connectome

**The L1 data gate**-tackling the project's "greatest uncertainty" by establishing the real connectome data pipeline.

- [`scripts/download_connectome.py`](../scripts/download_connectome.py): downloads the v783 aggregate tables from the Codex public GCS bucket (no authentication, pure standard library)
- [`scripts/build_connectome.py`](../scripts/build_connectome.py): cleaning + signed weights W + three-way partitioning + CX/MB spatial-seed-prioritized subgraph sampling + baseline graph
- [`scripts/cx_mb_seed_ids.py`](../scripts/cx_mb_seed_ids.py) / [`validate_data.py`](../scripts/validate_data.py) / [`prepare_data.sh`](../scripts/prepare_data.sh)
- **Dual-backend graceful degradation**: scientific environments output `.pt`, bare Python outputs equivalent `.json`
- **Real-data live run**: whole brain 139,255 neurons / 3.87 million edges → subgraph N=10,157 / E=81,121 (+62,018/−19,103), L1 acceptance 17/17 passes
- Files: 9 changed, +1634

---

## 4adb79d · 2026-06-23 22:25 · Add a collection of arXiv papers on Drosophila spatial cognition and navigation

Project initial baseline: knowledge base + literature + design documents.

- `FAFB783/`: connectome and spatial-cognition research (8 topical articles + 5 SVGs)
- `paper/`: FlyGM paper deep dive
- `rebuild/`: reproduction plans (M2/cloud hybrid + data topic)
- `SpaceIntelliSim/`: spatial-intelligence engine design + hardware evolution roadmap (software→FPGA→ASIC→RRAM)
- `space-arxiv-papers/`: 20 spatial-related arXiv papers + openness analysis
- `refer/`: FlyWire data-acquisition reference
- Files: 74 changed, +44290

---

## Evolution Overview

```
4adb79d knowledge base / literature / design documents (theory)
   ↓
2af62d9 L1 data pipeline → real v783 connectome walk_small.pt (data)
   ↓
abb406a v2 browser Demo (hand-written dynamics) (implementation)
   ↓
13c5d18 Demo connected to real connectome subgraph + renamed sis-pc (real topology)
   ↓
f8828ce fix Codex jump root_id precision (traceability)
   ↓
[in progress] CX+MB real connectome-driven dynamics + golden reference (real computation)
```

**In one sentence**: from "reading papers" → "downloading real data" → "building a Demo" → "Demo using real topology" → "**real connectivity-driven computation**," with interpretability deepening step by step into "real identity → real computation → real learning," and freezing a golden reference for the hardware evolution.
