#!/usr/bin/env node
/**
 * gen_golden_reference.js
 * =======================
 * P1 / Stage 0 exit gate -- generate the **golden reference dataset**.
 *
 * Using the **exact same** core.js ConnectomeDynamics as the browser (real v783 CX weights),
 * feed in a **standard angular-velocity stimulus sequence** and record, at each step:
 * - heading : true CX-decoded heading
 * - coherence : single-peak concentration of the bump
 * - bump16 : 16-bin compass projection
 * - r_sample : firing rates of several representative neurons (a few each from EPG/PEN/D7)
 *
 * The output data/golden/cx_golden.json is the **comparison gold standard** for subsequent
 * FPGA/ASIC/RRAM implementations (see SpaceIntelliSim/evolution-roadmap-software-to-asic.md §2.2):
 * any hardware implementation fed the same stimulus must reproduce this golden trajectory within tolerance.
 *
 * Usage: node scripts/gen_golden_reference.js
 */
'use strict';
const fs = require('fs');
const path = require('path');

// Load real CX weights (the browser uses window.CX_DYNAMICS; here we inject via global.window)
global.window = {};
global.clamp = (v, a, b) => v < a ? a : v > b ? b : v;
require(path.join(__dirname, '..', 'sis-pc', 'app', 'cx_dynamics_data.js'));
require(path.join(__dirname, '..', 'sis-pc', 'app', 'mb_dynamics_data.js'));
require(path.join(__dirname, '..', 'sis-pc', 'app', 'steering_dynamics_data.js'));
const { ConnectomeDynamics, ConnectomeMemory, ConnectomeSteering, deg } = require(path.join(__dirname, '..', 'sis-pc', 'app', 'core.js'));
global.wrapAngle = (a) => { const T = Math.PI * 2; while (a > Math.PI) a -= T; while (a < -Math.PI) a += T; return a; };
global.TAU = Math.PI * 2;

const cx = new ConnectomeDynamics(global.window.CX_DYNAMICS);
if (!cx.ok) { console.error('CX_DYNAMICS not loaded'); process.exit(1); }
const mb = new ConnectomeMemory(global.window.MB_DYNAMICS);
const cs = new ConnectomeSteering(global.window.STEERING_DYNAMICS);

// ---- Standard stimulus sequence (deterministic, reproducible): rest→CW→rest→CCW→rest ----
function buildStimulus() {
  const seq = [];
  const push = (n, w) => { for (let i = 0; i < n; i++) seq.push(w); };
  push(60, 0.0); // rest: bump forms
  push(120, 0.03); // positive angular velocity
  push(40, 0.0); // hold at rest
  push(120, -0.03); // negative angular velocity
  push(60, 0.0); // rest
  return seq;
}

// Fixed random seed: initialize with a deterministic seed (overrides ConnectomeDynamics's random seed)
function deterministicSeed(cx) {
  const c = 0; // fixed starting phase 0
  for (let i = 0; i < cx.n; i++) {
    const d = Math.abs(((cx.phase[i] - c + Math.PI) % (2 * Math.PI)) - Math.PI);
    cx.r[i] = Math.exp(-(d * d) / 0.5) * (cx.types[i] === 'D7' ? 0.2 : 1);
  }
}

// Representative neuron sampling (first 4 of each type)
function sampleIdx(cx) {
  const pick = {};
  for (const m of ['EPG', 'PEN', 'PEG', 'D7']) pick[m] = (cx.groups[m] || []).slice(0, 4);
  return pick;
}

function main() {
  deterministicSeed(cx);
  const stim = buildStimulus();
  const samp = sampleIdx(cx);
  const trace = [];

  for (let t = 0; t < stim.length; t++) {
    cx.step(stim[t], null); // pure angular-velocity stimulus (no visual anchoring; tests path integration)
    const bump16 = Array.from(cx.toCompass16(), v => +v.toFixed(4));
    const rs = {};
    for (const m in samp) rs[m] = samp[m].map(k => +cx.r[k].toFixed(4));
    trace.push({
      t,
      angVel: stim[t],
      heading: +deg(cx.heading()).toFixed(2),
      coherence: +cx.coherence().toFixed(4),
      bump16,
      r_sample: rs,
    });
  }

  // ---- MB learning gold standard: KC→MBON valence evolution under a standard reward/punishment sequence ----
  // Learn alternately at fixed sites A (punishment) and B (reward), recording the valence convergence trajectory.
  const mbTrace = [];
  if (mb.ok) {
    const sz = 20;
    const protocol = [
      // [x, y, reward, label]
      ...Array(8).fill(['A', 6, 4, -1]), // site A punishment ×8
      ...Array(8).fill(['B', -5, -5, 1]), // site B reward ×8
      ...Array(3).fill(['A', 6, 4, 0]), // revisit A (retrieval, no learning)
      ...Array(3).fill(['B', -5, -5, 0]), // revisit B
    ];
    let step = 0;
    for (const [label, x, y, r] of protocol) {
      mb.encode(x, y, sz);
      const rd = mb.read();
      if (r !== 0) mb.write(r);
      mbTrace.push({
        step: step++, site: label, reward: r,
        approach: +rd.approach.toFixed(4),
        avoid: +rd.avoid.toFixed(4),
        valence: +rd.valence.toFixed(4),
      });
    }
  }

  // ---- PFL3 steering gold standard: sweep Δθ and record the net steering command (should be ∝ sin(Δθ)) ----
  const steeringCurve = [];
  if (cs.ok) {
    for (let ddeg = -180; ddeg <= 180; ddeg += 15) {
      const r = cs.compute(0, ddeg * Math.PI / 180);
      steeringCurve.push({ dtheta_deg: ddeg, cmd: +r.cmd.toFixed(4),
                           left: +r.left.toFixed(4), right: +r.right.toFixed(4) });
    }
  }

  const golden = {
    meta: {
      source: 'sis-pc/app/cx_dynamics_data.js + mb_dynamics_data.js (real v783 CX+MB)',
      cx_neurons: cx.n,
      cx_groups: Object.fromEntries(Object.keys(cx.groups).map(m => [m, cx.groups[m].length])),
      mb: mb.ok ? { nKC: mb.nKC, nMBON: mb.nMBON } : null,
      steering: cs.ok ? { nPFL3: cs.nPFL3 } : null,
      cx_stimulus: 'rest 60 + CW 120(ω=0.03) + rest 40 + CCW 120(ω=-0.03) + rest 60',
      mb_protocol: 'site A punishment ×8 + site B reward ×8 + revisit A ×3 + revisit B ×3',
      steering_sweep: 'Δθ ∈ [-180°,180°] step 15°, cmd should be ∝ sin(Δθ)',
      n_steps: trace.length,
      note: 'Golden reference: real CX(bump)+MB(learning)+PFL3(steering), for cross-substrate comparison on FPGA/ASIC/RRAM',
      generator: 'scripts/gen_golden_reference.js',
    },
    sample_idx: samp,
    trace,
    mb_trace: mbTrace,
    steering_curve: steeringCurve,
  };

  const outDir = path.join(__dirname, '..', 'data', 'golden');
  fs.mkdirSync(outDir, { recursive: true });
  const out = path.join(outDir, 'cx_golden.json');
  fs.writeFileSync(out, JSON.stringify(golden));

  // Summary
  const peakCoh = Math.max(...trace.map(x => x.coherence));
  const hStart = trace[60].heading, hAfterCW = trace[179].heading, hAfterCCW = trace[339].heading;
  console.log('== golden reference generated ==');
  console.log(' → ' + path.relative(path.join(__dirname, '..'), out));
  console.log(' steps:', trace.length, 'neurons:', cx.n);
  console.log(' peak concentration:', peakCoh.toFixed(3));
  console.log(' heading: after rest', hStart + '° → after CW', hAfterCW + '° → after CCW', hAfterCCW + '°');
  if (golden.mb_trace.length) {
    const mt = golden.mb_trace;
    const aEnd = mt.filter(x => x.site === 'A').pop();
    const bEnd = mt.filter(x => x.site === 'B').pop();
    console.log(' MB learning: site A(punishment) valence→' + aEnd.valence +
                ', site B(reward) valence→' + bEnd.valence + ' (A should be negative / B positive)');
  }
  if (golden.steering_curve.length) {
    const sc = golden.steering_curve;
    const at = (d) => sc.find(x => x.dtheta_deg === d);
    console.log(' PFL3 steering: Δθ=-90°→' + at(-90).cmd + ', +45°→' + at(45).cmd +
                ', +90°→' + at(90).cmd + ' (should be ∝ sin)');
  }
  console.log(' CX bump + MB learning + PFL3 steering trajectories frozen (Stage 0 golden)');
}

main();
