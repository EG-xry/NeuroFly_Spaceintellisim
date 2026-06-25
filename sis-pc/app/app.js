// ============================================================
// SpaceIntelliSim v2 · app.js -- main controller: orchestrates the neural-module closed loop + rendering + interaction
// Closed loop: sensing (World) -> ER anchoring / path integration -> CompassCore -> MB memory / FB planning -> PFL3 steering -> motion (World)
// ============================================================
'use strict';

// Note: core.js already declares CompassCore/PathIntegrator/VectorPlanner/
// SpatialMemory/steer (class/function) plus TAU/deg/rad/wrapAngle/clamp in the global scope.
// Since multiple <script> tags share the global lexical environment, app.js can use these global symbols directly,
// and must never re-declare them with const (otherwise an "already been declared" SyntaxError).

// ---------- Instances ----------
const N = 16;
const compass = new CompassCore(N);
const path = new PathIntegrator();
const planner = new VectorPlanner();
const memory = new SpatialMemory(64, 8);
const world = new World(10);
// Real connectome subgraph (injected into window.CONNECTOME by index.html after loading connectome_viz.json);
// if unavailable, falls back to the built-in hand-written simplified graph.
const graph = new NeuroGraph(N, 12, (typeof window!=='undefined' && window.CONNECTOME) || null);
const heatmap = new VIZ.Heatmap(120);
// Real v783 CX connectome dynamics (153 neurons, real W drives the ring attractor);
// data is injected into window.CX_DYNAMICS by cx_dynamics_data.js; if unavailable, falls back to the hand-written compass.
const cxDyn = new ConnectomeDynamics(
  (typeof window!=='undefined' && window.CX_DYNAMICS) || null,
  (typeof window!=='undefined' && window.VISUAL_FRONTEND) || null); // M8 visual frontend
// Real v783 MB mushroom-body memory (real KC→MBON weights + DAN dopamine plasticity);
// data is injected into window.MB_DYNAMICS by mb_dynamics_data.js; if unavailable, uses the hand-written SpatialMemory.
const mbDyn = new ConnectomeMemory((typeof window!=='undefined' && window.MB_DYNAMICS) || null);
let activeMem = mbDyn.ok ? mbDyn : memory; // Currently active memory module (for HUD/visualization)
// Real v783 PFL3 steering circuit (left/right populations sin(Δθ) + PFL3→DNa02);
// data is injected into window.STEERING_DYNAMICS by steering_dynamics_data.js; if unavailable, uses the hand-written steer.
const steerDyn = new ConnectomeSteering((typeof window!=='undefined' && window.STEERING_DYNAMICS) || null);
// M9 real v783 PFN self-motion velocity encoding (EPG→PFN→hΔ path-integration pathway);
// data is injected into window.SELF_MOTION by self_motion_data.js; if unavailable, no PFN state is shown.
const selfMotion = new ConnectomeSelfMotion((typeof window!=='undefined' && window.SELF_MOTION) || null);
// M10 real v783 DNa02 descending motor output network (PFL3→DNa02→DN downstream, 30 edges);
// data is injected into window.MOTOR_OUTPUT by motor_output_data.js; if unavailable, keeps the original motion logic only.
const motorOut = new ConnectomeMotorOutput((typeof window!=='undefined' && window.MOTOR_OUTPUT) || null);
// M11 real v783 neuromodulatory state-modulation network (APL/ExR/OA global gain modulation);
// data is injected into window.STATE_MODULATOR by state_modulator_data.js; if unavailable, no modulation state is shown.
const stateMod = new ConnectomeStateModulator((typeof window!=='undefined' && window.STATE_MODULATOR) || null);

let state = {
  playing:true, speed:10, dark:false, useMemory:true, useSky:false, useVisual:false,
  useSelfMotion:true, // M9 PFN self-motion encoding toggle
  placeMode:'food', // Type placed when clicking the world
  step:0, steerOut:{cmd:0,left:0,right:0,dtheta:0},
  targetAng:null, danMsg:'-', valence:0,
};

// ---------- Canvases ----------
const cv = {
  graph: document.getElementById('graph'),
  world: document.getElementById('world'),
  compass: document.getElementById('compass'),
  heatmap: document.getElementById('heatmap'),
};
const cx = {};
for(const k in cv) cx[k]=cv[k].getContext('2d');

function fit(canvas){
  const r=canvas.parentElement.getBoundingClientRect();
  const dpr=window.devicePixelRatio||1;
  canvas.width=Math.max(2,r.width)*dpr; canvas.height=Math.max(2,r.height)*dpr;
  canvas.style.width=r.width+'px'; canvas.style.height=r.height+'px';
  canvas.getContext('2d').setTransform(dpr,0,0,dpr,0,0);
  return {w:r.width,h:r.height};
}
let dims={};
function resizeAll(){
  dims.graph=fit(cv.graph);
  dims.world=fit(cv.world);
  dims.heatmap=fit(cv.heatmap);
  // compass has a fixed size
  dims.compass={w:150,h:150};
}
window.addEventListener('resize', resizeAll);

// ============================================================
// One simulation step (core closed loop)
// ============================================================
function tick(){
  state.step++;
  // --- 1. Sensing: direction to the nearest goal (approach cue) ---
  const ng = world.nearestGoal();
  // --- 2. MB spatial memory: encode the current position, retrieve its value (real MB preferred, otherwise hand-written) ---
  const MEM = mbDyn.ok ? mbDyn : memory;
  activeMem = MEM; // For the HUD/visualization to read
  MEM.encode(world.agent.x, world.agent.y, world.size*2);
  const mem = MEM.read();
  state.valence = mem.valence;

  // --- 3. Goal-direction decision (FB vector planning) ---
  let goals = [];
  if(ng){
    // Memory modulation: high approach value increases the approach weight; if the memory there is negative (danger), it is reduced
    let val = 1;
    if(state.useMemory) val = clamp(0.5 + mem.valence, 0.05, 1.5);
    goals.push({ ang: ng.ang, dist: ng.dist, value: val });
  }
  // When there is no goal: use the home vector to return home (path-integration demo)
  if(goals.length===0){
    const hv = path.homeVector();
    if(hv.dist>0.3) goals.push({ang:hv.ang, dist:hv.dist, value:0.6});
  }
  const targetAng = goals.length? planner.plan(goals) : world.agent.theta;
  state.targetAng = targetAng;

  // --- 4. Estimate heading (CompassCore bump) ---
  // Compute the real angular velocity (shared by the real CX dynamics / hand-written bump)
  const angVelReal = wrapAngle(world.agent.theta - (state._lastTheta ?? world.agent.theta));
  // Real CX connectome dynamics: drive the ring attractor with the real W
  if(cxDyn.ok){
    // Anchoring: the sky compass (polarized-light global heading, TuBu→ER) takes priority; otherwise ER visual-landmark anchoring;
    // dark and without a sky compass → pure path integration (no anchoring).
    let anchor = null;
    if(state.useSky && cxDyn.hasTuBu){
      // M4 sky compass: polarized-light azimuth drives TuBu→ER
      // M8 visual frontend: if useVisual is enabled, the VPN population vector supplements anchoring (well-covered azimuth accuracy 5°-15°)
      anchor = {
        sky: world.agent.theta,
        gain: 0.05,
        visual: state.useVisual && cxDyn.hasVPN ? world.agent.theta : null,
        vgain: 1.0
      };
    } else if(state.useVisual && cxDyn.hasVPN){
      // M8 VPN population-vector standalone anchoring (no sky compass, pure visual-frontend navigation)
      anchor = {visual: world.agent.theta, vgain: 1.0};
    } else if(!state.dark){
      anchor = {theta: world.agent.theta, gain: 0.2};
    }
    cxDyn.step(angVelReal, anchor);
    // Project the real CX bump back onto 16 bins to calibrate the hand-written compass (keeping the downstream interface unchanged)
    const c16 = cxDyn.toCompass16();
    for(let i=0;i<N;i++) compass.act[i] = c16[i];
  }
  const est = cxDyn.ok ? cxDyn.heading() : compass.heading();

  // --- 5. PFL3 steering (real PFL3 left/right population circuit preferred, otherwise hand-written sin) ---
  state.steerOut = steerDyn.ok ? steerDyn.compute(est, targetAng) : steer(est, targetAng);

  // --- 6. Motion (embodied world) ---
  const moved = world.move(state.steerOut.cmd);
  path.integrate(moved.dx, moved.dy);

  // M10 DNa02 descending motor output: inject the net steering command into the DNa02 left/right channels → real DNa02→DN downstream propagation
  // cmd > 0 (counterclockwise) → left DNa02 active → drives the left-side DN premotor network;
  // cmd < 0 (clockwise) → right DNa02 active → drives the right-side DN premotor network.
  if(motorOut.ok){
    motorOut.drive(state.steerOut.cmd);
  }

  // M11 state modulation: APL updates the sparsification inhibition based on the current KC; ExR modulates the compass based on motion intensity;
  // OA raises the global arousal gain on reward. All are multiplicative modulation and do not change the main W·H path.
  if(stateMod.ok){
    const motion = Math.min(1, Math.abs(state.steerOut.cmd)*1.5 + Math.hypot(moved.dx,moved.dy)*20);
    stateMod.updateAPL(activeMem.ok ? activeMem.kc : memory.kc);
    stateMod.updateExR(motion, 1.0);
    stateMod.updateOA(state.valence > 0.05 ? 1 : state.valence < -0.05 ? -1 : 0, motion);
  }

  // M9 PFN self-motion encoding: encode the current displacement (vx,vy) as PFN population activity in the current heading reference frame,
  // and inject it upstream into FB vector planning via real PFN→hΔ (710 edges) (hΔ displacement integration).
  // This upgrades path integration from a "hand-written angular-velocity bias" to a "real PFN population velocity representation".
  if(selfMotion.ok && state.useSelfMotion){
    selfMotion.encode(est, moved.dx, moved.dy, 1.0);
  }

  // --- 7~8. bump update ---
  // The real CX dynamics were already driven in step 4 using real W + angular velocity + ER anchoring;
  // only when there is no real connectome data do we fall back to the hand-written compass (path-integration shift + ER anchor).
  if(!cxDyn.ok){
    compass.shift(angVelReal);
    if(!state.dark){
      const idx = Math.round(deg(world.agent.theta)/360*N) % N;
      compass.anchor(idx, 0.10);
    } else {
      compass.shift(rad((Math.random()-0.5)*1.2)); // Drift noise
    }
    compass.normalize();
  }
  state._lastTheta = world.agent.theta;

  // --- 9. Reward/punishment -> DAN writes to memory (real MB or hand-written, the same MEM as in step 2) ---
  const reward = world.checkReward();
  if(reward!==0 && state.useMemory){
    MEM.write(reward);
    state.danMsg = reward>0?'Reward (approach↑)':'Punishment (avoidance↑)';
  } else if(reward===0){
    MEM.write(0);
  }
  // After reaching a goal, if all are reached, add a new random goal (for continuous demonstration)
  if(world.allReached()){
    const rx=(Math.random()-0.5)*16, ry=(Math.random()-0.5)*16;
    world.addGoal(rx,ry,'food');
  }

  // --- 10. Update neuron activations (visualization) ---
  updateGraphActivation(ng, mem);
  heatmap.push(graph);
}

function updateGraphActivation(ng, mem){
  const g=graph;
  // Module-level activation: compatible with both the hand-written graph (1 node per module) and the real graph (many neurons per module).
  const setMod=(m,v)=>g.setModuleAct(m, clamp(v,0,1));

  // Sensory / visual / ER visual anchoring
  setMod('SEN', ng? 0.3+1/(1+ng.dist):0.1);
  setMod('VIS', state.dark?0.05:0.8);
  setMod('ER', state.dark?0.05:0.8);

  // E-PG compass ring: map the 16-dim bump onto the module's real EPG neurons (count may differ)
  const epgIds=g.modules['EPG']||[];
  if(epgIds.length){
    for(let k=0;k<epgIds.length;k++){
      const bi=Math.floor(k/epgIds.length*compass.act.length)%compass.act.length;
      g.setAct(epgIds[k], compass.act[bi]);
    }
  }

  // P-EN path integration: driven by angular velocity
  const angVel=Math.abs(wrapAngle(world.agent.theta-(state._lastTheta2??world.agent.theta)));
  state._lastTheta2=world.agent.theta;
  setMod('PEN', 0.3+angVel*10);

  // M9 PFN self-motion: map the real PFN population activation onto the PEN module in the graph (closely related functionally, so they share a visualization)
  // PFN is PEN's upstream self-motion signal source; here the mean of the PFN left/right populations is added to the PEN activation to reflect the real input strength
  if(selfMotion.ok && state.useSelfMotion){
    const pfnDrive = (selfMotion.pfnRightMean + selfMotion.pfnLeftMean) * 0.5;
    setMod('PEN', clamp(0.3 + angVel*8 + pfnDrive*2, 0, 1));
  }

  // MB: sparse KC activation (light up some KC neurons according to the memory sparse code; real MB or hand-written)
  const kcIds=g.modules['KC']||[];
  if(kcIds.length){
    for(let k=0;k<kcIds.length;k++){
      const mi=Math.floor(k/kcIds.length*activeMem.nKC);
      g.setAct(kcIds[k], activeMem.kc[mi]>0?0.9:0.06);
    }
  }
  setMod('DAN', Math.max(activeMem.danApproach, activeMem.danAvoid));
  setMod('MBON', 0.3+Math.abs(mem.valence));

  // FB vector planning (M5): the real hΔ→PFL3 encodes the goal vector; its strength drives the FB module activation
  let fbAct = 0.3+planner.activity*0.7;
  if(steerDyn.ok && steerDyn.hasHD && state.targetAng!=null){
    const hv = steerDyn.decodeHDTarget(state.targetAng);
    fbAct = clamp(0.3 + hv.strength*1.2, 0, 1); // Real hΔ vector encoding strength
  }
  setMod('FB', fbAct);
  setMod('PFL', 0.2+Math.abs(state.steerOut.cmd));
  // M10 real downstream DN network: modulate the visualization with the DNa02-driven mean + max downstream DN activation
  if(motorOut.ok){
    const dnDrv = clamp(motorOut.dnMean * 3 + Math.abs(state.steerOut.cmd)*0.4, 0, 1);
    setMod('DN', clamp(0.1 + dnDrv, 0, 1));
    setMod('MOT', clamp(0.05 + motorOut.dnMax * 2 + Math.abs(state.steerOut.cmd)*0.3, 0, 1));
  } else {
    setMod('DN', 0.2+Math.abs(state.steerOut.cmd)*0.9);
    setMod('MOT', 0.15+Math.abs(state.steerOut.cmd)*0.8);
  }

  // M11 state-modulation visualization: the APL/ExR/OA gain state is reflected in the SEN module brightness
  if(stateMod.ok){
    const sm=stateMod.summary();
    // The ExR compass gain is added to the ER module (ExR is ER's modulation companion layer)
    setMod('ER', clamp((state.dark?0.05:0.6) + sm.exrGain*0.4, 0, 1));
    // The OA arousal gain is added to the SEN module (octopamine raises the sensory-input gain)
    setMod('SEN', clamp((ng? 0.3+1/(1+ng.dist):0.1) + sm.oaGain*0.2, 0, 1));
  }
}

// ============================================================
// Rendering
// ============================================================
function render(){
  graph.draw(cx.graph, dims.graph.w, dims.graph.h);
  VIZ.drawWorld(cx.world, dims.world.w, dims.world.h, world);
  VIZ.drawCompass(cx.compass, 150, 150, compass,
    state.targetAng!==null?deg(state.targetAng):0, deg(world.agent.theta));
  heatmap.draw(cx.heatmap, dims.heatmap.w, dims.heatmap.h);
  updateHUD();
}

function updateHUD(){
  const $=id=>document.getElementById(id);
  $('heading').textContent = deg(compass.heading()).toFixed(0)+'°';
  const cohEl=$('cnCoh'); if(cohEl) cohEl.textContent = cxDyn.ok ? cxDyn.coherence().toFixed(2) : '-';
  $('tgt').textContent = state.targetAng!==null? deg(state.targetAng).toFixed(0)+'°':'-';
  $('steer').textContent = state.steerOut.cmd.toFixed(2);
  $('step').textContent = state.step;
  $('reached').textContent = world.goals.filter(g=>g.reached).length;
  $('mode').textContent = state.dark?'Dark (path integration)':'Visual anchoring';
  $('kc').textContent = (activeMem.kcSparsity()*100).toFixed(0)+'%';
  const mA=activeMem.mbonApproach, mV=activeMem.mbonAvoid;
  $('mbonA').textContent = mA.toFixed(2);
  $('mbonV').textContent = mV.toFixed(2);
  // The bars show the relative proportion of the two (real MBON is a firing rate, whose magnitude may be <1)
  const sum=Math.max(mA+mV, 1e-3);
  $('barA').style.width = (mA/sum*100)+'%';
  $('barV').style.width = (mV/sum*100)+'%';
  $('dan').textContent = state.danMsg;
  const hv=path.homeVector();
  $('homeAng').textContent = deg(hv.ang).toFixed(0)+'°';
  $('homeDist').textContent = hv.dist.toFixed(1);
}

// ============================================================
// Main loop
// ============================================================
let acc=0;
function loop(){
  if(state.playing){ acc+=state.speed; while(acc>=10){ tick(); acc-=10; } }
  render();
  requestAnimationFrame(loop);
}

// ============================================================
// Interaction
// ============================================================
// Neuron graph: click to trace a path (hit uses the real draw size recorded by graph)
cv.graph.addEventListener('click', e=>{
  const r=cv.graph.getBoundingClientRect();
  const id=graph.hit(e.clientX-r.left, e.clientY-r.top);
  if(id){ graph.select(id); updateNeuronPanel(); render(); } // Immediate redraw for feedback
});

// ---------- Neuron details panel ----------
function updateNeuronPanel(){
  const $=id=>document.getElementById(id);
  const info=graph.selectedInfo();
  const empty=$('neuronEmpty'), detail=$('neuronDetail');
  if(!info){ empty.style.display=''; detail.style.display='none'; return; }
  empty.style.display='none'; detail.style.display='';
  $('nnType').textContent = info.cellType || info.id;
  $('nnMod').textContent = info.mod;
  $('nnRoot').textContent = info.rootId ? String(info.rootId) : '(synthetic)';
  $('nnUp').textContent = info.upstream;
  $('nnDown').textContent = info.downstream;
  $('nnPath').textContent = info.pathSize;
  const codex=$('nnCodex');
  if(info.codexUrl){ codex.style.display=''; codex.href=info.codexUrl; }
  else codex.style.display='none';
}

// ---------- Connectome stats card (filled once at startup) ----------
function initConnectomeCard(){
  const $=id=>document.getElementById(id);
  const s=graph.connectomeStats();
  $('cnSource').textContent = s.real ? ('FlyWire v'+(s.version||'783')) : 'Hand-written simplified graph';
  $('cnNodes').textContent = s.nNodes;
  $('cnEdges').textContent = s.nEdges;
  $('cnSign').textContent = s.real ? (`+${s.nPos} / -${s.nNeg}`) : '-';
  // CX real-dynamics status
  if(cxDyn.ok){
    const m=cxDyn.types.length;
    $('cnDyn').textContent = `Real W (${m} neurons, M=W·H)`;
  } else {
    $('cnDyn').textContent = 'Hand-written bump';
  }
  // MB real-memory status
  const mbEl=$('cnMB');
  if(mbEl){
    mbEl.textContent = mbDyn.ok
      ? `Real KC→MBON (${mbDyn.nKC} KC / ${mbDyn.nMBON} MBON)`
      : 'Hand-written memory';
  }
  // PFL3 real-steering status
  const stEl=$('cnSteer');
  if(stEl){
    stEl.textContent = steerDyn.ok
      ? `Real (PFL3 ${steerDyn.nPFL3} left/right populations)`
      : 'Hand-written sin(Δθ)';
  }
  // M5 FB/hΔ vector-planning status
  const fbEl=$('cnFB');
  if(fbEl){
    fbEl.textContent = (steerDyn.ok && steerDyn.hasHD)
      ? `Real hΔ→PFL3 (${steerDyn.nHD} hΔ)`
      : 'Hand-written vector';
  }
  // M4 sky-compass status
  const skyEl=$('cnSky');
  if(skyEl){
    skyEl.textContent = (cxDyn.ok && cxDyn.hasTuBu)
      ? `Real TuBu→ER (${cxDyn.nTuBu} TuBu)`
      : '-';
  }
  // M8 visual-frontend status
  const visEl=$('cnVis');
  if(visEl){
    visEl.textContent = (cxDyn.ok && cxDyn.hasVPN)
      ? `Real VPN→TuBu (${cxDyn.nVPN} VPN)`
      : '-';
  }
  // M9 self-motion PFN status
  const smEl=$('cnSM');
  if(smEl){
    smEl.textContent = selfMotion.ok
      ? `Real PFN→hΔ (${selfMotion.nPFN} PFN / ${selfMotion.nHD} hΔ)`
      : '-';
  }
  // M10 motor-output DNa02 status
  const moEl=$('cnMO');
  if(moEl){
    moEl.textContent = motorOut.ok
      ? `Real DNa02→DN (${motorOut.nDNA} DNa02 / ${motorOut.nDN} DN)`
      : '-';
  }
  // M11 state-modulator status
  const stmEl=$('cnSTM');
  if(stmEl){
    stmEl.textContent = stateMod.ok
      ? `Real APL/ExR/OA (${stateMod.nAPL} APL / ${stateMod.nExR} ExR / ${stateMod.nOA} OA)`
      : '-';
  }
}
// On hover, if pointing at a neuron -> show the pointer cursor
cv.graph.addEventListener('mousemove', e=>{
  const r=cv.graph.getBoundingClientRect();
  const id=graph.hit(e.clientX-r.left, e.clientY-r.top);
  cv.graph.style.cursor = id ? 'pointer' : 'default';
});
// World: click to place a goal
cv.world.addEventListener('click', e=>{
  const r=cv.world.getBoundingClientRect();
  const W=dims.world.w, H=dims.world.h, pad=20, S=world.size;
  const wx = ((e.clientX-r.left-pad)/(W-2*pad)-0.5)*2*S;
  const wy = -((e.clientY-r.top-pad)/(H-2*pad)-0.5)*2*S;
  const type = e.shiftKey?'danger':state.placeMode;
  world.addGoal(clamp(wx,-S,S), clamp(wy,-S,S), type);
});

// Buttons
const btn=(id,fn)=>document.getElementById(id).onclick=fn;
btn('play', e=>{ state.playing=!state.playing;
  e.target.textContent=state.playing?'⏸ Pause':'▶ Play'; e.target.classList.toggle('on',state.playing); });
btn('dark', e=>{ state.dark=!state.dark; e.target.classList.toggle('on',state.dark);
  e.target.textContent=state.dark?'Light':'Darkness'; });
btn('sky', e=>{ state.useSky=!state.useSky; e.target.classList.toggle('on',state.useSky); });
btn('visual', e=>{ state.useVisual=!state.useVisual; e.target.classList.toggle('on',state.useVisual); });
btn('selfmotion', e=>{ state.useSelfMotion=!state.useSelfMotion; e.target.classList.toggle('on',state.useSelfMotion); });
btn('mem', e=>{ state.useMemory=!state.useMemory; e.target.classList.toggle('on',state.useMemory);
  e.target.textContent=state.useMemory?'Memory ON':'Memory OFF'; });
btn('place', e=>{ state.placeMode='food'; e.target.classList.add('on');
  document.getElementById('placeDanger').classList.remove('on'); });
btn('placeDanger', e=>{ state.placeMode='danger'; e.target.classList.add('on');
  document.getElementById('place').classList.remove('on'); });
btn('reset', ()=>{ world.reset(); compass.spontaneous(); path.reset();
  state.step=0; state._lastTheta=undefined; heatmap.history=[];
  graph.selected=null; graph.tracePath.clear(); updateNeuronPanel(); });
document.getElementById('speed').oninput=e=> state.speed=+e.target.value;

// Startup: fill the connectome stats + resize several times to ensure correct sizing after layout completes
initConnectomeCard();
resizeAll();
window.addEventListener('load', resizeAll);
setTimeout(resizeAll, 100);
setTimeout(resizeAll, 500);
requestAnimationFrame(loop);
