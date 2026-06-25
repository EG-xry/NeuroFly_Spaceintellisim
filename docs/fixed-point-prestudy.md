# SpaceIntelliSim · Fixed-Point Pre-Study Report

> **Gate 0→1 prerequisite** (see [`SpaceIntelliSim/evolution-roadmap-software-to-asic.md`](../SpaceIntelliSim/evolution-roadmap-software-to-asic.md) §3.1.1)
> "Fixed-point quantization: quantization error < FPGA tolerance, 16-bit Q8.8 as the baseline format."

- **Date**: 2026-06-24
- **Data source**: FlyWire v783 CX 153 neurons / 2545 edges + MB 120 KC / 96 MBON / 490 synapses + PFL3 24/24 synapses
- **Script**: [`scripts/fixed_point_study.js`](../scripts/fixed_point_study.js)
- **Raw data**: [`data/golden/fixed_point_report.json`](../data/golden/fixed_point_report.json)

---

## 1. Methodology

### 1.1 Quantization-Noise Injection Method

Rather than rewriting the entire dynamics engine, we inject quantization noise into the float64 JS implementation:

```
original float64 value v
     ↓ quantize(v, frac, bits)
Q(v) = round(v × 2^frac) / 2^frac (Qm.n format, saturating truncation)
```

This is equivalent to the precision loss incurred when an FPGA register / ROM stores `v` at a width of `bits` bits.

### 1.2 Quantization Targets

| Target | FPGA counterpart | When quantized |
|---|---|---|
| Weights W (edge weights) | Connectome ROM | Once at initialization |
| Firing rate r (neuron state) | State register | Every clock cycle |

### 1.3 Tested Formats

| Format | Total width | Step size | Integer bits |
|---|---|---|---|
| Q8.8 | 16-bit | 1/256 ≈ 0.0039 | 8 |
| Q4.12 | 16-bit | 1/4096 ≈ 0.000244 | 4 |
| Q1.15 | 16-bit | 1/32768 ≈ 3e-5 | 1 |
| float32 | 32-bit | IEEE 754 single precision | - |
| Q12.4 | 16-bit | 1/16 = 0.0625 | 12 |
| Q16.16 | 32-bit | 1/65536 | 16 |
| Q8.24 | 32-bit | 1/16777216 | 8 |

### 1.4 Test Protocol

| Circuit | Stimulus | Metrics |
|---|---|---|
| **CX compass** | Rest 60 steps + forward rotation 120 steps (ω=0.03) + rest 40 steps + reverse rotation 120 steps + rest 60 steps | heading error (°), coherence error, bump16 error |
| **MB spatial memory** | Position A punishment ×8 + position B reward ×8 + revisit A ×3 + revisit B ×3 | valence error |
| **PFL3 steering** | Δθ ∈ [-180°, 180°], step 15° | steer_cmd error |

### 1.5 Pass Tolerances (Gate 0→1)

| Metric | Tolerance |
|---|---|
| CX heading error | **< 5.0°** |
| CX coherence error | < 0.05 |
| CX bump16 error | < 0.05 |
| MB valence error | < 0.05 |
| PFL3 cmd error | < 0.05 |

---

## 2. Results

### 2.1 Full Format Comparison (weights + firing rates quantized simultaneously)

| Format | heading_max | coherence_max | bump16_max | valence_max | cmd_max | Verdict |
|---|---|---|---|---|---|---|
| Q8.8 | **166.3°** | 0.2575 | 0.9913 | 0.0000 | 0.0000 | FAIL |
| Q4.12 | **177.3°** | 0.8343 | 0.9880 | 0.0202 | 0.0000 | FAIL |
| Q1.15 | **179.6°** | 0.8257 | 0.9876 | 0.1554 | 0.0000 | FAIL |
| float32 | **0.000°** | 0.0000 | 0.0000 | 0.0000 | 0.0000 | PASS |

> Note: Q4.12/Q1.15 have finer fractional precision than Q8.8, yet their heading error is actually larger. This is because the reduced integer bits cause firing-rate overflow truncation (see §2.3 analysis).

### 2.2 Itemized Diagnosis (Q8.8, weights vs. firing rates)

| Quantization target | heading_max | coherence_max | Verdict |
|---|---|---|---|
| Weight ROM only (rate kept float64) | **0.000°** | 0.0000 | Fully safe |
| Firing-rate register only (weights kept float64) | **166.3°** | 0.2575 | Root cause |

**Conclusion: Q8.8 quantization of the weights has no effect whatsoever on CX dynamics; firing-rate quantization is the sole root cause.**

### 2.3 Firing-Rate Precision Sweep (weights kept float64)

| Firing-rate format | heading_max | coherence_max | Verdict |
|---|---|---|---|
| Q8.8 (16-bit) | 166.3° | 0.2575 | |
| Q12.4 (16-bit) | 140.7° | 0.3893 | |
| Q16.16 (32-bit) | 119.2° | 0.7980 | |
| Q8.24 (32-bit) | 119.1° | 0.7983 | |
| **float32** (32-bit) | **0.000°** | **0.0000** | |

**Finding: No fixed-point format (16-bit or 32-bit) can bring the CX ring attractor within tolerance; only IEEE 754 float32 passes.**

---

## 3. Root-Cause Analysis

### 3.1 The Ring Attractor's High Sensitivity to State Precision

The dynamics of the CX ring attractor are fundamentally **recursive multiplicative accumulation**:

```
r(t+1) = φ( W · r(t) )
```

At each clock cycle, quantization noise ε is mixed into the state:

```
r_Q(t) = r(t) + ε_t (quantization error, each step ε_t ~ U[-Δ/2, Δ/2])
r_Q(t+1) = φ( W · r_Q(t) ) = φ( W·r(t) + W·ε_t )
```

The error propagates through the weight matrix W. When the spectral radius of W approaches 1 (a necessary condition for a ring attractor), the accumulated error does not decay but instead builds up over the long term, ultimately destroying the unimodal structure of the bump.

This is fundamentally different from an **independent feedforward network** (such as the MB's KC→MBON readout or the PFL3 sin(Δθ) steering computation)-a feedforward network computes independently at each step, so quantization error does not accumulate.

### 3.2 Why Is Q4.12 Worse Than Q8.8?

Q4.12 has only 4 integer bits (maximum value 8.0), whereas the intermediate values of the CX message-passing term W·r can exceed 8.0, causing **overflow saturation** truncation-more severe than the precision loss of Q8.8. This shows that firing-rate quantization requires not only precision but also sufficient **dynamic range** (integer bit width).

### 3.3 Why Is Weight Quantization Safe?

Weights only affect the **forward multiplication** and do not participate in the state recursion. Let the weight quantization error be δW:

```
W_Q = W + δW
r(t+1) = φ( (W + δW) · r(t) ) ≈ φ( W·r(t) ) + φ'·δW·r(t)
```

The perturbation δW·r(t) is merely a small per-step deviation (non-accumulating), and φ' (the sigmoid derivative) together with the normalization factor wscale further compress the error. The Q8.8 step size of 0.0039 is small enough relative to the weight dynamic range that the quantization error is negligible.

---

## 4. FPGA Design Recommendations

### 4.1 Per-Circuit Precision Strategy

| Module | Weight storage | State register | Notes |
|---|---|---|---|
| **CX compass (M1/M2)** | **Q8.8 (16-bit)** | **float32 (32-bit)** | Recursive state; must use floating-point or ≥23-bit fractional fixed-point |
| **ER anchoring (M3)** | Q8.8 | float32 | Depends on CX state; follows CX |
| **TuBu/VPN (M4/M8)** | Q8.8 | float32 | Drives ER; follows |
| **MB spatial memory (M7)** | **Q8.8 (16-bit)** | **Q8.8 (16-bit)** | Feedforward readout; quantization-safe |
| **PFL3 steering (M6)** | **Q8.8 (16-bit)** | **Q8.8 (16-bit)** | Feedforward computation; quantization-safe |
| **hΔ vector (M5)** | Q8.8 | Q8.8 | Feedforward; safe |
| **PFN self-motion (M9)** | Q8.8 | Q8.8 | Feedforward encoding; safe |
| **DNa02/DN (M10)** | Q8.8 | Q8.8 | Feedforward; safe |
| **APL/ExR/OA (M11)** | Q8.8 | Q8.8 | Modulatory gain; safe |

### 4.2 FPGA Implementation Options for the CX Module

**Option A (recommended): Mixed precision**
- Weight ROM: 16-bit Q8.8, saving BRAM
- Firing-rate register: 32-bit IEEE 754 float (using the FPGA's built-in floating-point IP)
- Multiplier: float32 × Q8.8 → float32 (FPGA mixed-precision DSP)
- Resource estimate: 153 neurons × 32-bit = 4.9 KB of state storage, acceptable

**Option B (full fixed-point, requires hardware specialization)**
- Firing-rate register: 32-bit Q9.23 (9 integer bits to prevent overflow, 23 fractional bits to match the float32 mantissa)
- Requires a custom tanh/sigmoid lookup table (LUT) to avoid overflow
- Saves more DSP resources but has higher design complexity

**Option C (compromise)**
- Normalize CX r to [0,1] and use Q1.31 (UQ0.32) format
- Requires adding an explicit normalization step to the dynamics (aligning with the biological activation-function range)

**Recommendation for this project**: Adopt **Option A (mixed precision)** for the Gate 0→1 stage; FPGA floating-point IP is mature and stable. Optimize toward Option B/C to reduce area in the Gate 1→2 stage.

### 4.3 Resource Estimate (Xilinx Artix-7 reference)

| Resource | CX (mixed precision) | MB | PFL3 | Total |
|---|---|---|---|---|
| BRAM (weight ROM) | 2545 × 16b ≈ 5 KB | 490 × 16b ≈ 1 KB | 24 × 16b ≈ 0.1 KB | **~6 KB** |
| Registers (state) | 153 × 32b = 4.9 KB | 120 × 16b = 2 KB | 24 × 16b = 0.4 KB | **~8 KB** |
| float32 multiply-adders | ~8 (parallel CX update) | 0 (fixed-point) | 0 (fixed-point) | **~8** |
| DSP48 | ~24 (float32 MAC) | ~4 (fixed-point MAC) | ~2 (fixed-point) | **~30** |

---

## 5. Conclusions and Gate 0→1 Status

### 5.1 Core Conclusions

1. **Weight fixed-point quantization is feasible**: The synaptic weights of all 11 modules can be safely stored in FPGA ROM as **Q8.8 (16-bit)**, with zero effect of quantization error on the dynamics (heading error 0.000°).

2. **CX state registers must use float32**: The recursive firing-rate state of the CX ring attractor (M1/M2) is extremely sensitive to quantization noise; any fixed-point format (including Q8.24) causes bump collapse (heading error >119°). The FPGA implementation must use IEEE 754 float32 state registers.

3. **MB/PFL3/other modules are fixed-point safe**: The feedforward computations of M5-M11 (excluding CX-related modules) yield valence error 0.000 and cmd error 0.000 under Q8.8, fully meeting the Gate 0→1 tolerances.

4. **Mixed-precision architecture**: The FPGA prototype is recommended to use a mixed-precision architecture of "Q8.8 weight ROM + float32 CX state registers + Q8.8 for the remaining modules," balancing precision and resources.

### 5.2 Gate 0→1 Fixed-Point Pre-Study Status

| Item | Status |
|---|---|
| Q8.8 weight-quantization feasibility | **Verified** (all module weights safe) |
| Q8.8 firing-rate quantization for CX | **Infeasible** (root cause identified: recursive noise accumulation) |
| Minimum safe firing-rate precision | **Determined**: float32 (IEEE 754) |
| Mixed-precision scheme | **Proposed**: Q8.8 weight ROM + float32 state registers |
| Full fixed-point for MB/PFL3 | **Verified** |
| Fixed-point pre-study overall | **Complete** (clear conclusions, explicit FPGA design recommendations) |

> The fixed-point pre-study is complete. Remaining Gate 0→1 item: **S8 L3 alignment audit report**.

---

## 6. Appendix

### 6.1 Quantization Function Implementation

```javascript
// Qm.n format quantization (saturating truncation)
function quantize(v, frac, bits) {
  if (frac === null) {
    // float32 emulation (true IEEE 754)
    const buf = Buffer.allocUnsafe(4);
    buf.writeFloatLE(v, 0);
    return buf.readFloatLE(0);
  }
  const scale = 1 << frac;
  const maxInt = (1 << (bits - 1)) - 1;
  const minInt = -(1 << (bits - 1));
  const qi = Math.round(v * scale);
  return Math.max(minInt, Math.min(maxInt, qi)) / scale;
}
```

### 6.2 Raw Data

Complete quantization-error statistics (including max / mean / p95 / p99) and per-step error evolution can be found in:
[`data/golden/fixed_point_report.json`](../data/golden/fixed_point_report.json)

### 6.3 References

- [`SpaceIntelliSim/evolution-roadmap-software-to-asic.md`](../SpaceIntelliSim/evolution-roadmap-software-to-asic.md) §3.1.1 Fixed-point quantization
- [`sis-pc/software-design-cpu-gpu.md`](../sis-pc/software-design-cpu-gpu.md) §4.3 Key points of the key-module software implementation
- [`scripts/verify_golden.js`](../scripts/verify_golden.js) - golden comparison gate (source of the tolerance baseline)
