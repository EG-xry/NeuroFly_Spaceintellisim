# SpaceIntelliSim - Spatial Intelligence Simulation Engine · Detailed Proposal

> **Project codename**: SpaceIntelliSim (Spatial Intelligence Simulation Engine)
> **Core idea**: Building on a comprehensive study of the *Drosophila* spatial system in FlyWire FAFB v783, construct a **digitally simulated spatial-cognition system** that strictly follows the **Nature Align** principle - every computational module corresponds to a real neural circuit and mechanism in the fly.
>
> **Design basis** (this project's FAFB783 research):
> - [`../FAFB783/spatial-neurons-and-mechanisms.md`](../FAFB783/spatial-neurons-and-mechanisms.md) (CX compass + MB memory)
> - [`../FAFB783/spatial-mechanisms-supplement.md`](../FAFB783/spatial-mechanisms-supplement.md) (PFL vector navigation, home vector, polarized-light compass, etc.)
> - [`../FAFB783/unknown-space-exploration-mechanisms.md`](../FAFB783/unknown-space-exploration-mechanisms.md) (cold start, active inference)
> - [`../FAFB783/spatial-function-subsystem-distribution.md`](../FAFB783/spatial-function-subsystem-distribution.md) (cross-subsystem pathways)
> - [`../FAFB783/flywire-v783-subsystems.md`](../FAFB783/flywire-v783-subsystems.md) (the 9 major subsystems)

---

## Part 1: Vision and Positioning

### 1.1 One-sentence definition

SpaceIntelliSim is a **biologically aligned spatial intelligence simulation engine** - it digitally, modularly, and computably reproduces the highly efficient spatial-cognition mechanism by which the fly brain solves "where am I, which way am I facing, how do I get there" using only a few hundred neurons, serving as the spatial-cognition brain of an embodied agent (virtual fly / robot).

### 1.2 Why (motivation)

| Pain point | SpaceIntelliSim's answer |
|---|---|
| Traditional SLAM has high compute/power cost | Borrow the fly's extreme efficiency of "mapping and navigation with a few hundred neurons" |
| Deep RL is a black box, not interpretable | Each module maps to a real neural circuit; the computation is transparent and interpretable |
| Lack of biologically aligned spatial models | Strict Nature Align, aligned layer by layer from connectome to mechanism |
| FlyGM lacks a dedicated spatial-cognition module | Serve as FlyGM's spatial-cognition enhancement component |

### 1.3 Three design principles

1. **Nature Align**: every module must map to a real neuron/circuit in FlyWire v783; non-biological structures "designed from scratch" are forbidden.
2. **Modular**: organized into pluggable modules by fly subsystem/brain region.
3. **Embodied**: must run in a sensory-motor closed loop, not as offline static computation.

---

## Part 2: Nature Align Architecture Overview

### 2.1 Module ↔ biological-circuit alignment table (core)

Every computational module of SpaceIntelliSim is strictly aligned to one fly neural circuit:

| # | SpaceIntelliSim module | Biological alignment target (FlyWire v783) | Subsystem | Computational function |
|---|---|---|---|---|
| M1 | **CompassCore** | EB ring attractor / E-PG | Central(CX) | Encode current heading (heading bump) |
| M2 | **PathIntegrator** | P-EN / P-EG | Central(CX-PB/NO) | Update heading/position by integrating self-motion |
| M3 | **LandmarkAnchor** | ER (Ring) + Hebbian | Central(CX) ← Visual Projection | Calibrate the compass against visual landmarks |
| M4 | **SkyCompass** | DRA polarized-light pathway | Sensory → Central | Global absolute direction reference |
| M5 | **VectorPlanner** | FB / hΔ | Central(CX-FB) | Compute goal-direction vector and home vector |
| M6 | **SteeringController** | PFL2/PFL3 | Central(CX-PB) | Angle difference → sin proportional steering |
| M7 | **SpatialMemory** | MB: KC/DAN/MBON | Central(MB) | Write/retrieve landmark-reward associations |
| M8 | **VisualFrontend** | Optic + Visual Projection | Optic/VP | Optic flow, landmark features, looming detection |
| M9 | **SelfMotionSensor** | Ascending + mechanosensation | Ascending/Sensory | Gait/speed/angular-velocity feedback |
| M10 | **MotorOutput** | Descending → Motor | Descending/Motor | Steering command → real action |
| M11 | **StateModulator** | Endocrine + neuromodulation | Endocrine | Hunger/circadian modulation of spatial strategy |

> **Nature Align iron rule**: any new module must first answer "which fly circuit does it correspond to?", otherwise it is not admitted.

### 2.2 System architecture diagram

```mermaid
flowchart TB
    subgraph SENSE["Sensory input layer (Optic/Sensory/Ascending)"]
        M8["M8 VisualFrontend<br/>optic flow/landmark/looming"]
        M4["M4 SkyCompass<br/>polarized-light compass"]
        M9["M9 SelfMotionSensor<br/>gait/angular velocity"]
    end

    subgraph CORE["Spatial computation core (Central: CX + MB)"]
        M1["M1 CompassCore<br/>heading bump (E-PG)"]
        M2["M2 PathIntegrator<br/>path integration (P-EN)"]
        M3["M3 LandmarkAnchor<br/>landmark anchoring (ER)"]
        M5["M5 VectorPlanner<br/>goal vector (hΔ)"]
        M6["M6 SteeringController<br/>sin steering (PFL3)"]
        M7["M7 SpatialMemory<br/>KC/DAN/MBON"]
    end

    subgraph ACT["Motor output layer (Descending/Motor)"]
        M10["M10 MotorOutput<br/>steering→action"]
    end

    M11["M11 StateModulator<br/>hunger/circadian modulation"]

    M8 --> M3 --> M1
    M4 --> M1
    M9 --> M2 --> M1
    M8 --> M7
    M7 --> M5
    M1 --> M6
    M5 --> M6
    M6 --> M10 --> BODY["Embodied body (virtual fly/robot)"]
    BODY -.closed-loop feedback.-> M8
    BODY -.-> M9
    M11 -.modulation.-> CORE
```

---

## Part 3: Detailed Design of Core Modules

### M1. CompassCore - ring attractor

**Nature Align**: the ring-attractor network of E-PG neurons in the EB.

| Item | Design |
|---|---|
| Data structure | A ring array of N units (e.g. N=16, corresponding to EB wedges) |
| State | Activity bump (single-peak Gaussian distribution on the ring) |
| Dynamics | Local excitation + global inhibition (Δ7-aligned) → maintains a single bump |
| Cold start | With no input, spontaneously condenses a bump at an arbitrary phase (aligned to unknown-space cold start) |
| Output | Current heading angle θ_heading = bump peak position |

```python
# Nature Align: E-PG ring attractor
class CompassCore:
    def __init__(self, n=16):
        self.n = n
        self.bump = self._spontaneous_bump() # cold start: arbitrary phase
    def update(self, angular_velocity, visual_correction=None):
        self.bump = self._shift(self.bump, angular_velocity) # P-EN push
        if visual_correction is not None:
            self.bump = self._anchor(self.bump, visual_correction) # ER calibration
        self.bump = self._local_excite_global_inhibit(self.bump) # Δ7
        return self.heading()
```

### M2. PathIntegrator

**Nature Align**: the asymmetric push of P-EN neurons + self-motion integration.

- Input: angular velocity (turning), translational speed
- Output: accumulated heading change (push the bump) + home vector (direction × distance accumulated)
- Alignment: still works in darkness (does not depend on vision)

### M3. LandmarkAnchor

**Nature Align**: Hebbian-plasticity binding of ER → E-PG.

- On the first co-activation, establish a "landmark bearing ↔ bump phase" mapping
- Subsequently use this mapping to calibrate the bump (prevent path-integration drift)
- Aligned to the "first binding in unknown space" mechanism

### M4. SkyCompass

**Nature Align**: the DRA (dorsal rim area) polarized-light pathway.

- Provides a global absolute direction (does not move with local landmarks)
- Serves as a second calibration source besides LandmarkAnchor (stable heading over long distances)

### M5. VectorPlanner

**Nature Align**: the hΔ grid layer of the FB.

- Maintain home vector / goal vector (direction + distance)
- For multiple goals, perform value-weighted vector synthesis (aligned to competition among multiple MBONs)

### M6. SteeringController

**Nature Align**: the sin(Δθ) proportional control of PFL3.

```python
# Nature Align: PFL3 sinusoidal steering
def steer(heading, target_dir):
    delta = wrap_angle(target_dir - heading)
    left = sin(delta + OFFSET)
    right = sin(delta - OFFSET)
    return right - left # steering command, ∝ sin(Δθ), smooth convergence
```

### M7. SpatialMemory

**Nature Align**: MB's KC (sparse coding) + DAN (dopaminergic LTD writing) + MBON (output).

- Write: KC sparse fingerprint + event-driven DAN → weakens KC-MBON weights
- Retrieve: the same KC pattern → MBON output imbalance → approach/avoid vector
- Aligned to the high capacity and robustness of sparse coding

### M8-M11

- **M8 VisualFrontend**: optic-flow estimation, landmark-feature extraction, LC/LPLC2 looming detection (obstacle avoidance)
- **M9 SelfMotionSensor**: read gait/speed/angular velocity from the embodied body (Ascending alignment)
- **M10 MotorOutput**: steering command → asymmetric stride / wing modulation (Descending→Motor alignment)
- **M11 StateModulator**: hunger/circadian broadcast that modulates goal weights (Endocrine alignment)

---

## Part 4: Nature Align Verification Mechanism (how biological alignment is guaranteed)

> Strict biological alignment is not a slogan; it needs **verifiable alignment criteria**.

### 4.1 Three-level alignment criteria

| Level | Criterion | Verification method |
|---|---|---|
| **L1 Structural alignment** | Each module corresponds to a real neuron type in FlyWire v783 | Use fafbseg to look up the corresponding cell type and confirm it exists |
| **L2 Connectivity alignment** | Inter-module connections correspond to real synaptic pathways | Query the v783 connectivity table to confirm pathways such as ER→E-PG, PFL→DN exist |
| **L3 Dynamical alignment** | Module behavior reproduces experimentally observed phenomena | Qualitatively compare bump rotation, sin steering curve, sparse coding against the literature |

### 4.2 Alignment checklist (every module must pass)

```
□ Which FlyWire superclass / cell type does this module correspond to? (structure)
□ Do the input/output connections exist in the v783 connectivity table? (connectivity)
□ Is its computational behavior supported by experimental neuroscience evidence? (dynamics)
□ Does it introduce a non-biological mechanism the fly lacks? (if so → flag and justify or remove)
```

### 4.3 Anti-alignment red lines (forbidden)

- Forbidden to use backpropagation to train "inter-neuron connections" (fly connectivity is evolutionarily fixed; aligned to FlyGM's "W fixed" principle)
- Forbidden to introduce a global map / grid map (the fly uses vectors rather than a human-style cognitive map; see the human-comparison document)
- Forbidden to use an arbitrary fully connected layer masquerading as a "central brain" - must use a sparse structure constrained by the connectome

---

## Part 5: Technical Implementation Stack

| Layer | Technology choice | Notes |
|---|---|---|
| Connectome data | FlyWire v783 (fafbseg) | Provides the real circuit structure |
| Numerical computation | NumPy / PyTorch | Ring attractor, vector operations |
| Embodied simulation | MuJoCo + flybody | Closed-loop validation (shared with FlyGM) |
| Visualization | Matplotlib / custom | Bump dynamics, trajectories, vector fields |
| Hardware | M2 local development + cloud validation | Reuse the hybrid strategy |

> SpaceIntelliSim can serve as a **spatial-cognition plugin for FlyGM**: FlyGM handles whole-body motor control, SpaceIntelliSim handles the "which way to go" spatial decision, and the two connect through the Descending interface.

---

## Part 6: Development Roadmap (Milestones)

| Phase | Content | Deliverable |
|---|---|---|
| **P1 Core compass** | M1 CompassCore + M2 PathIntegrator | Heading-tracking demo in darkness |
| **P2 Visual anchoring** | M3 LandmarkAnchor + M8 VisualFrontend | Visual calibration against drift |
| **P3 Vector navigation** | M5 VectorPlanner + M6 SteeringController | Goal-directed arrival demo |
| **P4 Spatial memory** | M7 SpatialMemory | Landmark-reward learning/revisit demo |
| **P5 Global/modulation** | M4 SkyCompass + M11 StateModulator | Stable heading over long distances |
| **P6 Embodied closed loop** | M10 MotorOutput + flybody integration | Virtual fly with full spatial navigation |
| **P7 Nature Align audit** | L1-L3 three-level alignment verification | Biological-alignment report |

---

## Part 7: Evaluation Metrics

| Dimension | Metric | Biological-alignment reference |
|---|---|---|
| Heading accuracy | Angular error (degrees) | Benchmarked against FlyGM turning task |
| Navigation success rate | Fraction reaching the goal | - |
| Path-integration accuracy | Home-vector error | Benchmarked against bee/ant experiments |
| Drift resistance | Long-term bump stability | EB bump experiments |
| Energy efficiency | Compute vs SLAM | Fly μW-level ideal |
| **Alignment degree** | L1-L3 pass rate | **Core metric** |

---

## Part 8: File Structure Plan

```
SpaceIntelliSim/
├── proposal-space-intelligence-engine.md # this file
├── docs/
│ ├── nature_align_spec.md # detailed biological-alignment spec
│ └── module_specs/ # detailed specs per module
├── spaceintellisim/
│ ├── compass_core.py # M1 ring attractor
│ ├── path_integrator.py # M2 path integration
│ ├── landmark_anchor.py # M3 landmark anchoring
│ ├── sky_compass.py # M4 polarized-light compass
│ ├── vector_planner.py # M5 vector planning
│ ├── steering.py # M6 PFL3 steering
│ ├── spatial_memory.py # M7 MB memory
│ ├── visual_frontend.py # M8 visual frontend
│ ├── self_motion.py # M9 self-motion sensing
│ ├── motor_output.py # M10 motor output
│ ├── state_modulator.py # M11 state modulation
│ └── align/ # Nature Align verification tools
├── connectome/ # FlyWire v783 circuit extraction
├── experiments/ # navigation tasks and evaluation
└── viz/ # visualization
```

---

## Part 9: One-Sentence Summary

SpaceIntelliSim is a **strictly biologically aligned (Nature Align) spatial intelligence simulation engine**: it decomposes the fly brain's spatial cognition into 11 computational modules, each precisely corresponding to a real neural circuit in FlyWire FAFB v783 - **CompassCore↔E-PG ring attractor, PathIntegrator↔P-EN path integration, LandmarkAnchor↔ER visual anchoring, VectorPlanner↔FB-hΔ, SteeringController↔PFL3 sinusoidal steering, SpatialMemory↔MB(KC/DAN/MBON)** - and ensures it does not deviate from biology through the "structure-connectivity-dynamics" three-level alignment criteria. It is organized along the real cross-subsystem pathway "visual/sensory input → Central computation → descending/motor output", runs in the embodied closed loop of MuJoCo+flybody, can serve as a spatial-cognition plugin for FlyGM, and aims to deliver - with the biological wisdom of a few hundred neurons - digital spatial intelligence that far exceeds traditional SLAM in efficiency and is fully interpretable.
