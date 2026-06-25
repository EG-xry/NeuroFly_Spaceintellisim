#!/usr/bin/env node
/**
 * verify_golden.js
 * ================
 * Stage 0 exit gate -- turn "does it match golden within tolerance" into a **quantifiable, repeatable** check.
 *
 * Using the current core.js real dynamics, feed in exactly the same standard stimulus as
 * [`gen_golden_reference.js`], rerun the three trajectories CX bump / MB learning / PFL3 steering,
 * compare item by item against the frozen `data/golden/cx_golden.json`, output the
 * **max/mean deviation**, and judge pass/fail by tolerance.
 *
 * Purpose:
 * 1. Self-consistency regression: the current implementation should match golden exactly (changing the dynamics but forgetting to re-freeze → gets caught)
 * 2. Cross-substrate foundation: subsequent FPGA/ASIC implementations feed the same stimulus and reuse this comparison logic to judge within-tolerance matching
 *
 * Exit code: 0 = all passed, 1 = some item exceeds tolerance (for use by CI / stage gating)
 *
 * Usage: node scripts/verify_golden.js
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const GOLDEN = path.join(ROOT, 'data', 'golden', 'cx_golden.json');

// ---- Tolerances (gold-standard thresholds for golden comparison) ----
const TOL = {
  heading_deg: 1.0, // per-step heading deviation (degrees)
  coherence: 0.02, // bump concentration
  bump16: 0.05, // per-bin 16-bin projection
  valence: 0.02, // MB valence
  steer_cmd: 0.02, // PFL3 steering command
};

// ---- Load real dynamics (same source as the browser) ----
global.window = {};
global.clamp = (v, a, b) => v < a ? a : v > b ? b : v;
global.wrapAngle = (a) => { const T = Math.PI * 2; while (a > Math.PI) a -= T; while (a < -Math.PI) a += T; return a; };
global.TAU = Math.PI * 2;
['cx', 'mb', 'steering'].forEach(n =>
  require(path.join(ROOT, 'sis-pc', 'app', `${n}_dynamics_data.js`)));
const { ConnectomeDynamics, ConnectomeMemory, ConnectomeSteering, deg } =
  require(path.join(ROOT, 'sis-pc', 'app', 'core.js'));

function fail(msg) { console.error('' + msg); process.exit(1); }

if (!fs.existsSync(GOLDEN)) fail('golden not found: ' + GOLDEN + ' (run gen_golden_reference.js first)');
const golden = JSON.parse(fs.readFileSync(GOLDEN, 'utf8'));

// ===== Replicate gen_golden's stimulus/protocol (must match the generator side) =====
function buildStimulus() {
  const seq = []; const push = (n, w) => { for (let i = 0; i < n; i++) seq.push(w); };
  push(60, 0.0); push(120, 0.03); push(40, 0.0); push(120, -0.03); push(60, 0.0);
  return seq;
}
function deterministicSeed(cx) {
  const c = 0;
  for (let i = 0; i < cx.n; i++) {
    const d = Math.abs(((cx.phase[i] - c + Math.PI) % (2 * Math.PI)) - Math.PI);
    cx.r[i] = Math.exp(-(d * d) / 0.5) * (cx.types[i] === 'D7' ? 0.2 : 1);
  }
}

// ---- Comparison utilities ----
function track(label, errs, tol) {
  const mx = errs.length ? Math.max(...errs) : 0;
  const mean = errs.length ? errs.reduce((a, b) => a + b, 0) / errs.length : 0;
  const ok = mx <= tol;
  console.log(` ${ok ? '' : ''} ${label}: max=${mx.toFixed(4)} mean=${mean.toFixed(4)} (tolerance ${tol})`);
  return ok;
}
function angDiff(a, b) { let d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; }

let allOk = true;

// ===== 1. CX bump trajectory comparison =====
console.log('\n── CX bump trajectory ──');
{
  const cx = new ConnectomeDynamics(global.window.CX_DYNAMICS);
  deterministicSeed(cx);
  const stim = buildStimulus();
  const eHead = [], eCoh = [], eBump = [];
  for (let t = 0; t < stim.length; t++) {
    cx.step(stim[t], null);
    const g = golden.trace[t];
    if (!g) break;
    eHead.push(angDiff(deg(cx.heading()), g.heading));
    eCoh.push(Math.abs(cx.coherence() - g.coherence));
    const b16 = cx.toCompass16();
    for (let i = 0; i < 16; i++) eBump.push(Math.abs(b16[i] - g.bump16[i]));
  }
  allOk = track('heading (deg)', eHead, TOL.heading_deg) && allOk;
  allOk = track('coherence', eCoh, TOL.coherence) && allOk;
  allOk = track('bump16', eBump, TOL.bump16) && allOk;
}

// ===== 2. MB learning trajectory comparison =====
console.log('\n── MB learning trajectory ──');
if (golden.mb_trace && golden.mb_trace.length) {
  const mb = new ConnectomeMemory(global.window.MB_DYNAMICS);
  const sz = 20;
  const protocol = [
    ...Array(8).fill(['A', 6, 4, -1]), ...Array(8).fill(['B', -5, -5, 1]),
    ...Array(3).fill(['A', 6, 4, 0]), ...Array(3).fill(['B', -5, -5, 0]),
  ];
  const eVal = [];
  protocol.forEach(([lbl, x, y, r], i) => {
    mb.encode(x, y, sz);
    const rd = mb.read();
    if (r !== 0) mb.write(r);
    const g = golden.mb_trace[i];
    if (g) eVal.push(Math.abs(rd.valence - g.valence));
  });
  allOk = track('valence', eVal, TOL.valence) && allOk;
} else {
  console.log(' (golden has no mb_trace, skipped)');
}

// ===== 3. PFL3 steering curve comparison =====
console.log('\n── PFL3 steering curve ──');
if (golden.steering_curve && golden.steering_curve.length) {
  const cs = new ConnectomeSteering(global.window.STEERING_DYNAMICS);
  const eCmd = [];
  for (const g of golden.steering_curve) {
    const r = cs.compute(0, g.dtheta_deg * Math.PI / 180);
    eCmd.push(Math.abs(r.cmd - g.cmd));
  }
  allOk = track('cmd (∝sin Δθ)', eCmd, TOL.steer_cmd) && allOk;
} else {
  console.log(' (golden has no steering_curve, skipped)');
}

// ===== Conclusion =====
console.log('\n' + '='.repeat(50));
if (allOk) {
  console.log('golden verification passed: the current implementation matches the frozen gold standard within tolerance');
  process.exit(0);
} else {
  console.log('golden verification failed: some items exceed tolerance');
  console.log(' → if you intentionally modified the dynamics, rerun gen_golden_reference.js to re-freeze');
  console.log(' → if unexpected, the dynamics have been broken and need investigation');
  process.exit(1);
}
