# Hardware Physical Analysis: Fly Brain vs FPGA vs ASIC

> **Note**: This document consolidates four prior analyses into one - the detailed speed/power comparison, the slowdown/power-reduction feasibility study, the bioelectric-spatial-logic FPGA-vs-ASIC area comparison, and the neuron-scale mapping between FPGA and ASIC. Each is preserved below as its own section.
>
> Related: [`evolution-roadmap-software-to-asic.md`](evolution-roadmap-software-to-asic.md), [`FPGA/proposal-fpga-neuromorphic-engine.md`](FPGA/proposal-fpga-neuromorphic-engine.md), [`alternative-hardware-platforms.md`](alternative-hardware-platforms.md)

---

## Speed and Power Comparison

> Core proposition: **silicon is much faster than biology, yet far more power-hungry - this "scissors gap" determines the entire direction of neuromorphic engineering.**

### Why Analyze Speed and Power Separately

| Dimension | Significance for SpaceIntelliSim |
|---|---|
| **Speed** | Determines whether real-time closed loop and real-time aircraft control are possible; also reveals that "silicon's speed is severely in surplus" |
| **Power** | Determines whether it can be embedded in a micro-robot/drone (battery-limited); the biggest gap to biology |

> These two dimensions form a contradiction: **silicon trades "fast" for "power-hungry", biology trades "slow" for "power-saving"**. Understanding this contradiction is the key to understanding why neuromorphics must "trade speed for efficiency".

### Speed Comparison

#### The three levels of "speed"

Speed is not a single concept; it must be layered:

| Speed level | Meaning | Biology | Silicon |
|---|---|---|---|
| **Element switching speed** | Single synapse/transistor response | ms-level (chemical synapse) | ns-level (transistor) |
| **Neuron update rate** | State refresh frequency | ~100-200 Hz | MHz-GHz |
| **Behavioral closed-loop rate** | Sensory → decision → action | ~tens-hundreds Hz | Limited by the above two |

#### Speed quantitative comparison table

| Metric | Fly brain | FPGA | Digital ASIC | Analog ASIC |
|---|---|---|---|---|
| Element response | Chemical synapse ~1-5 ms | ~1-10 ns | ~0.1-1 ns | Continuous (RC) |
| Neuron update | ~100-200 Hz | Up to MHz | Up to MHz-GHz | Continuous |
| Single-step closed-loop latency | ~5-10 ms | **~μs (deterministic)** | ~μs | ~μs (continuous) |
| Closed-loop frequency ceiling | ~tens-hundreds Hz | **>10 kHz** | >10 kHz | Continuous |
| Timing determinism | Biological jitter | **Hardware-deterministic** | Deterministic | Analog noise |

#### Key insight: silicon's speed is severely in surplus

```
Neuron update rate: biology ~100Hz ───────────► silicon MHz
                                                  ~10,000× faster
```

> **Core finding**: fly neuron updates are only ~100-200 Hz (behavioral time scale), while FPGA/ASIC easily reaches MHz - **silicon is about 10⁴× faster**.
>
> **This "surplus" is a tradeable resource**:
> - Can use **time-multiplexing**: one physical PE serves tens of thousands of neurons within one biological "neural clock" (10⁴ speed surplus ÷ demand = multiplexing room)
> - Can use **frequency reduction to save power**: dynamic power ∝ frequency, so actively slowing down directly saves power
> - This is the root of the [`evolution roadmap`](evolution-roadmap-software-to-asic.md)'s "a mature process suffices; biology is slow so no advanced node is needed"

#### Speed-alignment strategies (L4 timing alignment)

| Strategy | Explanation | Benefit |
|---|---|---|
| **Frequency reduction** | Lower the neural clock toward the biological rate | Save dynamic power |
| **Time-multiplexing** | Trade speed surplus for area | Save chip area |
| **Asynchronous/event-driven** | Compute only when state changes (aligned to biological spikes) | Save static power |

> Speed surplus is not waste but **"potential energy" that can be converted into efficiency and area advantages**.

### Power Comparison (the Core Gap)

#### The multiple orders of magnitude of power

| Power metric | Meaning |
|---|---|
| **Whole-brain/whole-chip power** | Total system power |
| **Per-neuron power** | Per compute unit |
| **Per-synaptic-event energy** | Energy per "computation" (the most fundamental) |

#### Power quantitative comparison table

| Metric | Fly brain | FPGA | Digital ASIC | Analog ASIC | (ref) GPU software |
|---|---|---|---|---|---|
| Total system power | **~μW level** (whole brain) | ~0.5-8 W | ~1-100 mW | ~10μW-1mW | ~50-250 W |
| Per-neuron power | **~pW-nW** | ~μW-mW | ~nW-μW | ~pW-nW | - |
| Per-synaptic-event energy | **~fJ-pJ** | ~nJ | ~pJ-nJ | ~fJ-pJ | ~μJ |
| Efficiency (vs biology) | 1× | ~10⁶× | ~10³-10⁴× | ~10-100× | ~10⁹× |

> Unit reminder: W > mW(10⁻³) > μW(10⁻⁶) > nW(10⁻⁹) > pW(10⁻¹²); J > mJ > μJ > nJ > pJ > fJ(10⁻¹⁵)

#### Key insight: power is the biggest gap

```
Per-synaptic-event energy: biology ~fJ-pJ ◄─────────── silicon (digital) ~pJ-nJ
                                                          silicon spends 10³-10⁶× more
```

> **Core finding**: in "energy per computation", **biology is 3-6 orders of magnitude more frugal than digital silicon**. The whole fly brain is only μW-level, while a comparable-scale GPU simulation needs hundreds of W - **an efficiency gap of nearly 10⁹×**.
>
> This is the most lopsided dimension of "silicon vs carbon", and the **main battlefield** of neuromorphic engineering.

#### Root-cause analysis of the power gap

| Root cause | Biology | Digital silicon |
|---|---|---|
| **Compute paradigm** | Analog, continuous, physical dynamics | Digital, discrete, clock-driven |
| **Data movement** | Compute and storage unified (synapse is weight is storage) | von Neumann movement consumes energy (FPGA/GPU especially) |
| **Activation mode** | Event-driven (spikes, sparse) | Clock-driven (whole net toggles every cycle) |
| **Voltage** | Ion gradient (~100mV) | CMOS (~0.5-1V, switching power ∝V²) |
| **Leakage** | Almost no static leakage | Advanced processes have severe static leakage |

> **The four power culprits** (digital silicon relative to biology): ① von Neumann data movement, ② clock-driven whole-net toggling, ③ higher operating voltage, ④ static leakage. The neuromorphic ASIC addresses these four one by one.

#### Technical paths to approach biological efficiency

| Technique | Power culprit addressed | Efficiency benefit |
|---|---|---|
| **Compute-in-memory** (synapse is weight, aligned to connectome) | Data movement | Large |
| **Event-driven/spiking** (SNN, aligned to biological spikes) | Clock-driven whole-net toggling | Large |
| **Subthreshold analog circuit** | Operating voltage (V²) + continuous dynamics | Very large |
| **Near-threshold digital** | Operating voltage | Medium |
| **Frequency reduction** (exploiting the speed surplus) | Dynamic power | Medium |

> These techniques stacked together are why the analog ASIC can approach biological ~10-100× efficiency (rather than digital's 10³-10⁶×).

### Joint Speed × Power Analysis (Efficiency Product)

#### Key metrics: energy-delay product (EDP) and operations per joule

| Platform | Speed | Power | Overall positioning |
|---|---|---|---|
| **Biological brain** | Slow (100Hz) | Extremely frugal (μW) | **Ultimate efficiency, speed sufficient** |
| **GPU software** | Fast but jittery | Extremely costly (100W+) | Flexible but an efficiency disaster |
| **FPGA** | Fast (MHz), deterministic | Moderately costly (W) | Real-time but mediocre efficiency |
| **Digital ASIC** | Fast, deterministic | Fairly frugal (mW) | Balanced |
| **Analog ASIC** | Continuous, sufficient | Extremely frugal (μW-mW) | **Closest to biology** |

#### Core trade-off chart

```mermaid
quadrantChart
    title Speed vs Efficiency (top-right is ideal)
    x-axis "Low efficiency (power-hungry)" --> "High efficiency (power-saving)"
    y-axis "Slow" --> "Fast"
    quadrant-1 "Fast & frugal (ideal)"
    quadrant-2 "Fast but power-hungry"
    quadrant-3 "Slow & power-hungry"
    quadrant-4 "Slow but power-saving"
    "GPU software": [0.1, 0.85]
    "FPGA": [0.4, 0.8]
    "Digital ASIC": [0.7, 0.75]
    "Analog ASIC": [0.88, 0.55]
    "Fly brain": [0.95, 0.25]
```

> **Evolution direction = from top-left (GPU fast but power-hungry) toward bottom-right (biology power-saving and fast enough)**:
> - GPU software → FPGA → digital ASIC → analog ASIC, progressively **moving right (more power-saving) and down (accepting the biological-level "sufficient speed")**
> - The endpoint is not "fastest" but **"fast enough + extremely frugal"** - this is precisely the wisdom of biology

#### Counterintuitive conclusion: giving up the speed advantage is how you win

> The engineering intuition is "faster is better", but the wisdom of neuromorphics is to **actively give up silicon's speed advantage**:
> - Silicon is 10⁴× faster, but biology's 100Hz is **completely sufficient** for fly behavior
> - Convert the surplus speed **into efficiency and area** (frequency reduction, multiplexing, event-driven)
> - Result: with "fast enough" speed + "biology-approaching" efficiency, build a spatial brain that fits in a drone

### Guidance for Each SpaceIntelliSim Stage

| Stage | Speed strategy | Power strategy | Target positioning |
|---|---|---|---|
| Software simulation | No speed limit (fast for validation) | Power not counted | Algorithm correct |
| FPGA prototype | MHz real-time closed loop | W-level acceptable | Structural + real-time validation |
| FPGA production | Reduce frequency | Optimize to mW | Low-power hardened |
| Digital ASIC | Reduce frequency + multiplex | mW→μW | Balanced production |
| **Analog ASIC** | **Continuous, sufficient** | **μW approaching biology** | **Ultimate efficiency** |

#### Real-time-requirement check (is the speed enough)

| Application | Required closed-loop frequency | Can biology/silicon satisfy it |
|---|---|---|
| Fly walking navigation | ~tens of Hz | Biologysilicon(surplus) |
| Drone attitude control | ~100-1000 Hz | Biology marginal, silicon|
| High-speed obstacle avoidance | ~kHz | Needs silicon's speed advantage |

> For most spatial-navigation tasks, **biological-level speed is enough**; only high-speed scenarios need to draw on silicon's speed surplus. This further shows "trading speed for efficiency" is feasible in most scenarios.

### Section Summary

Speed and power form a core contradiction: **on speed, silicon crushes biology - elements switch 10⁶× faster, neuron updates ~10⁴× faster (biology ~100Hz vs silicon MHz), closed-loop latency μs vs ms, silicon's speed is severely in surplus**; **but on power, biology crushes silicon - per-synaptic-event energy of biology ~fJ-pJ is 10³-10⁶× more frugal than digital silicon, and the whole μW-level fly brain is nearly 10⁹× more frugal than a comparable-scale GPU simulation**. The power gap's four culprits are von Neumann data movement, clock-driven whole-net toggling, higher operating voltage (V²), and static leakage, which neuromorphics addresses one by one with **compute-in-memory, event-driven spiking, subthreshold analog, and frequency reduction**. The deepest insight: **the wisdom of neuromorphic engineering is to actively give up silicon's surplus speed advantage and convert it into efficiency and area** - because biology's 100Hz is fully sufficient for behavior, and the goal is not "fastest" but "fast enough + extremely frugal". SpaceIntelliSim's evolution follows exactly the path "from fast-but-power-hungry (GPU/FPGA) toward fast-enough-and-power-saving (analog ASIC)", ultimately using a μW-level, few-mm² chip to build a spatial intelligence system that fits in a drone and whose efficiency approaches the real fly brain.

---

## Slowdown / Power-Reduction Feasibility

> **Core question**: can a silicon chip's operating speed be lowered to near the fly neuron time scale (~100-200 Hz), thereby lowering power toward biology (μW level)?
>
> Deepens the "speed surplus can be traded for efficiency" insight from the *Speed and Power Comparison* section above.

### Conclusion First

**You can lower power, but "merely reducing frequency" is far from enough, and has pitfalls.**

- **Frequency reduction does lower "dynamic power"** (dynamic power ∝ frequency); this is genuinely effective
- **But frequency reduction cannot lower "static power" (leakage), and may even increase total leakage energy because runtime is stretched longer**
- **To truly approach biological μW level, you need a combination punch of "frequency reduction + voltage reduction + event-driven + compute-in-memory", not just slowing down**

> In one sentence: **slowing down is the necessary starting point for saving power, but not a sufficient condition. Biology's frugality is not because it is "slow", but because of the holistic paradigm of "slow + analog + event-driven + compute-in-memory".**

### The Physics of Power - Why Frequency Reduction Saves Power

#### CMOS power formula (the basis for understanding everything)

```
P_total = P_dynamic + P_static
P_dynamic = α · C · V² · f ← dynamic power (switching toggling)
P_static = V · I_leak ← static power (leakage, independent of frequency)
```

| Symbol | Meaning | Can slowing down change it |
|---|---|---|
| α | Toggle activity rate | Event-driven can lower it |
| C | Capacitance (process/area related) | Process/design |
| **V** | Operating voltage | Lower voltage (squared effect) |
| **f** | Clock frequency | Lower frequency |
| I_leak | Leakage current | Process/voltage |

#### The direct effect of frequency reduction

> **Dynamic power ∝ f** - reduce frequency to 1/10000, and dynamic power drops to 1/10000.

```
Fly ~100Hz vs silicon MHz → frequency reduction ~10⁴×
If pure dynamic power dominates: power also drops ~10⁴×
```

> This looks beautiful - but there are two pitfalls.

### The Two Pitfalls of Slowing Down (Why "Only Reducing Frequency" Is Not Enough)

#### Pitfall ① Static leakage does not drop with frequency

| Problem | Analysis |
|---|---|
| P_static = V·I_leak, **independent of f** | Reducing frequency doesn't affect leakage power |
| **Total energy = power × time** | Reducing frequency makes each operation take longer |
| **Leakage energy may actually increase** | 10000× slower → leakage time for the same computation is 10000× longer → leakage "energy" surges |

> **Key pitfall**: in advanced processes (e.g. 7nm) static leakage is a large fraction, so **merely reducing frequency may make total energy (including leakage) rise rather than fall**! This is why the *Neuron-Scale Mapping* section stresses "use a mature process" - mature processes (28-65nm) have low leakage, so frequency reduction is genuinely effective.

#### Pitfall ② Energy/operation vs power

| Metric | Effect of frequency reduction |
|---|---|
| **Power (W)** | ↓ lowered (instantaneous power saving) |
| **Energy per operation (J/op)** | Dynamic part unchanged, static part ↑ |
| **Throughput** | ↓ lowered (it became slower) |

> Looking only at "power" makes frequency reduction seem very frugal, but to see the "total energy to complete the same task" you must count leakage. **For the fly's low-throughput demand, reducing frequency to save power is worthwhile - provided leakage is controllable.**

### The Combination Punch to Truly Approach Biology

Slowing down is only the first move. To approach biological μW, four moves are needed:

#### Move ① Frequency scaling - addresses dynamic power

| Approach | Lower the neural clock toward the biological rate (~100Hz-kHz) |
|---|---|
| Benefit | Dynamic power ∝ f drops linearly |
| Precondition | Use a mature process to control leakage |
| Project basis | Speed surplus 10⁴×, huge room for frequency reduction |

#### Move ② Voltage scaling - the squared-level killer move

```
P_dynamic ∝ V² → halve the voltage, dynamic power drops to 1/4
```

| Technique | Explanation | Efficiency |
|---|---|---|
| **Near-threshold computing (NTV)** | Lower voltage to near the transistor threshold | ~10× saving |
| **Subthreshold computing (Sub-Vt)** | Lower voltage below the threshold | ~100-1000× saving |
| Cost | Speed drops a lot (but we want slow anyway!), sensitive to mismatch | Needs calibration |

> **Voltage reduction is a perfect match with slowing down**: slowing down itself permits lowering voltage (slow circuits can work at low voltage), and lowering voltage brings the V² squared-level energy saving. **"Slow" is exactly what unlocks "low voltage" - this is one of the core secrets of biology's μW** (biology uses a ~100mV ion gradient, far below CMOS's 0.5-1V).

#### Move ③ Event-driven (event-driven / spiking) - addresses activity rate α

| Clock-driven (traditional) | Event-driven (neuromorphic) |
|---|---|
| Whole net toggles every cycle, high α | Compute only when a spike occurs, extremely low α |
| Alignment: continuous refresh | Alignment: biological sparse spiking |

> The fly neuron is "silent" most of the time, firing spikes only when needed. Event-driven makes α (toggle rate) drop sharply - **no activity, no dynamic power**. Aligned to biological spike sparsity.

#### Move ④ Compute-in-memory (in-memory computing) - addresses data movement

| von Neumann (GPU/FPGA) | Compute-in-memory (neuromorphic) |
|---|---|
| Weights in memory, repeatedly moved, consuming energy | Synaptic weights compute in place (aligned to the connectome) |
| Data movement is most of the energy | Movement eliminated |

> The connectome's "synapse is weight is storage" is inherently compute-in-memory - this is the extra efficiency dividend of SpaceIntelliSim hard-wiring the connectome.

### Stacked Efficiency Estimate of the Four Moves

| Stage | Moves applied | Est. efficiency gain vs GPU |
|---|---|---|
| GPU software | None | 1× (baseline, ~100W) |
| FPGA frequency reduction | ① frequency reduction | ~10-50× |
| Digital ASIC | ① frequency reduction + ③ event-driven + ④ compute-in-memory | ~10³-10⁴× |
| **Analog ASIC** | ① + ② voltage reduction (subthreshold) + ③ + ④ | **~10⁵-10⁶× (approaching biology)** |

> **Frequency reduction alone (move ①) only reaches ~10-50×; to approach biology's ~10⁶× you must stack voltage reduction (subthreshold) + event-driven + compute-in-memory.** Slowing down is the entry ticket; the combination punch is the decisive key.

### Slowing Down to Fly Scale - Concrete Feasibility

#### Time-scale-alignment targets

| Parameter | Fly | Slowed-down silicon target |
|---|---|---|
| Neuron update rate | ~100-200 Hz | Set neural clock ~200Hz-1kHz |
| Behavioral closed loop | ~tens of Hz | ~tens-hundreds of Hz |
| Single-step latency | ~5-10 ms | ~ms level is enough |

> For fly spatial navigation, **ms-level closed loop is fully sufficient** - no μs needed. Slowing down to the biological scale is **functionally lossless**.

#### The "double dividend" of slowing down

```mermaid
flowchart TB
    SLOW["Slow down to fly scale<br/>(~100Hz-1kHz)"]
    SLOW --> R1["Dividend 1: dynamic power ↓<br/>(P∝f, direct drop)"]
    SLOW --> R2["Dividend 2: unlock voltage reduction<br/>(slow circuits can go low-voltage/subthreshold)"]
    R2 --> R3["Voltage reduction V² squared power drop"]
    R1 --> GOAL["Approach biology μW"]
    R3 --> GOAL
```

> The greatest value of slowing down is not just "frequency reduction saves power", but **"unlocking voltage reduction (subthreshold)" - the squared-level killer move** - this is the core causal chain from slowing down to low power.

#### Pragmatic power targets

| Platform | Power target after slowdown + optimization | vs biology (μW) |
|---|---|---|
| FPGA (frequency reduction) | ~10-100 mW | ~10³-10⁴× |
| Digital ASIC (mature process + frequency reduction + event-driven) | ~10μW-1mW | ~10-10³× |
| Analog ASIC (subthreshold) | **~μW-tens of μW** | **~1-tens× (essentially aligned)** |

> Conclusion: **with slowing down + combined optimization, the analog ASIC can reach μW level, truly approaching the fly.** A pure FPGA with frequency reduction can only reach the mW level.

### Risks and Countermeasures

| Risk | Explanation | Countermeasure |
|---|---|---|
| **Advanced-process leakage eats the frequency-reduction gain** | 7nm has large static leakage | Use a mature process (28-65nm) |
| **Subthreshold is sensitive to mismatch/temperature** | Analog-circuit variability | Calibration circuits + redundancy |
| **Slowing down hurts high-speed applications** | High-speed obstacle avoidance needs kHz | Per-scenario: slow down navigation, keep a speed channel for avoidance |
| **Event-driven design is complex** | Asynchronous circuits are hard to verify | Mature SNN/neuromorphic IP |
| **Voltage reduction lowers reliability** | Low-voltage noise margin is small | Keep voltage on critical paths, lower it on non-critical ones |

### Section Summary

**You can lower power by slowing down toward the fly, but "merely reducing frequency" is far from enough and has a "leakage backlash" pitfall on advanced processes.** Physically, dynamic power ∝ V²·f; reducing frequency lowers dynamic power linearly, but static leakage does not drop with frequency and may surge in energy because runtime is stretched - therefore you must **use a mature process (28-65nm) to control leakage** for frequency reduction to be genuinely effective. To truly approach biological μW level you need a **four-move combination punch**: ① frequency reduction (addresses dynamic power), ② **voltage reduction/subthreshold (the V² squared-level killer move, and "slow" is exactly what unlocks "low voltage" - slowing down's biggest hidden dividend)**, ③ event-driven spiking (addresses toggle activity rate, aligned to biological sparse firing), ④ compute-in-memory (eliminates von Neumann movement, natively present in the connectome). Frequency reduction alone reaches only ~10-50× efficiency gain; the four moves stacked reach ~10⁶× approaching biology. For fly spatial navigation, ms-level closed loop is fully sufficient, so **slowing down to the biological scale is functionally lossless**, and ultimately a subthreshold analog ASIC can reach μW-tens of μW, essentially aligned to the real fly brain - precisely the efficiency target of SpaceIntelliSim's evolution endpoint.

---

## Bioelectric Logic: FPGA vs ASIC Area

> Building on the prior speed and power comparisons, this section **adds the "area" dimension** and focuses on how the fly's **bioelectric-driven spatial logic** is implemented on FPGA and ASIC, forming a complete **speed × power × area** comparison.

### What the Fly's "Bioelectric-Driven Spatial Logic" Is

#### The essence of bioelectricity

Fly spatial computation is not "digital 0/1" but **analog computation driven by bioelectricity (ion flow/membrane potential)**:

| Bioelectric element | Physical essence | Role in spatial logic |
|---|---|---|
| **Membrane potential** | Voltage from an ion gradient (~-70mV at rest) | Encodes neuron activity strength |
| **Action/graded potential** | Ion-channel opening/closing | Information transfer (the fly mostly uses graded potentials, not all-or-none spikes) |
| **Synaptic current** | Neurotransmitter-gated ion flow | Realizes the "weighted sum" (= W·H) |
| **Ion gradient** | Maintained by Na⁺/K⁺ pumps | Energy source (~100mV operating voltage) |

> **Key**: the fly's spatial logic (bump, path integration, steering) is essentially **continuous analog computation of bioelectricity** - fluctuations of the membrane potential directly "are" the computation, not the discrete logic-gate operations of a digital chip.

#### The bioelectric implementation of spatial logic

| Spatial logic | Bioelectric mechanism |
|---|---|
| **Heading bump (E-PG ring)** | Continuous distribution of membrane potential on the ring; local depolarization forms an electrical-activity peak |
| **Path integration (P-EN)** | Asymmetric synaptic-current injection continuously shifts the membrane-potential peak |
| **Vector steering (PFL3)** | Membrane-potential differences turn into a continuous left-right current difference ∝ sin(Δθ) via synaptic weights |
| **Memory (MB)** | Plastic changes in synaptic conductance (ion-channel density) |

> Biology uses **continuous physical quantities of voltage/current** to do these computations directly - the pinnacle of analog computation, and why FPGA/digital ASIC (discrete) have an essential gap from biology.

### How the Three Platforms Implement "Bioelectric Spatial Logic"

| | Fly (bioelectric) | FPGA | Digital ASIC | Analog ASIC |
|---|---|---|---|---|
| **Compute paradigm** | Analog continuous (membrane potential) | Digital discrete | Digital discrete | **Analog continuous** |
| **Bump implementation** | Membrane-potential distribution | Array + fixed-point MAC | Fixed-point logic | **Voltage distribution (most alike)** |
| **W·H weighting** | Synaptic-current sum | DSP multiply-add | Multiply-add unit | **Kirchhoff current sum** |
| **Operating voltage** | ~100mV (ion) | 0.9-1.2V | 0.5-1V | Subthreshold ~0.2-0.4V |
| **Plasticity** | Synaptic-conductance change | BRAM value change | RAM value change | Floating gate/memristor |
| **Alignment** | - | Behavioral alignment | Behavioral alignment | **Physical-dynamics alignment** |

> **The analog ASIC does W·H directly via Kirchhoff's law**: multiple synaptic currents merge at one node (Kirchhoff's current law) = a natural weighted sum, **one physical node completes one complete neuron-input aggregation**, with no multiply-accumulator - this is the root reason analog crushes digital on area/efficiency.

### Area Comparison (the Focus of This Section)

#### The three levels of area

| Level | Meaning |
|---|---|
| **Single-neuron area** | Silicon area to implement one neuron |
| **Spatial-core area** | The entire CX+MB spatial system |
| **Chip area including I/O** | Plus sensor interfaces/power |

#### Single-neuron area comparison

| Platform | One neuron occupies | Area estimate | × vs biology |
|---|---|---|---|
| **Fly biology** | Soma + synapses (3D-stacked) | ~10-100 μm² (projected) | 1× |
| **FPGA** | ~150-300 LUT + 1-4 DSP | **~10⁴-10⁵ μm²** | **~1000-10000×** |
| **Digital ASIC (28nm)** | Thousands of gates + MAC | ~hundreds-thousands μm² | ~10-100× |
| **Analog ASIC (subthreshold)** | Tens of transistors | **~tens-hundreds μm²** | **~1-10×** |

> **Root causes of area inflation**:
> - **FPGA is the most bloated (~1000-10000×)**: the price of reconfigurability - each LUT is surrounded by large amounts of configuration storage and routing switches, with the area actually doing logic being a small fraction
> - **Digital ASIC is medium (~10-100×)**: removes the reconfigurability overhead, but still needs multiply-accumulators, registers, clock trees
> - **Analog ASIC is the most compact (~1-10×)**: uses Kirchhoff's law + single transistors to compute, approaching biology's 3D integration density

#### Why the FPGA's area is so large

```
Area allocation of a single FPGA CLB (configurable logic block) (approx):
  ├─ logic (LUT/FF) ~10-20% ← what actually computes
  ├─ configuration store (SRAM) ~30-40% ← stores "how to connect"
  └─ routing/switch matrix ~40-60% ← the reconfigurable wiring
```

> The FPGA pays a huge area cost for "reconfigurability" - **60-80% of the area goes to "flexibility"**, and only 10-20% actually computes. This is the root reason the FPGA is for prototyping and the ASIC is for production.

#### Spatial-core system area comparison

| Scale | Neurons | FPGA | Digital ASIC (28nm) | Analog ASIC |
|---|---|---|---|---|
| Minimal CX | ~300 | Whole dev board (~cm² level, chip core ~few mm²) | ~0.1-1 mm² | ~0.01-0.1 mm² |
| Spatial core CX+MB | ~2000 | Medium-large FPGA chip | ~1-5 mm² | ~0.1-0.5 mm² |
| Full CX+MB | ~8000 | High-end FPGA (large chip) | ~5-20 mm² | ~0.5-2 mm² |
| **Whole fly brain (ref)** | ~140k | - | - | (biology <1mm³) |

> **Key**: on an analog ASIC the entire spatial core can be **sub-mm²**, approaching the physical compactness of the fly brain; an FPGA needs a fairly large chip even for the spatial core alone.

#### Area → cost/integration knock-on effects

| Area | Effect |
|---|---|
| Large (FPGA) | Expensive chip, high power, hard to embed in a micro-robot |
| Medium (digital ASIC) | Single-chip integration possible |
| Small (analog ASIC) | **Can be embedded in an insect-scale micro-robot/drone** |

> Area is not just area - it directly determines **whether you can build a truly "insect-sized" robot brain**.

### Speed × Power × Area Three-Dimensional Comparison

#### Three-dimensional summary table

| Dimension | Fly brain | FPGA | Digital ASIC | Analog ASIC |
|---|---|---|---|---|
| **Speed (neuron update)** | ~100-200Hz | MHz (surplus ~10⁴×) | MHz | Continuous (sufficient) |
| **Power (total system)** | ~μW | ~0.5-8W | ~mW | ~μW-mW |
| **Area (single neuron)** | ~10-100μm² | ~10⁴-10⁵μm² | ~10²-10³μm² | ~10-10²μm² |
| **Efficiency (vs biology)** | 1× | ~10⁶× | ~10³-10⁴× | ~10-100× |
| **Area (vs biology)** | 1× | ~1000-10000× | ~10-100× | ~1-10× |
| **Reconfigurable** | Evolution (slow) | instant | fixed at tape-out | fixed |
| **Alignment** | - | L1-L3+ | L1-L5 | Physical 1:1 |

#### Three-dimensional radar positioning

```mermaid
flowchart TB
    subgraph compare["Three-dimensional trade-off (closer to biology is better)"]
        BIO["Fly brain<br/>slow · extremely frugal · extremely small"]
        FPGA["FPGA<br/>fast · power-hungry · huge<br/>but reconfigurable (prototype king)"]
        DASIC["Digital ASIC<br/>fast · frugal · medium"]
        AASIC["Analog ASIC<br/>fast enough · extremely frugal · extremely small<br/>(closest to biology)"]
    end
    FPGA -->|remove reconfigurability overhead| DASIC
    DASIC -->|analog + subthreshold| AASIC
    AASIC -.approaches.-> BIO
```

#### The unified pattern of the three dimensions

> **Three-dimensional co-convergence**: from FPGA → digital ASIC → analog ASIC, **speed tends toward "sufficient", power tends toward "extremely frugal", area tends toward "extremely small" - all three approach biology simultaneously**.
>
> The root cause is the same: **remove reconfigurability overhead + use analog continuous computation + Kirchhoff's law for weighted sum + subthreshold low voltage**, letting silicon converge toward biology on all three dimensions at once.

### Guidance for SpaceIntelliSim (Including Area Trade-offs)

| Stage | Speed | Power | Area | Suitability |
|---|---|---|---|---|
| FPGA prototype | Surplus | W-level | Huge | fast validation (area-insensitive) |
| Digital ASIC | Sufficient | mW | Medium (mm²) | Production, single-chip integration |
| **Analog ASIC** | Sufficient | μW | **Extremely small (sub-mm²)** | **Insect-scale micro-robot** |

#### Area-driven platform decision

```
Need is "prototype validation" → FPGA (area unimportant, flexibility matters)
Need is "production, single-board integration" → digital ASIC (moderate area)
Need is "insect-scale micro-robot" → analog ASIC (area is a hard constraint)
```

> If SpaceIntelliSim's ultimate goal is a **truly fly-sized robot spatial brain**, the **area constraint will force the route toward an analog ASIC** - only it can fit the spatial core within sub-mm².

### Section Summary

The fly's spatial logic is essentially **analog continuous computation driven by bioelectricity (membrane potential/synaptic current)** - the bump is a membrane-potential distribution, W·H weighting is a synaptic-current sum, and steering is a continuous current difference ∝ sin(Δθ), operating under a ~100mV ion gradient. When the three silicon platforms reproduce it, they **co-converge toward biology along three dimensions - speed, power, and area**: **on speed**, silicon is generally in surplus (FPGA/ASIC reach MHz, biology only ~100Hz), so slowing down is enough; **on power**, from the FPGA's W level, to the digital ASIC's mW level, to the analog ASIC's μW level approaching biology; **on area** (this section's focus), the single-neuron FPGA inflates to ~1000-10000× biology due to reconfigurability overhead (60-80% of area on flexibility), the digital ASIC ~10-100×, and only the analog ASIC reaches ~1-10× via Kirchhoff current sum + single transistors + subthreshold, letting the entire spatial core fit into sub-mm². The root cause of the three-dimensional co-convergence is the same: **remove reconfigurability overhead + analog continuous computation + Kirchhoff's law for natural weighting + subthreshold low voltage**. Therefore, if SpaceIntelliSim is to be built as a truly insect-sized robot spatial brain, the **area constraint forces the endpoint toward an analog ASIC** - it is the only platform that simultaneously approaches the fly's bioelectric spatial logic on speed, power, and area.

---

## Neuron-Scale Mapping: FPGA vs ASIC

> From an **anatomical** angle, quantify the physical sizes (nm scale) of fly neurons and their structures, and map them against **FPGA / ASIC semiconductor processes**, to answer a fundamental question: **what does reproducing the fly brain in silicon mean at the physical scale?**
>
> Related: [`FPGA/proposal-fpga-neuromorphic-engine.md`](FPGA/proposal-fpga-neuromorphic-engine.md), [`evolution-roadmap-software-to-asic.md`](evolution-roadmap-software-to-asic.md)

### Key Conceptual Clarification: the Two "nm" Are Not the Same Thing

The "how many nm is a neuron" question must first be clarified - **the biological nm and the semiconductor nm are concepts in two different dimensions**:

| | Biological neuron | Semiconductor process |
|---|---|---|
| What "size" means | **Physical size of a real structure** (soma diameter, synaptic-cleft width, etc.) | **Transistor feature size** (gate length/metal pitch, an abstract process node) |
| Magnitude | Synaptic cleft ~20nm, soma ~few μm | 7nm/14nm/28nm... |
| Essence | A real three-dimensional biological structure | A proxy for manufacturing precision (modern "7nm" ≠ real 7nm) |

> So "how many nm is a fly neuron" must be answered in layers: **sub-cellular structures (synapses) are indeed at the nm scale, but the whole neuron is at the μm scale**. Below, layer by layer.

### The Anatomical Scale of Fly Neurons (Layered)

#### The scale ladder from nanometers to micrometers

| Structure | Typical size | Magnitude | Notes |
|---|---|---|---|
| **Synaptic cleft** | **~20 nm** | **nm** | Gap between pre- and post-synaptic membranes, the key for EM imaging |
| **Synaptic vesicle** | ~30-40 nm | nm | Vesicle holding neurotransmitter |
| **Cell-membrane thickness** | ~5-10 nm | nm | Lipid bilayer |
| **T-bar (presynaptic structure)** | ~100-300 nm | sub-μm | The fly's characteristic presynaptic dense body |
| **Thinnest neurite** | ~50-200 nm | sub-μm | Slender axon/dendrite branches |
| **Axon diameter (typical)** | ~0.1-1 μm | sub-μm-μm | |
| **Neuron soma** | **~2-8 μm** | **μm** | Fly neuron somata are very small |
| **Kenyon Cell soma** | ~2-3 μm | μm | Mushroom-body KC, among the smallest and densest in the whole brain |
| **Large-neuron soma** | ~10-20 μm | μm | E.g. some DN |

> **Core data**:
> - **Synapse scale ≈ 20 nm** (this is the resolution requirement for FlyWire EM imaging)
> - **Neuron soma ≈ 2-8 μm** (= 2000-8000 nm)
> - **Neurites can be as thin as ~50-100 nm**

#### The overall scale of the whole fly brain

| Item | Size |
|---|---|
| Whole-brain volume | ~8 × 10⁶ μm³ (about a few hundred μm on a side) |
| Whole-brain diameter | ~hundreds of μm (< 1 mm) |
| Neuron count | ~139,000 |
| Total synapse count | ~50 million-130 million |
| Neuron density | Extremely high (small somata, dense synapses) |

> The whole fly brain is **smaller than a grain of salt** (< 1mm³), yet holds nearly 140,000 neurons - the pinnacle of biological 3D stacking.

#### EM imaging resolution (why the connectome can be measured)

FlyWire FAFB uses electron-microscope imaging; the resolution must be **finer than the synapse scale**:

| Dimension | Resolution |
|---|---|
| In-plane (x-y) | ~4 nm/pixel |
| Slice thickness (z) | ~40 nm |

> Precisely because EM reaches **~4nm** resolution can it see the ~20nm synaptic cleft clearly and thus reconstruct the connectome - **nanometer-scale imaging is the physical prerequisite of connectomics**.

### The Process Scale of FPGA / ASIC

#### The truth about the semiconductor "nm node"

> The modern process "nm" is a **marketing label**, not equal to any real physical size.

| Node | Real gate length (approx) | Metal pitch (approx) | Remarks |
|---|---|---|---|
| "28nm" | ~30nm | ~90nm | Mature process |
| "14nm" | ~20nm | ~50nm | FinFET |
| "7nm" | ~16-20nm | ~40nm | "7" is a label |
| "3nm" | ~16nm | ~24nm | Approaching the physical limit |

#### Common FPGA and ASIC processes

| Device | Typical process | Unit scale |
|---|---|---|
| **Low-end FPGA** (iCE40/Artix-7) | 28-40 nm | Logic unit ~μm² level |
| **High-end FPGA** (UltraScale+/Versal) | 16-7 nm | Denser |
| **Mature ASIC** (recommended for neuromorphic) | 28-65 nm | Standard cell ~μm² |
| **Advanced ASIC** | ≤7 nm | Densest |

#### How much physical area one "neuron circuit" occupies

The key comparison - **not a single transistor, but the circuit area to implement one neuron PE**:

| Platform | One neuron PE | Physical area (est) |
|---|---|---|
| **FPGA** | ~150-300 LUT + 1-4 DSP | ~10⁴-10⁵ μm² (FPGA units are sparse) |
| **Digital ASIC (28nm)** | Thousands of gates | ~hundreds-thousands μm² |
| **Analog ASIC (subthreshold)** | Tens of transistors | ~tens-hundreds μm² |
| **Biological neuron** | - | **~10-100 μm² (projected area)** |

### Biology vs Silicon Scale Mapping (Core)

#### Key scale-alignment table

| Dimension | Fly biology | FPGA | ASIC (digital 28nm) | ASIC (analog) |
|---|---|---|---|---|
| **Smallest functional structure** | Synapse ~20nm | Transistor ~30nm | Transistor ~30nm | Transistor ~30nm |
| **"Neuron" entity** | Soma ~2-8μm | PE ~10⁴-10⁵μm² | PE ~hundreds-thousands μm² | ~tens-hundreds μm² |
| **Single-neuron area ratio (vs biology)** | 1× | ~1000-10000× | ~10-100× | ~1-10× |
| **Update rate** | ~100-200 Hz | MHz (far beyond) | MHz | Continuous |
| **Power/neuron** | ~pW-nW | ~μW-mW | ~nW-μW | ~pW-nW |

#### Three contrast insights

##### Insight ① The smallest-structure scales are astonishingly close

> **Synaptic cleft ~20nm ≈ modern transistor gate ~20-30nm!**
>
> At the scale of the smallest functional unit, the biological synapse and the semiconductor transistor are **in the same order of magnitude** - a profound coincidence, meaning silicon has the physical potential to reach biology's integration density.

##### Insight ② The "neuron" entity in silicon is much larger than in biology (FPGA especially)

> But to implement one complete neuron, the FPGA needs ~1000-10000× biology's area (the FPGA sacrifices density for reconfigurability), the digital ASIC ~10-100×, and **only the analog ASIC approaches 1-10×**.
>
> **This is exactly why the evolution must move toward the ASIC (especially analog)** - only a custom chip can approach biology in area; the FPGA is forever "bloated" due to the cost of reconfigurability.

##### Insight ③ Speed severely in surplus, power severely behind

> Silicon's **speed far exceeds biology** (MHz vs hundreds of Hz, 10⁴× faster), but **per-neuron power is far higher than biology** (μW vs pW, a 10³-10⁶× difference).
>
> This is the fundamental trade-off of "silicon vs carbon": silicon is fast but power-hungry, biology is slow but extremely frugal. Neuromorphic engineering (especially analog subthreshold) is precisely about **sacrificing the surplus speed to gain biology-approaching efficiency**.

### Implications for SpaceIntelliSim's Evolution

#### How scale data guides platform selection

| Evolution stage | Scale strategy | Basis |
|---|---|---|
| FPGA prototype | Don't pursue area/power alignment; focus on structural validation | FPGA area is large ~1000×, but iterates fast |
| Digital ASIC | Use a **mature process (28-65nm)** | Synapse 20nm, no advanced node needed; biology slow, speed in surplus |
| Analog ASIC | Subthreshold MOS, area approaching biology | The only route that approaches biology in area/power |

#### Why advanced processes are not needed (re-confirmed)

> The [`evolution roadmap`](evolution-roadmap-software-to-asic.md)'s conclusion "biology is slow, no advanced process needed" is doubly confirmed by scale:
> - **Speed**: biology ~100Hz, a mature process's MHz already far exceeds it → no 7nm high speed needed
> - **Scale**: synapse ~20nm ≈ the transistor of a 28nm process → a mature process's density is already enough to hold the spatial core

#### Area estimate: how small the spatial core can be

| Scale | Neurons | Digital ASIC (28nm) area est | Analog ASIC area est |
|---|---|---|---|
| Minimal CX | ~300 | ~0.1-1 mm² | ~0.01-0.1 mm² |
| Spatial core CX+MB | ~2000 | ~1-5 mm² | ~0.1-0.5 mm² |
| Full CX+MB | ~8000 | ~5-20 mm² | ~0.5-2 mm² |

> A **few-mm² chip** can hold the fly's spatial core - tens of times larger than biology, but already at a scale that can be single-chip integrated and embedded in a micro-robot/drone.

### Scale-Ladder Overview Diagram

```mermaid
flowchart TB
    subgraph NM["Nanometer scale (nm)"]
        A1["Synaptic cleft ~20nm"]
        A2["Transistor gate ~20-30nm"]
        A3["Synaptic vesicle ~30-40nm"]
    end
    subgraph SUBUM["Sub-micron (100s nm)"]
        B1["T-bar ~100-300nm"]
        B2["Thinnest neurite ~50-200nm"]
        B3["ASIC metal pitch ~50-90nm"]
    end
    subgraph UM["Micrometer scale (μm)"]
        C1["Neuron soma ~2-8μm"]
        C2["KC soma ~2-3μm"]
        C3["ASIC standard cell ~μm²"]
    end
    subgraph MM["Millimeter scale (mm)"]
        D1["Whole fly brain <1mm³"]
        D2["Spatial-core ASIC ~few mm²"]
    end
    NM --> SUBUM --> UM --> MM
```

> **Key alignment point**: `synapse ~20nm ≈ transistor ~20-30nm` (smallest structures same order), but `biological neuron μm-scale` must be scaled up to implement in silicon.

### Section Summary

Anatomically, the fly neuron is a **multi-scale structure spanning nm to μm**: **synaptic cleft ~20nm, synaptic vesicle ~30-40nm, thinnest neurite ~50-200nm** (these at the **nm scale**), while the **neuron soma is about 2-8μm** (i.e. 2000-8000nm, at the **μm scale**), and the whole brain <1mm³ yet holds nearly 140,000 neurons. Compared with semiconductors: **the smallest functional units are astonishingly close - synapse ~20nm ≈ modern transistor gate ~20-30nm, the same order of magnitude**; but to implement one complete "neuron circuit", the FPGA needs ~1000-10000× biology's area due to reconfigurability overhead, the digital ASIC ~10-100×, and **only a subthreshold analog ASIC approaches 1-10×**. On speed, silicon far exceeds biology (MHz vs hundreds of Hz), but per-neuron power is far higher than biology (μW vs pW) - precisely the reason neuromorphic engineering must "sacrifice surplus speed for efficiency", and it confirms SpaceIntelliSim's evolution-roadmap conclusion that "a mature process suffices (synapse 20nm ≈ 28nm node, biology slow so no advanced node needed), and the endpoint moves toward an analog ASIC to truly approach biology in area/power". A few-mm² mature-process chip can hold the fly's spatial core, enough to embed in a micro-robot.
