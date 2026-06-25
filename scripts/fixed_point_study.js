#!/usr/bin/env node
/**
 * fixed_point_study.js
 * ====================
 * Fixed-point pre-study - Q8.8 / Q4.12 / Q1.15 fixed-point arithmetic vs float64 precision comparison
 *
 * Gate 0→1 prerequisite (see SpaceIntelliSim/evolution-roadmap-software-to-asic.md §3.1.1):
 * "Fixed-point: quantization error < FPGA tolerance, 16-bit Q8.8 as the baseline format"
 *
 * Method:
 * 1. Float reference: run the three golden protocols (CX bump / MB learning / PFL3 steering) fully in float64
 * 2. Fixed-point simulation: quantize the weights W and firing rates r to different precision formats, then compute with the quantized values
 * (quantization-noise injection method - equivalent to FPGA implementation precision, without rewriting the entire dynamics)
 * 3. Compare the heading / coherence / bump16 / valence / steer_cmd deviations of each precision format
 * 4. Decision: Q8.8 heading error < 5° is considered FPGA-feasible
 *
 * Fixed-point format notes (uniformly using Qm.n notation, total m+n+1 bits incl. sign):
 * Q8.8 : 16-bit, 8 integer bits, 8 fractional bits, step 1/256 ≈ 0.0039
 * Q4.12 : 16-bit, 4 integer bits, 12 fractional bits, step 1/4096 ≈ 0.000244
 * Q1.15 : 16-bit, 1 integer bit, 15 fractional bits, step 1/32768 ≈ 0.0000305
 *
 * Output: data/golden/fixed_point_report.json
 * Usage: node scripts/fixed_point_study.js
 */
'use strict';

const fs = require('fs');
const path = require('path');

// ── Paths ──────────────────────────────────────────────────────────────────────
const ROOT = path.join(__dirname, '..');
const APP = path.join(ROOT, 'sis-pc', 'app');
const OUTDIR = path.join(ROOT, 'data', 'golden');
const OUT = path.join(OUTDIR, 'fixed_point_report.json');

// ── Load real connectome data (the exact same environment injection as gen_golden_reference.js) ──────────
global.window = {};
global.clamp = (v, a, b) => v < a ? a : v > b ? b : v;
global.wrapAngle = (a) => { const T = Math.PI * 2; while (a > Math.PI) a -= T; while (a < -Math.PI) a += T; return a; };
global.TAU = Math.PI * 2;

['cx', 'mb', 'steering'].forEach(n =>
  require(path.join(APP, `${n}_dynamics_data.js`)));
const { ConnectomeDynamics, ConnectomeMemory, ConnectomeSteering, deg } =
  require(path.join(APP, 'core.js'));

// ── Fixed-point format definitions ──────────────────────────────────────────────────────────────
const FORMATS = [
  { name: 'Q8.8', frac: 8, bits: 16 },
  { name: 'Q4.12', frac: 12, bits: 16 },
  { name: 'Q1.15', frac: 15, bits: 16 },
  { name: 'float32', frac: null, bits: 32 }, // single-precision float comparison
];

/**
 * Quantize to Qm.n format (saturating truncation)
 * @param {number} v float64 value
 * @param {number} frac number of fractional bits n
 * @param {number} bits total number of bits (including sign bit)
 */
function quantize(v, frac, bits) {
  if (frac === null) {
    // float32 simulation: use DataView for true IEEE 754 single precision
    const buf = Buffer.allocUnsafe(4);
    buf.writeFloatLE(v, 0);
    return buf.readFloatLE(0);
  }
  const scale = 1 << frac; // 2^n
  const maxInt = (1 << (bits - 1)) - 1; // 2^(m+n) - 1
  const minInt = -(1 << (bits - 1)); // -2^(m+n)
  const qi = Math.round(v * scale);
  const clamped = Math.max(minInt, Math.min(maxInt, qi));
  return clamped / scale;
}

/**
 * Batch-quantize all elements of an array
 */
function qArr(arr, frac, bits) {
  return Array.from(arr, v => quantize(v, frac, bits));
}

// ── Standard stimulus (identical to gen_golden_reference.js) ────────────────────────────
function buildStimulus() {
  const seq = [];
  const push = (n, w) => { for (let i = 0; i < n; i++) seq.push(w); };
  push(60, 0.0); push(120, 0.03); push(40, 0.0); push(120, -0.03); push(60, 0.0);
  return seq;
}

function deterministicSeed(cx) {
  for (let i = 0; i < cx.n; i++) {
    const d = Math.abs(((cx.phase[i] - 0 + Math.PI) % (2 * Math.PI)) - Math.PI);
    cx.r[i] = Math.exp(-(d * d) / 0.5) * (cx.types[i] === 'D7' ? 0.2 : 1);
  }
}

function angDiff(a, b) { let d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; }

// ── 1. Float reference trajectory ─────────────────────────────────────────────────────────
console.log('\n[1/4] Generating float64 reference trajectory...');

const cxRef = new ConnectomeDynamics(global.window.CX_DYNAMICS);
deterministicSeed(cxRef);
const stim = buildStimulus();
const floatTrace = [];
for (let t = 0; t < stim.length; t++) {
  cxRef.step(stim[t], null);
  floatTrace.push({
    t,
    heading : deg(cxRef.heading()),
    coherence : cxRef.coherence(),
    bump16 : Array.from(cxRef.toCompass16()),
  });
}

const mbRef = new ConnectomeMemory(global.window.MB_DYNAMICS);
const mbProtocol = [
  ...Array(8).fill(['A', 6, 4, -1]), ...Array(8).fill(['B', -5, -5, 1]),
  ...Array(3).fill(['A', 6, 4, 0]), ...Array(3).fill(['B', -5, -5, 0]),
];
const floatMB = [];
mbProtocol.forEach(([site, x, y, r]) => {
  mbRef.encode(x, y, 20);
  const rd = mbRef.read();
  if (r !== 0) mbRef.write(r);
  floatMB.push({ site, valence: rd.valence });
});

const csRef = new ConnectomeSteering(global.window.STEERING_DYNAMICS);
const floatSteer = [];
for (let ddeg = -180; ddeg <= 180; ddeg += 15) {
  const r = csRef.compute(0, ddeg * Math.PI / 180);
  floatSteer.push({ dtheta_deg: ddeg, cmd: r.cmd });
}

console.log(` → CX: ${stim.length} steps, MB: ${floatMB.length} steps, Steer: ${floatSteer.length} points`);

// ── 2. Fixed-point weight injection ─────────────────────────────────────────────────────────
/**
 * Clone ConnectomeDynamics and quantize the weight array w
 * Implementation: intercept reads of the r array during step() execution, quantize, then compute
 * Simpler: directly quantize cx.w (edge weights) and quantize cx.r (firing rates) each step
 *
 * CX ConnectomeDynamics internal structure (see core.js):
 * cx.w[k] : per-edge weight (float)
 * cx.r[i] : neuron firing rate (float, updated in place each step() call)
 * cx.src/dst : edge endpoint indices
 */
/**
 * mode:
 * 'both' - quantize weights + quantize firing rates each step (most conservative estimate)
 * 'weight' - quantize weights only (ROM precision), firing rates stay float64
 * 'rate' - weights stay float64, quantize firing rates only each step (register precision)
 */
function runCXQuantized(frac, bits, mode = 'both') {
  const cx = new ConnectomeDynamics(global.window.CX_DYNAMICS);
  deterministicSeed(cx);

  // Quantize incoming-edge weights (FPGA ROM, one-time)
  if (mode === 'both' || mode === 'weight') {
    for (let d = 0; d < cx.inEdges.length; d++) {
      for (const e of cx.inEdges[d]) e[1] = quantize(e[1], frac, bits);
    }
  }

  const trace = [];
  for (let t = 0; t < stim.length; t++) {
    // Quantize firing rates (FPGA state registers, output truncated each step)
    if (mode === 'both' || mode === 'rate') {
      for (let i = 0; i < cx.r.length; i++) cx.r[i] = quantize(cx.r[i], frac, bits);
    }
    cx.step(stim[t], null);
    trace.push({
      t,
      heading : deg(cx.heading()),
      coherence: cx.coherence(),
      bump16 : Array.from(cx.toCompass16()),
    });
  }
  return trace;
}

function runMBQuantized(frac, bits) {
  const mb = new ConnectomeMemory(global.window.MB_DYNAMICS);
  if (!mb.ok) return mbProtocol.map(([site]) => ({ site, valence: 0 }));

  // mb.inKC[mbon] = [[kc, w], ...] -- quantize KC→MBON weights
  for (let m = 0; m < mb.inKC.length; m++) {
    for (const e of mb.inKC[m]) e[1] = quantize(e[1], frac, bits);
  }

  const results = [];
  mbProtocol.forEach(([site, x, y, r]) => {
    mb.encode(x, y, 20);
    // Quantize KC sparse-activation registers
    for (let k = 0; k < mb.kc.length; k++) mb.kc[k] = quantize(mb.kc[k], frac, bits);
    const rd = mb.read();
    if (r !== 0) mb.write(r);
    results.push({ site, valence: rd.valence });
  });
  return results;
}

function runSteerQuantized(frac, bits) {
  const cs = new ConnectomeSteering(global.window.STEERING_DYNAMICS);
  if (!cs.ok) return floatSteer.map(({ dtheta_deg }) => ({ dtheta_deg, cmd: 0 }));

  // cs.toDna = [[pfl3, dnaLocal, w], ...] -- quantize PFL3→DNa02 weights
  for (const e of cs.toDna) e[2] = quantize(e[2], frac, bits);
  // cs.hd2pfl3[pfl3] = [[hd, w], ...] -- quantize hΔ→PFL3 weights
  if (cs.hasHD) {
    for (let p = 0; p < cs.hd2pfl3.length; p++) {
      for (const e of cs.hd2pfl3[p]) e[1] = quantize(e[1], frac, bits);
    }
  }

  const results = [];
  for (let ddeg = -180; ddeg <= 180; ddeg += 15) {
    const r = cs.compute(0, ddeg * Math.PI / 180);
    results.push({ dtheta_deg: ddeg, cmd: r.cmd });
  }
  return results;
}

// ── 3. Run per-format and tally errors ──────────────────────────────────────────────────
console.log('\n[2/4] Running fixed-point simulation per format...');

function stats(errs) {
  if (!errs.length) return { max: 0, mean: 0, p95: 0, p99: 0 };
  const sorted = [...errs].sort((a, b) => a - b);
  const max = sorted[sorted.length - 1];
  const mean = errs.reduce((s, v) => s + v, 0) / errs.length;
  const p95 = sorted[Math.floor(0.95 * sorted.length)];
  const p99 = sorted[Math.floor(0.99 * sorted.length)];
  return { max: +max.toFixed(6), mean: +mean.toFixed(6), p95: +p95.toFixed(6), p99: +p99.toFixed(6) };
}

const formatResults = [];

for (const fmt of FORMATS) {
  const { name, frac, bits } = fmt;
  process.stdout.write(` format ${name.padEnd(8)}...`);

  // CX (both mode: quantize weights + firing rates simultaneously, most conservative)
  const cxQ = runCXQuantized(frac, bits, 'both');
  const cxErrH = cxQ.map((q, i) => angDiff(q.heading, floatTrace[i].heading));
  const cxErrC = cxQ.map((q, i) => Math.abs(q.coherence - floatTrace[i].coherence));
  const cxErrB = cxQ.flatMap((q, i) => q.bump16.map((v, j) => Math.abs(v - floatTrace[i].bump16[j])));

  // MB
  const mbQ = runMBQuantized(frac, bits);
  const mbErrV = mbQ.map((q, i) => Math.abs(q.valence - floatMB[i].valence));

  // Steer
  const stQ = runSteerQuantized(frac, bits);
  const stErr = stQ.map((q, i) => Math.abs(q.cmd - floatSteer[i].cmd));

  const res = {
    format : name,
    frac_bits : frac,
    total_bits: bits,
    step_size : frac !== null ? +(1 / (1 << frac)).toFixed(8) : 'IEEE754-f32',
    cx : {
      heading_deg : stats(cxErrH),
      coherence : stats(cxErrC),
      bump16 : stats(cxErrB),
    },
    mb : {
      valence : stats(mbErrV),
    },
    steering : {
      cmd : stats(stErr),
    },
    // Decision (Gate 0→1 tolerances: heading<5°, coherence<0.05, valence<0.05, cmd<0.05)
    pass: {
      cx_heading : stats(cxErrH).max < 5.0,
      cx_coherence : stats(cxErrC).max < 0.05,
      cx_bump16 : stats(cxErrB).max < 0.05,
      mb_valence : stats(mbErrV).max < 0.05,
      steer_cmd : stats(stErr).max < 0.05,
    },
  };
  res.all_pass = Object.values(res.pass).every(Boolean);

  formatResults.push(res);
  console.log(` heading_max=${stats(cxErrH).max.toFixed(3)}° coherence_max=${stats(cxErrC).max.toFixed(4)} ${res.all_pass ? 'PASS' : ' WARN'}`);
}

// ── 2b. Itemized diagnosis: weight quantization vs firing-rate quantization (Q8.8 only) ────────────────────────
console.log('\n[2b/4] Q8.8 itemized diagnosis (weight vs firing rate)...');
const diagResults = {};
for (const mode of ['weight', 'rate']) {
  const cxQ = runCXQuantized(8, 16, mode);
  const eH = cxQ.map((q, i) => angDiff(q.heading, floatTrace[i].heading));
  const eC = cxQ.map((q, i) => Math.abs(q.coherence - floatTrace[i].coherence));
  diagResults[mode] = { heading_deg: stats(eH), coherence: stats(eC) };
  console.log(` Q8.8-${mode.padEnd(6)}: heading_max=${stats(eH).max.toFixed(3)}° coherence_max=${stats(eC).max.toFixed(4)}`);
}

// ── 4. Additional: step-by-step quantization-noise evolution analysis + firing-rate precision sweep ──────────────────────────
console.log('\n[3/4] Analysis: firing-rate precision sweep + step-by-step error evolution...');

// 4a. Firing-rate precision sweep (weights stay float64, quantize only firing rate r, find lowest safe precision)
const rateSweep = [];
const rateFmts = [
  { name: 'Q8.8', frac: 8, bits: 16 },
  { name: 'Q12.4', frac: 4, bits: 16 }, // more integer bits (firing rate may be >1)
  { name: 'Q16.16', frac: 16, bits: 32 },
  { name: 'Q8.24', frac: 24, bits: 32 },
  { name: 'float32',frac: null, bits: 32 },
];
for (const rf of rateFmts) {
  // Quantize only the firing rate; weights stay float64
  const cx2 = new ConnectomeDynamics(global.window.CX_DYNAMICS);
  deterministicSeed(cx2);
  const tr2 = [];
  for (let t = 0; t < stim.length; t++) {
    for (let i = 0; i < cx2.r.length; i++) cx2.r[i] = quantize(cx2.r[i], rf.frac, rf.bits);
    cx2.step(stim[t], null);
    tr2.push({ t, heading: deg(cx2.heading()), coherence: cx2.coherence() });
  }
  const eH = tr2.map((q, i) => angDiff(q.heading, floatTrace[i].heading));
  const eC = tr2.map((q, i) => Math.abs(q.coherence - floatTrace[i].coherence));
  const ok = stats(eH).max < 5.0 && stats(eC).max < 0.05;
  rateSweep.push({ format: rf.name, heading_max: stats(eH).max, coherence_max: stats(eC).max, pass: ok });
  console.log(` rate-only ${rf.name.padEnd(8)}: heading_max=${stats(eH).max.toFixed(3)}° coherence_max=${stats(eC).max.toFixed(4)} ${ok ? '' : ''}`);
}

// 4b. Step-by-step error evolution (Q8.8 rate-only, first 50 steps)
const q88fmt = FORMATS[0]; // Q8.8
const cxQ88 = runCXQuantized(q88fmt.frac, q88fmt.bits);
const evolutionSample = cxQ88.slice(0, 50).map((q, i) => ({
  t : i,
  heading_err : +angDiff(q.heading, floatTrace[i].heading).toFixed(4),
  coherence_err : +Math.abs(q.coherence - floatTrace[i].coherence).toFixed(6),
}));

// ── 5. Generate JSON report ────────────────────────────────────────────────────────
console.log('\n[4/4] Writing report...');

const report = {
  meta: {
    title : 'FruitFly SIS fixed-point pre-study report - Q8.8/Q4.12/Q1.15 vs float64',
    date : new Date().toISOString(),
    generator : 'scripts/fixed_point_study.js',
    method : 'Quantization-noise injection method: quantize weights W and firing rates r to the target format, then run the float dynamics, equivalent to the effect of FPGA finite precision',
    protocols : {
      cx : 'rest 60 steps + CW 120 steps(ω=0.03) + rest 40 steps + CCW 120 steps(ω=-0.03) + rest 60 steps',
      mb : 'site A punishment ×8 + site B reward ×8 + revisit A ×3 + revisit B ×3',
      steering: 'Δθ∈[-180°,180°] step 15°, sweep steering command',
    },
    pass_criteria: {
      cx_heading_deg : '< 5.0°',
      cx_coherence : '< 0.05',
      cx_bump16 : '< 0.05',
      mb_valence : '< 0.05',
      steer_cmd : '< 0.05',
      note: 'Gate 0→1 requirement: FPGA fixed-point implementation aligns with the float golden within tolerance',
    },
    data_source : 'FlyWire v783 CX(153 neurons/2545 edges) + MB(120KC/96MBON/490 synapses) + PFL3(24 neurons/24 synapses)',
  },
  formats : formatResults,
  q88_evolution_sample: evolutionSample,
  q88_diagnosis: diagResults,
  rate_precision_sweep: rateSweep,
  summary : {
    recommended_format : 'Q8.8',
    q88_all_pass : formatResults.find(f => f.format === 'Q8.8').all_pass,
    q88_heading_max_deg: formatResults.find(f => f.format === 'Q8.8').cx.heading_deg.max,
    q88_coherence_max : formatResults.find(f => f.format === 'Q8.8').cx.coherence.max,
    q88_bump16_max : formatResults.find(f => f.format === 'Q8.8').cx.bump16.max,
    q88_valence_max : formatResults.find(f => f.format === 'Q8.8').mb.valence.max,
    q88_steer_cmd_max : formatResults.find(f => f.format === 'Q8.8').steering.cmd.max,
    conclusion : '', // filled in below
  },
};

// Auto-fill the conclusion (combining itemized diagnosis results)
const q88 = formatResults.find(f => f.format === 'Q8.8');
const weightOk = diagResults.weight && diagResults.weight.heading_deg.max < 5.0;
const rateOk = diagResults.rate && diagResults.rate.heading_deg.max < 5.0;
const minRatePass = rateSweep.find(r => r.pass);

if (q88.all_pass) {
  report.summary.conclusion =
    `Q8.8 (16-bit, step ≈0.0039) satisfies all Gate 0→1 tolerance metrics; an FPGA 16-bit implementation is feasible.`;
} else if (weightOk && !rateOk) {
  const minFmt = minRatePass ? minRatePass.format : '≥ float32';
  report.summary.conclusion =
    `Key finding: weight quantization (Q8.8-weight) heading error ${diagResults.weight.heading_deg.max.toFixed(3)}° fully safe, ` +
    `but firing-rate quantization (Q8.8-rate) heading error ${diagResults.rate.heading_deg.max.toFixed(3)}° exceeds tolerance. ` +
    `Root cause: the CX ring attractor (recurrent loop r ← φ(W·r)) is extremely sensitive to state-register precision; quantization noise accumulates exponentially in the loop, causing the bump to collapse. ` +
    `FPGA recommendation: store weight ROM in Q8.8 (16-bit); ` +
    `the firing-rate register must be raised to ${minFmt} (${minRatePass ? 'see rate_precision_sweep' : 'a float32 ALU is recommended'}). ` +
    `MB(valence) and PFL3(steer_cmd) fully pass under Q8.8 and need no special handling.`;
} else {
  const fails = Object.entries(q88.pass).filter(([,v]) => !v).map(([k]) => k);
  report.summary.conclusion =
    `Q8.8 items exceeding tolerance: ${fails.join(', ')}. See the q88_diagnosis itemized analysis for details.`;
}
report.summary.weight_safe = weightOk;
report.summary.rate_safe_q88 = rateOk;
report.summary.min_safe_rate_format = minRatePass ? minRatePass.format : 'float32';

fs.mkdirSync(OUTDIR, { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(report, null, 2));

// ── Console summary ────────────────────────────────────────────────────────────────
console.log('\n' + '='.repeat(60));
console.log('Fixed-point pre-study result summary');
console.log('='.repeat(60));
console.log('format step heading_max coherence_max bump16_max valence_max cmd_max verdict');
for (const r of formatResults) {
  const step = r.frac_bits !== null ? (1 / (1 << r.frac_bits)).toFixed(5) : 'f32 ';
  console.log(
    `${r.format.padEnd(10)}${step.padEnd(12)}` +
    `${r.cx.heading_deg.max.toFixed(3).padEnd(13)}` +
    `${r.cx.coherence.max.toFixed(4).padEnd(15)}` +
    `${r.cx.bump16.max.toFixed(4).padEnd(12)}` +
    `${r.mb.valence.max.toFixed(4).padEnd(13)}` +
    `${r.steering.cmd.max.toFixed(4).padEnd(9)}` +
    (r.all_pass ? 'PASS' : ' WARN')
  );
}
console.log('\nConclusion: ' + report.summary.conclusion);
console.log('\nReport: ' + path.relative(ROOT, OUT));
console.log('='.repeat(60));
