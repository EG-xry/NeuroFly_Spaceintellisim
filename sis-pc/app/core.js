// ============================================================
// SpaceIntelliSim v2 · core.js
// Biologically aligned neural module library (corresponding to the CX + MB circuits of FlyWire FAFB v783)
// M1 CompassCore - E-PG ring attractor
// M2 PathIntegrator - P-EN path integration
// M3 LandmarkAnchor - ER visual anchoring
// M5 VectorPlanner - FB/hΔ goal vector + home vector
// M6 SteeringController - PFL3 sin(Δθ) steering
// M7 SpatialMemory - MB: KC sparse coding / DAN dopamine / MBON output
// M9 SelfMotion - PFN population velocity encoding (EPG→PFN→hΔ displacement-integration pathway)
// M10 MotorOutput - DNa02 descending motor output network (PFL3→DNa02→DN downstream propagation)
// M11 StateModulator - APL/ExR/OA neuromodulatory global gain modulation
// ============================================================
'use strict';

const TAU = Math.PI * 2;
const deg = r => (r * 180 / Math.PI % 360 + 360) % 360;
const rad = d => d * Math.PI / 180;
function wrapAngle(a){ while(a> Math.PI) a-=TAU; while(a<-Math.PI) a+=TAU; return a; }
function clamp(v,lo,hi){ return v<lo?lo:v>hi?hi:v; }

// ============================================================
// M1: CompassCore -- E-PG ring attractor
// ============================================================
class CompassCore {
  constructor(n=16){ this.n=n; this.act=new Float32Array(n); this.spontaneous(); }
  spontaneous(){
    const c = Math.floor(Math.random()*this.n);
    for(let i=0;i<this.n;i++){
      const d = Math.min(Math.abs(i-c), this.n-Math.abs(i-c));
      this.act[i] = Math.exp(-(d*d)/4);
    }
  }
  shift(dTheta){
    const off = dTheta / TAU * this.n;
    const tmp = new Float32Array(this.n);
    for(let i=0;i<this.n;i++){
      const src = (i - off + this.n*8) % this.n;
      const lo = Math.floor(src), hi=(lo+1)%this.n, f=src-lo;
      tmp[i] = this.act[lo]*(1-f) + this.act[hi]*f;
    }
    this.act = tmp;
  }
  anchor(targetIdx, gain=0.10){
    for(let i=0;i<this.n;i++){
      const d = Math.min(Math.abs(i-targetIdx), this.n-Math.abs(i-targetIdx));
      this.act[i] += gain*Math.exp(-(d*d)/4);
    }
  }
  normalize(){
    const n=this.n, sm=new Float32Array(n);
    for(let i=0;i<n;i++)
      sm[i]=0.6*this.act[i]+0.2*this.act[(i+1)%n]+0.2*this.act[(i-1+n)%n];
    let mean=0; for(const v of sm) mean+=v; mean/=n;
    let mx=1e-6;
    for(let i=0;i<n;i++){ sm[i]=Math.max(0,sm[i]-0.5*mean); mx=Math.max(mx,sm[i]); }
    for(let i=0;i<n;i++) sm[i]/=mx;
    this.act=sm;
  }
  heading(){
    let x=0,y=0;
    for(let i=0;i<this.n;i++){ const a=i/this.n*TAU; x+=this.act[i]*Math.cos(a); y+=this.act[i]*Math.sin(a); }
    return Math.atan2(y,x);
  }
}

// ============================================================
// M2: PathIntegrator -- P-EN path integration + home vector
// ============================================================
class PathIntegrator {
  constructor(){ this.home = {x:0,y:0}; this.activity=0; }
  // Accumulate displacement into the home vector (relative to the start point)
  integrate(dx, dy){
    this.home.x += dx; this.home.y += dy;
    this.activity = Math.min(1, Math.hypot(dx,dy)*40);
  }
  // Home vector (direction and distance pointing back to the start point)
  homeVector(){
    const ang = Math.atan2(-this.home.y, -this.home.x);
    const dist = Math.hypot(this.home.x, this.home.y);
    return { ang, dist };
  }
  reset(){ this.home={x:0,y:0}; }
}

// ============================================================
// M5: VectorPlanner -- FB/hΔ goal vector (multi-goal value weighting)
// ============================================================
class VectorPlanner {
  // goals: [{ang, dist, value}] -> weighted combination into a single goal direction
  plan(goals){
    let vx=0, vy=0;
    for(const g of goals){
      const w = g.value;
      vx += w*Math.cos(g.ang);
      vy += w*Math.sin(g.ang);
    }
    this.activity = Math.min(1, Math.hypot(vx,vy));
    return Math.atan2(vy, vx);
  }
}

// ============================================================
// M6: SteeringController -- PFL3 sin(Δθ)
// ============================================================
function steer(heading, target){
  const d = wrapAngle(target - heading); // Δθ
  const delta = 0.3; // Left/right population phase offset
  const left = Math.sin(d + delta); // PFL3 left population
  const right = Math.sin(d - delta); // PFL3 right population
  // Net steering command ∝ sin(Δθ): Δθ>0 (goal on the counterclockwise side) -> positive turn
  // Implemented via the left/right population mean: (left+right)/2 = sin(d)cos(δ) ∝ sin(Δθ)
  const cmd = (left + right) / 2 / Math.cos(delta);
  return { cmd, left, right, dtheta:d };
}

// ============================================================
// M7: SpatialMemory -- MB: KC sparse coding / DAN dopamine / MBON output
// Encodes spatial position as a sparse KC fingerprint; on reward/punishment, DAN changes KC->MBON weights (LTD)
// ============================================================
class SpatialMemory {
  constructor(nKC=64, gridN=8){
    this.nKC = nKC; this.gridN = gridN;
    // KC->MBON weights (two MBONs: approach / avoidance), initially neutral
    this.wApproach = new Float32Array(nKC).fill(0.5);
    this.wAvoid = new Float32Array(nKC).fill(0.5);
    this.kc = new Float32Array(nKC); // Current KC activation
    this.danApproach = 0; this.danAvoid = 0;
    this.mbonApproach = 0; this.mbonAvoid = 0;
  }
  // Position -> sparse KC encoding (hash-like; each position activates a small handful of KCs)
  encode(px, py, worldSize){
    this.kc.fill(0);
    const gx = clamp(Math.floor((px/worldSize+0.5)*this.gridN),0,this.gridN-1);
    const gy = clamp(Math.floor((py/worldSize+0.5)*this.gridN),0,this.gridN-1);
    const cell = gy*this.gridN + gx;
    // Each cell deterministically activates ~5 KCs (sparse)
    let seed = cell*2654435761 >>> 0;
    const k = 5;
    for(let i=0;i<k;i++){
      seed = (seed*1103515245 + 12345) >>> 0;
      this.kc[seed % this.nKC] = 1;
    }
    return cell;
  }
  // DAN write: reward -> strengthen approach, weaken avoid; punishment does the reverse (LTD/LTP)
  write(reward){
    if(reward === 0) { this.danApproach=0; this.danAvoid=0; return; }
    const lr = 0.3;
    if(reward > 0){
      this.danApproach = 1; this.danAvoid = 0;
      for(let i=0;i<this.nKC;i++) if(this.kc[i]>0){
        this.wApproach[i] = clamp(this.wApproach[i] + lr, 0, 1); // Strengthen approach
        this.wAvoid[i] = clamp(this.wAvoid[i] - lr, 0, 1); // LTD weakens avoidance
      }
    } else {
      this.danAvoid = 1; this.danApproach = 0;
      for(let i=0;i<this.nKC;i++) if(this.kc[i]>0){
        this.wAvoid[i] = clamp(this.wAvoid[i] + lr, 0, 1);
        this.wApproach[i] = clamp(this.wApproach[i] - lr, 0, 1);
      }
    }
  }
  // Retrieval: KC pattern -> MBON output (approach/avoidance valuation)
  read(){
    let a=0, v=0, k=0;
    for(let i=0;i<this.nKC;i++) if(this.kc[i]>0){ a+=this.wApproach[i]; v+=this.wAvoid[i]; k++; }
    if(k>0){ a/=k; v/=k; }
    this.mbonApproach = a; this.mbonAvoid = v;
    return { approach:a, avoid:v, valence:a-v }; // valence>0 approach, <0 avoidance
  }
  kcSparsity(){ let c=0; for(const v of this.kc) if(v>0)c++; return c/this.nKC; }
}

// ============================================================
// ConnectomeDynamics -- ring attractor driven by the real v783 CX circuit
// Uses the real signed weight matrix W (EPG/PEN/PEG/Δ7, 153 neurons / 2545 edges) to perform
// firing-rate message passing r ← φ(W·r + bias), so the bump self-organizes from the **real connectivity**
// rather than a hand-written Gaussian. Δ7 inhibition (GluClα) provides the global inhibition the ring attractor requires.
//
// Data comes from scripts/export_cx_dynamics.py → window.CX_DYNAMICS
// Paper alignment: M = Σ W[v,u]·H[u] (FlyGM message passing); activation intensity normalized per Appendix E.
// ============================================================
class ConnectomeDynamics {
  constructor(data, vf){
    this.ok = !!(data && data.edges && data.n);
    if(!this.ok) return;
    this._vf = vf || null; // Visual frontend data (M8), wired up later after TuBu is loaded
    this.n = data.n;
    this.types = data.types;
    this.phase = data.phase;
    this.groups = data.groups;
    // Adjacency (CSR-ish): aggregated by dst (M[v] = Σ W[v,u] r[u])
    this.inEdges = Array.from({length:this.n}, ()=>[]); // dst -> [[src,w]...]
    let wmax=0;
    for(const [s,d,w] of data.edges){ this.inEdges[d].push([s,w]); wmax=Math.max(wmax,Math.abs(w)); }
    this.wscale = wmax>0 ? 1/wmax : 1; // Normalize the weight magnitude to stabilize the dynamics
    this.r = new Float32Array(this.n); // Firing-rate state
    this.idxEPG = data.groups['EPG']||[];
    this.idxPEN = data.groups['PEN']||[];
    // ER visual anchoring layer (real ER→EPG inhibition, 278 ER / 3140 edges)
    this.hasER = !!(data.er2epg && data.nER);
    if(this.hasER){
      this.nER = data.nER; this.erPhase = data.erPhase;
      this.erAct = new Float32Array(this.nER);
      // ER→EPG inhibitory edges aggregated by EPG (local cx index): epgLocal -> [[erIdx, w(<0)]...]
      this.er2epg = Array.from({length:this.n}, ()=>[]);
      let ewmax=1e-6;
      for(const [er,epg,w] of data.er2epg){ this.er2epg[epg].push([er,w]); ewmax=Math.max(ewmax,Math.abs(w)); }
      this.erScale = 1/ewmax;
    }
    // M4 SkyCompass sky compass layer (TuBu polarized light → ER excitation, 150 TuBu / 333 edges)
    this.hasTuBu = !!(data.tubu2er && data.nTuBu);
    if(this.hasTuBu){
      this.nTuBu=data.nTuBu; this.tubuPhase=data.tubuPhase;
      this.tubuAct=new Float32Array(this.nTuBu);
      // TuBu→ER excitatory edges aggregated by ER (local): erLocal -> [[tubuIdx, w>0]...]
      this.tubu2er=Array.from({length:this.hasER?this.nER:0}, ()=>[]);
      let twmax=1e-6;
      for(const [tb,er,w] of data.tubu2er){ if(this.tubu2er[er]) this.tubu2er[er].push([tb,w]); twmax=Math.max(twmax,Math.abs(w)); }
      this.tubuScale=1/twmax;
    }
    // M8 visual frontend layer (real VPN→TuBu, visual azimuth features → sky compass)
    const vfd=this._vf;
    this.hasVPN = !!(vfd && vfd.vpn2tubu && vfd.nVPN && this.hasTuBu);
    if(this.hasVPN){
      this.nVPN=vfd.nVPN; this.vpnPhase=vfd.vpnPhase;
      this.vpnAct=new Float32Array(this.nVPN);
      // VPN→TuBu incoming edges aggregated by TuBu: tubuIdx -> [[vpnIdx, w]...]
      this.vpn2tubu=Array.from({length:this.nTuBu}, ()=>[]);
      let vwmax=1e-6;
      for(const [vp,tb,w] of vfd.vpn2tubu){ if(this.vpn2tubu[tb]) this.vpn2tubu[tb].push([vp,w]); vwmax=Math.max(vwmax,Math.abs(w)); }
      this.vpnScale=1/vwmax;
      // M8 coverage-reliability weights: TuBu in poorly covered azimuths is discounted (so as not to amplify noise)
      // tubuCoverage[i] ∈ [0,1]: 1 = densest azimuth, 0 = no coverage; real field-of-view limit
      this.tubuCoverage = vfd.tubuCoverage
        ? new Float32Array(vfd.tubuCoverage)
        : new Float32Array(this.nTuBu).fill(1);
      // Strongly-tuned VPN mask: VPNs with circVar<0.3 get weight ×2 (enhances azimuth selectivity)
      this.vpnSelWeight = vfd.vpnCircVar
        ? Float32Array.from(vfd.vpnCircVar, cv => cv<0.3 ? 2.0 : 0.5)
        : new Float32Array(this.nVPN).fill(1);
    }
    // Pre-store EPG phases for heading decoding
    this.seed();
  }
  // Initialization: seed a random starting bump
  seed(){
    if(!this.ok) return;
    const c = Math.random()*TAU;
    for(let i=0;i<this.n;i++){
      const d = Math.abs(wrapAngle(this.phase[i]-c));
      this.r[i] = Math.exp(-(d*d)/0.5) * (this.types[i]==='D7'?0.2:1);
    }
  }
  // One dynamics step: M=W·r, plus PEN angular-velocity bias, φ=ReLU+saturation, global normalization
  // angVel: self-motion angular velocity (rad/step), positive = counterclockwise.
  // anchorIdx16/gain: optional ER visual anchoring (maps the 16-bin compass index back to a phase injection)
  step(angVel=0, anchor=null){
    if(!this.ok) return;
    const n=this.n, M=new Float32Array(n);
    // Global inhibition level: mean activity of the Δ7 population (the ring attractor's global inhibition term, implementing winner-take-all)
    let d7=0, nd7=0;
    for(let v=0;v<n;v++) if(this.types[v]==='D7'){ d7+=this.r[v]; nd7++; }
    const inhib = nd7>0 ? d7/nd7 : 0;
    // 1) Real message passing M[v] = Σ W[v,u]·r[u] (W includes Δ7 inhibitory negative weights)
    for(let v=0;v<n;v++){
      let s=0; const inc=this.inEdges[v];
      for(let k=0;k<inc.length;k++) s += inc[k][1]*this.wscale*this.r[inc[k][0]];
      M[v]=s;
    }
    // 2) PEN angular-velocity bias: angular velocity drives the bump to rotate along phase (P-EN path integration)
    const decoded = this.heading();
    for(const k of this.idxPEN){
      const rel = wrapAngle(this.phase[k]-decoded);
      M[k] += angVel * 8.0 * Math.sin(rel);
    }
    // 3) ER visual anchoring: real ER→EPG inhibition (278 ER GABA, 3140 inhibitory edges)
    // A visual landmark at azimuth θ → ERs whose receptive fields are far from θ become active (signaling "no landmark here") → via real inhibitory weights
    // they inhibit the corresponding EPGs → EPGs at azimuth θ are least inhibited → the bump anchors to θ.
    if(anchor && this.hasER){
      const theta = (anchor.theta!=null) ? anchor.theta : anchor.idx/16*TAU;
      const gain = (anchor.gain!=null) ? anchor.gain : 1.0;
      // M8 VPN population-vector encoding (independent subroutine; compute thetaVPN first for later use)
      let thetaVPN=null;
      if(anchor.visual!=null && this.hasVPN){
        const vphi=anchor.visual;
        const c4=(d)=>{ const c=0.5*(1+Math.cos(wrapAngle(d))); return c*c*c*c; };
        let sx=0,sy=0,sw=0;
        for(let v=0;v<this.nVPN;v++){
          const a=c4(this.vpnPhase[v]-vphi)*this.vpnSelWeight[v];
          this.vpnAct[v]=a;
          sx+=a*Math.cos(this.vpnPhase[v]); sy+=a*Math.sin(this.vpnPhase[v]); sw+=a;
        }
        if(sw>1e-3){
          const conf=Math.sqrt((sx/sw)**2+(sy/sw)**2);
          if(conf>0.05) thetaVPN={theta:Math.atan2(sy/sw,sx/sw), conf};
        }
      }
      // ER activity source (priority: sky+VPN > sky > VPN > theta):
      if(anchor.sky!=null && this.hasTuBu){
        // M4 sky compass: polarized-light azimuth ψ → activate TuBu → real TuBu→ER excitation → ER activity
        const psi = anchor.sky;
        for(let t=0;t<this.nTuBu;t++)
          this.tubuAct[t] = 0.5*(1 + Math.cos(wrapAngle(this.tubuPhase[t]-psi)));
        // VPN→TuBu additional drive (combined via max)
        if(thetaVPN && anchor.visual!=null){
          for(let t=0;t<this.nTuBu;t++){
            const inc=this.vpn2tubu[t]; let s=0;
            for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.vpnScale*this.vpnAct[inc[j][0]];
            this.tubuAct[t]=Math.max(this.tubuAct[t], s);
          }
        }
        for(let k=0;k<this.nER;k++){
          const inc=this.tubu2er[k]; let s=0;
          for(let j=0;j<inc.length;j++) s += inc[j][1]*this.tubuScale*this.tubuAct[inc[j][0]];
          const base = 0.5*(1 - Math.cos(wrapAngle(this.erPhase[k]-psi)));
          this.erAct[k] = Math.max(base, s);
        }
      } else if(thetaVPN){
        // M8 visual-only: the VPN population vector θ_vpn directly drives ER anchoring
        // Real pathway: VPN→TuBu→ER→EPG; the population vector compensates for TuBu sparsity loss
        const vg=(anchor.vgain!=null?anchor.vgain:1.0)*thetaVPN.conf;
        for(let k=0;k<this.nER;k++){
          const d=0.5*(1-Math.cos(wrapAngle(this.erPhase[k]-thetaVPN.theta)));
          this.erAct[k]=d*vg;
        }
        // Note: ER inhibitory anchoring has limited robustness against the π fixed point; visual-only also adds a direct positive EPG injection
        // (VPN also has a small direct →EPG pathway: 22 synapses whole-brain; here we model its functional contribution)
        for(const k of this.idxEPG){
          const rel=wrapAngle(this.phase[k]-thetaVPN.theta);
          M[k] += vg * 0.3 * Math.exp(-(rel*rel)/0.3);
        }
      } else {
        // M3 visual landmark: ERs whose receptive fields are far from the landmark become active
        for(let k=0;k<this.nER;k++)
          this.erAct[k] = 0.5*(1 - Math.cos(wrapAngle(this.erPhase[k]-theta)));
      }
      // Real ER→EPG inhibitory injection (w<0)
      for(const k of this.idxEPG){
        const inc=this.er2epg[k]; let s=0;
        for(let j=0;j<inc.length;j++) s += inc[j][1]*this.erScale*this.erAct[inc[j][0]];
        M[k] += gain * s; // s<0: inhibition
      }
    } else if(anchor){
      // Fallback: when there is no ER layer, use a simplified injection (for compatibility)
      const ang = (anchor.theta!=null) ? anchor.theta : anchor.idx/16*TAU;
      for(const k of this.idxEPG){
        const rel=Math.abs(wrapAngle(this.phase[k]-ang));
        M[k] += (anchor.gain||0.6) * Math.exp(-(rel*rel)/0.4);
      }
    }
    // 4) Ring-attractor activation: subtract global inhibition → ReLU → exponential gain amplifies competition (winner-take-all)
    // g(x) = (max(0, x - β·inhib))^p ; β = global inhibition strength, p>1 produces a sharp single peak
    const beta=2.2, p=2.0;
    let tot=0;
    for(let v=0;v<n;v++){
      const x = Math.max(0, M[v] + 0.25 - beta*inhib); // +0.25 baseline drive
      const y = Math.pow(x, p);
      M[v]=y; tot+=y;
    }
    // 5) Normalize to a fixed total activity (prevents blow-up / die-out)
    if(tot>1e-6){ const g=(n*0.10)/tot; for(let v=0;v<n;v++) M[v]*=g; }
    // 6) Membrane time-constant smoothing
    for(let v=0;v<n;v++) this.r[v] = 0.35*this.r[v] + 0.65*Math.min(M[v],1.5);
  }
  // Decode heading from the EPG population (firing-rate-weighted vector sum of phases)
  heading(){
    if(!this.ok) return 0;
    let x=0,y=0;
    for(const k of this.idxEPG){ x+=this.r[k]*Math.cos(this.phase[k]); y+=this.r[k]*Math.sin(this.phase[k]); }
    return Math.atan2(y,x);
  }
  // bump coherence (unimodality: vector-sum magnitude / total activity) ∈ [0,1]
  coherence(){
    if(!this.ok) return 0;
    let x=0,y=0,s=0;
    for(const k of this.idxEPG){ x+=this.r[k]*Math.cos(this.phase[k]); y+=this.r[k]*Math.sin(this.phase[k]); s+=this.r[k]; }
    return s>1e-6 ? Math.hypot(x,y)/s : 0;
  }
  // Project onto a 16-bin compass (so viz can reuse the existing bump-ring rendering)
  toCompass16(){
    const out=new Float32Array(16);
    if(!this.ok) return out;
    for(const k of this.idxEPG){
      const bin=((Math.round(this.phase[k]/TAU*16)%16)+16)%16;
      out[bin]+=this.r[k];
    }
    let mx=1e-6; for(const v of out) mx=Math.max(mx,v);
    for(let i=0;i<16;i++) out[i]/=mx;
    return out;
  }
  // Appendix E activation intensity: clip(5-95%) + min-max normalization on a set of firing rates → [0,1]
  static activationIntensity(values){
    const a=Array.from(values).slice().sort((p,q)=>p-q);
    if(a.length===0) return [];
    const q=(p)=>a[clamp(Math.floor(p*(a.length-1)),0,a.length-1)];
    const lo=q(0.05), hi=q(0.95), rng=(hi-lo)||1;
    return Array.from(values, v=> clamp((v-lo)/rng,0,1));
  }
}

// ============================================================
// ConnectomeMemory -- real v783 MB mushroom-body spatial memory
// Uses the real KC→MBON connection matrix (120 sampled KC / 96 MBON / 490 real synapses) to perform
// "sparse position encoding → real-weight readout of approach/avoidance value → DAN dopamine modulation of plasticity".
// MBON polarity follows the neurotransmitter dichotomy: inhibitory (GABA/GLUT) = approach channel, excitatory (ACH) = avoidance channel.
// Data comes from scripts/export_mb_dynamics.py → window.MB_DYNAMICS
// ============================================================
class ConnectomeMemory {
  constructor(data){
    this.ok = !!(data && data.kc2mbon && data.nKC);
    if(!this.ok) return;
    this.nKC = data.nKC; this.nMBON = data.nMBON;
    this.channel = data.mbonChannel; // Each MBON: +1 approach / -1 avoidance
    // KC→MBON real synapses: incoming edges aggregated by MBON [[kc,w]...], plus a plasticity gain plast[kc][mbon]
    this.inKC = Array.from({length:this.nMBON}, ()=>[]);
    let wmax=1e-6;
    for(const [kc,mb,w] of data.kc2mbon){ this.inKC[mb].push([kc,w]); wmax=Math.max(wmax,Math.abs(w)); }
    this.wscale = 1/wmax;
    // Synaptic plasticity weights (DAN learning changes KC→MBON gain; initially 1.0)
    this.plast = {};
    for(const [kc,mb,w] of data.kc2mbon) this.plast[kc+'_'+mb]=1.0;
    this.kc = new Float32Array(this.nKC); // Current sparse KC activation
    this.mbon = new Float32Array(this.nMBON); // Current MBON output
    this.danApproach=0; this.danAvoid=0;
    this.mbonApproach=0; this.mbonAvoid=0;
    this._lastCell=-1;
  }
  // Position → sparse KC encoding (hash-like; each position lights up a small handful of real KCs)
  encode(px,py,worldSize,gridN=8){
    if(!this.ok) return -1;
    this.kc.fill(0);
    const gx=clamp(Math.floor((px/worldSize+0.5)*gridN),0,gridN-1);
    const gy=clamp(Math.floor((py/worldSize+0.5)*gridN),0,gridN-1);
    const cell=gy*gridN+gx;
    let seed=(cell*2654435761)>>>0;
    const k=Math.max(3, Math.round(this.nKC*0.05)); // ~5% sparse
    for(let i=0;i<k;i++){ seed=(seed*1103515245+12345)>>>0; this.kc[seed%this.nKC]=1; }
    this._lastCell=cell;
    return cell;
  }
  // Real readout: MBON[m] = Σ plast·W[m,kc]·KC[kc]; aggregated by polarity into approach/avoidance
  read(){
    if(!this.ok) return {approach:0,avoid:0,valence:0};
    let a=0,v=0,na=0,nv=0;
    for(let m=0;m<this.nMBON;m++){
      let s=0; const inc=this.inKC[m];
      for(let j=0;j<inc.length;j++){
        const kc=inc[j][0], w=inc[j][1];
        s += this.plast[kc+'_'+m]*w*this.wscale*this.kc[kc];
      }
      s=Math.max(0,s); this.mbon[m]=s;
      if(this.channel[m]>0){ a+=s; na++; } else { v+=s; nv++; }
    }
    if(na>0)a/=na; if(nv>0)v/=nv;
    this.mbonApproach=a; this.mbonAvoid=v;
    return {approach:a, avoid:v, valence:a-v};
  }
  // DAN dopamine write: reward → strengthen synapses from currently active KCs to approach MBONs (weaken avoidance); punishment does the reverse (LTD/LTP)
  write(reward){
    if(!this.ok || reward===0){ this.danApproach=0; this.danAvoid=0; return; }
    const lr=0.25;
    this.danApproach = reward>0?1:0; this.danAvoid = reward<0?1:0;
    for(let m=0;m<this.nMBON;m++){
      const wantApproach = (this.channel[m]>0);
      const inc=this.inKC[m];
      for(let j=0;j<inc.length;j++){
        const kc=inc[j][0]; if(this.kc[kc]<=0) continue;
        const key=kc+'_'+m;
        // Reward → strengthen the approach channel, weaken the avoidance channel; punishment does the opposite
        const dir = (reward>0) === wantApproach ? +1 : -1;
        this.plast[key] = clamp(this.plast[key] + dir*lr, 0.1, 3.0);
      }
    }
  }
  kcSparsity(){ let c=0; for(const v of this.kc) if(v>0)c++; return c/this.nKC; }
}

// ============================================================
// ConnectomeSteering -- real v783 PFL3 steering circuit
// Uses the real PFL3 left/right populations (12 each, phase offset ±δ) + real PFL3→DNa02 weights
// to implement biologically aligned sin(Δθ) steering: compare current heading with the goal vector → left-right population activity difference → DNa02 net turning.
// Data comes from scripts/export_steering_dynamics.py → window.STEERING_DYNAMICS
// ============================================================
class ConnectomeSteering {
  constructor(data){
    this.ok = !!(data && data.pfl3_to_dna && data.nPFL3);
    if(!this.ok) return;
    this.nPFL3=data.nPFL3; this.phase=data.phase; this.side=data.side;
    this.delta=(data.meta&&data.meta.delta)||0.4;
    // PFL3→DNa02 weights: aggregated by side into the left/right DNa02 channels
    this.toDna=data.pfl3_to_dna; // [[pfl3, dnaLocal, w]...]
    let wmax=1e-6; for(const e of this.toDna) wmax=Math.max(wmax,Math.abs(e[2]));
    this.wscale=1/wmax;
    this.pfl3=new Float32Array(this.nPFL3); // PFL3 population activity
    this.lastCmd=0; this.left=0; this.right=0;
    // M5 FB/hΔ vector-planning layer (real hΔ→PFL3 carrying the goal vector)
    this.hasHD = !!(data.hd_to_pfl3 && data.nHD);
    if(this.hasHD){
      this.nHD=data.nHD; this.hdPhase=data.hdPhase;
      this.hdAct=new Float32Array(this.nHD);
      // hΔ→PFL3 incoming edges aggregated by PFL3: pfl3Idx -> [[hdIdx, w]...]
      this.hd2pfl3=Array.from({length:this.nPFL3}, ()=>[]);
      let hwmax=1e-6;
      for(const [hd,p3,w] of data.hd_to_pfl3){ this.hd2pfl3[p3].push([hd,w]); hwmax=Math.max(hwmax,Math.abs(w)); }
      this.hdScale=1/hwmax;
    }
  }
  // M5 real vector planning: goal direction → activate hΔ with phase ≈ target → real hΔ→PFL3 → goal input to each PFL3
  // Returns the real hΔ goal drive received by each PFL3 (for compute, and for comparing/fusing with the analytic left-right difference)
  hdTargetDrive(target){
    if(!this.hasHD) return null;
    // hΔ activity: alignment of preferred direction with the goal vector
    for(let k=0;k<this.nHD;k++) this.hdAct[k]=Math.max(0,Math.cos(wrapAngle(this.hdPhase[k]-target)));
    // Real hΔ→PFL3 weighting → goal input to each PFL3
    const drive=new Float32Array(this.nPFL3);
    for(let p=0;p<this.nPFL3;p++){
      const inc=this.hd2pfl3[p]; let s=0;
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.hdScale*this.hdAct[inc[j][0]];
      drive[p]=s;
    }
    return drive;
  }
  // M5 real vector decoding: goal direction → real hΔ→PFL3 drive → decode back to a direction via the PFL3 phase vector sum.
  // Measures how well the "goal vector encoded by the real hΔ population" matches the ideal goal (M5 biological-alignment validation).
  decodeHDTarget(target){
    if(!this.hasHD) return {dir:target, strength:0};
    const drive=this.hdTargetDrive(target);
    let x=0,y=0,s=0;
    for(let p=0;p<this.nPFL3;p++){
      x+=drive[p]*Math.cos(this.phase[p]); y+=drive[p]*Math.sin(this.phase[p]); s+=drive[p];
    }
    return { dir:Math.atan2(y,x), strength: s>1e-6?Math.hypot(x,y)/s:0 };
  }
  // Compute steering: heading = current heading (E-PG), target = goal vector direction (FB)
  // Each PFL3 receives a heading input of cos(phase - heading) and compares it with the goal;
  // the left/right (side±) population activity difference, via real PFL3→DNa02 weights → net turning ∝ sin(Δθ).
  compute(heading, target){
    if(!this.ok) return {cmd:0,left:0,right:0,dtheta:0};
    const dth=wrapAngle(target-heading); // Δθ: the angle that needs to be turned through
    // PFL3 left/right population mechanism: due to the PB anatomical offset, the right population responds to cos(Δθ-δ) and the left to cos(Δθ+δ).
    // A single PFL3's activity = max(0, cos(Δθ ∓ δ)); neurons in the same population are weighted onto DNa02 by real weights.
    // The right population responds to cos(Δθ-δ), the left to cos(Δθ+δ); a baseline bias keeps population activity positive (firing rate),
    // but the **difference** keeps its full sign → cmd ∝ sin(Δθ) holds across the entire [-π,π] (so it keeps turning even at large angles).
    let R=0,L=0,nR=0,nL=0;
    for(let k=0;k<this.nPFL3;k++){
      const off = this.side[k]>0 ? -this.delta : +this.delta;
      const act = 0.5 + 0.5*Math.cos(dth + off); // [0,1] firing rate (not clipped, preserving sign information)
      this.pfl3[k]=act;
      if(this.side[k]>0){ R+=act; nR++; } else { L+=act; nL++; }
    }
    if(nR>0)R/=nR; if(nL>0)L/=nL;
    // Left-right population difference weighted by the real PFL3→DNa02 weights
    let cmdR=0,cmdL=0,wR=0,wL=0;
    for(const [p,_d,w] of this.toDna){
      const aw=this.wscale*Math.abs(w)*this.pfl3[p];
      if(this.side[p]>0){ cmdR+=aw; wR+=this.wscale*Math.abs(w); }
      else { cmdL+=aw; wL+=this.wscale*Math.abs(w); }
    }
    if(wR>1e-6)cmdR/=wR; if(wL>1e-6)cmdL/=wL;
    // Net turning ∝ right - left = 0.5[cos(Δθ-δ)-cos(Δθ+δ)] = sin(Δθ)·sin(δ) ∝ sin(Δθ)
    let cmd = (cmdR - cmdL) / (Math.sin(this.delta) || 1);
    cmd = clamp(cmd, -1, 1);
    this.left=L; this.right=R; this.lastCmd=cmd;
    return {cmd, left:L, right:R, dtheta:dth};
  }
}

// ============================================================
// ConnectomeSelfMotion -- M9 real v783 PFN self-motion velocity encoding
// PFN (protocerebral bridge - fan-shaped body - noduli) neurons encode **self-motion velocity** as a "heading × speed" product representation,
// injecting the displacement signal into FB vector planning via real PFN→hΔ synapses, completing **real path integration**:
//
// Movement velocity (vx,vy) + current heading
// ↓ EPG tuning phase (real EPG→PFN, 162 edges)
// PFN population activity (437 PFN, split left/right)
// ↓ real PFN→hΔ (710 edges)
// hΔ velocity drive (190 hΔ) → FB displacement integration → vector planning (M5)
//
// Mechanism: each PFN's receptive-field phase = the weighted circular mean of its upstream EPG phases
// (inferred from the real EPG→PFN connectivity); the velocity vector is projected into the PFN receptive-field coordinate frame,
// implementing "velocity encoding in the current heading reference frame" (the basis of biological path integration).
//
// Data comes from scripts/export_self_motion.py → window.SELF_MOTION
// ============================================================
class ConnectomeSelfMotion {
  constructor(data){
    this.ok = !!(data && data.pfn2hd && data.nPFN);
    if(!this.ok) return;
    this.nPFN = data.nPFN;
    this.pfnPhase = data.pfnPhase; // Each PFN's heading-tuning phase (rad)
    this.pfnSide = data.pfnSide; // +1 = right / -1 = left
    this.nHD = data.nHD_targets;
    this.pfnAct = new Float32Array(this.nPFN); // Current PFN activation
    this.hdVelDrive= new Float32Array(this.nHD); // PFN velocity drive received by each hΔ
    // PFN→hΔ incoming edges aggregated by hΔ: hdIdx -> [[pfnIdx, w]...]
    this.pfn2hd = Array.from({length:this.nHD}, ()=>[]);
    let wmax=1e-6;
    for(const [pf,hd,w] of data.pfn2hd){
      if(this.pfn2hd[hd]) this.pfn2hd[hd].push([pf,w]);
      wmax=Math.max(wmax,Math.abs(w));
    }
    this.wscale = 1/wmax;
    // Count left/right PFNs
    this.idxRight=[]; this.idxLeft=[];
    for(let k=0;k<this.nPFN;k++){
      (this.pfnSide[k]>0 ? this.idxRight : this.idxLeft).push(k);
    }
    // Velocity state
    this.speed=0; this.velDir=0; // Current speed magnitude and direction
    this.pfnRightMean=0; this.pfnLeftMean=0;
    this.hdDriveMax=0;
  }

  // Encode self-motion velocity: heading = current heading (rad), vx/vy = displacement vector (single-step displacement)
  // gain: PFN activity gain (controls the hΔ injection strength)
  encode(heading, vx, vy, gain=1.0){
    if(!this.ok) return;
    const speed = Math.hypot(vx, vy);
    this.speed = speed;
    this.velDir = Math.atan2(vy, vx);
    const speedScale = Math.min(1, speed * 20); // Normalized speed magnitude

    // Each PFN's activity = cos⁴(phase - velDir) × speedScale × gain
    // cos⁴ sharpening: only PFNs whose tuning aligns with the velocity direction are strongly activated (directional selectivity)
    // Side bias: right PFNs are slightly more biased toward the clockwise direction; left PFNs vice versa
    const c4=(d)=>{ const c=0.5*(1+Math.cos(wrapAngle(d))); return c*c*c*c; };
    let sR=0,sL=0,nR=0,nL=0;
    for(let k=0;k<this.nPFN;k++){
      // Side phase offset: right PFNs encode the +δ direction component; left PFNs encode -δ (simulating PFN asymmetry for left/right motion)
      const sideOff = this.pfnSide[k] * 0.2;
      const a = c4(this.pfnPhase[k] - this.velDir - sideOff) * speedScale * gain;
      this.pfnAct[k] = a;
      if(this.pfnSide[k]>0){ sR+=a; nR++; } else { sL+=a; nL++; }
    }
    this.pfnRightMean = nR>0?sR/nR:0;
    this.pfnLeftMean = nL>0?sL/nL:0;

    // PFN→hΔ velocity drive (weighted by real synaptic weights)
    let hdmax=0;
    for(let h=0;h<this.nHD;h++){
      const inc=this.pfn2hd[h]; let s=0;
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.wscale*this.pfnAct[inc[j][0]];
      this.hdVelDrive[h]=Math.max(0,s);
      hdmax=Math.max(hdmax,this.hdVelDrive[h]);
    }
    this.hdDriveMax=hdmax;
  }

  // Decode an equivalent angular velocity from the PFN left/right activity difference (for validation: right>left → clockwise, left>right → counterclockwise)
  // In reality PFNs mainly encode linear velocity; this is an approximate angular-velocity sign indicator
  decodedAngVelSign(){
    if(!this.ok) return 0;
    return this.pfnRightMean - this.pfnLeftMean; // >0 right (clockwise), <0 left (counterclockwise)
  }

  // Direction vector of the hΔ velocity drive (M9's contribution to FB vector planning)
  // Returns: { dir: rad, strength: [0,1] }
  hdVelVector(){
    if(!this.ok||this.hdDriveMax<1e-4) return {dir:0,strength:0};
    // The hΔ phases are needed: injected externally (ConnectomeSteering holds hdPhase)
    // Here we return the raw drive vector, to be decoded by app.js together with steerDyn.hdPhase
    return {strength: this.hdDriveMax};
  }
}

// ============================================================
// ConnectomeMotorOutput -- M10 real v783 DNa02 descending motor output network
// The PFL3 steering command passes through DNa02 (one each on left/right) and then spreads to the downstream DN* premotor network,
// completing the final, real step of the "compass → steering → descending motor command" pathway:
//
// PFL3 left-right population activity difference (ConnectomeSteering.lastCmd)
// ↓ PFL3→DNa02 (already handled in steering_dynamics)
// DNa02 left/right (2 of them, the left/right channels of the net steering command)
// ↓ DNa02→DN* real synapses (30 edges)
// Downstream DN premotor network (16 subtypes: DNa06/DNg04/DNge026/DNge033/DNa16/DNb02...)
// ↓ (further → motor neurons, not expanded at this layer)
// Motor execution
//
// Biological meaning:
// DNa02 right active → clockwise steering command;
// DNa02 left active → counterclockwise steering command.
// Net turning cmd = right - left; each DNa02 then distributes via real synaptic weights to specific premotor DNs.
//
// Data comes from scripts/export_motor_output.py → window.MOTOR_OUTPUT
// ============================================================
class ConnectomeMotorOutput {
  constructor(data){
    this.ok = !!(data && data.dna2dn && data.nDNA);
    if(!this.ok) return;
    this.nDNA = data.nDNA;
    this.dnaSide = data.dnaSide; // +1=right / -1=left
    this.dnaAct = new Float32Array(this.nDNA); // DNa02 left/right channel activity
    this.nDN = data.nDN;
    this.dnTypes = data.dnTypes; // cell_type of each downstream DN
    this.dnAct = new Float32Array(this.nDN); // Downstream DN activation
    // DNa02→downstream-DN incoming edges aggregated by DN: dnIdx -> [[dnaLocal, w]...]
    this.dna2dn = Array.from({length:this.nDN}, ()=>[]);
    let wmax=1e-6;
    for(const [da,dn,w] of data.dna2dn){
      this.dna2dn[dn].push([da,w]);
      wmax=Math.max(wmax,Math.abs(w));
    }
    this.wscale=1/wmax;
    this.idxRight=[]; this.idxLeft=[];
    for(let k=0;k<this.nDNA;k++){
      (this.dnaSide[k]>0 ? this.idxRight : this.idxLeft).push(k);
    }
    this.cmdRight=0; this.cmdLeft=0; this.netCmd=0;
    this.dnMax=0; this.dnMean=0;
  }

  // Input net steering command cmd ∈ [-1,+1] (from ConnectomeSteering or steer)
  // Positive cmd = counterclockwise (turn left) → left DNa02 strong; negative cmd = clockwise (turn right) → right DNa02 strong
  // (Biological convention: DNa02 right drives right-side premotor DNs → clockwise; left drives left-side → counterclockwise)
  drive(cmd){
    if(!this.ok) return;
    this.netCmd = cmd;
    // DNa02 activity: one side saturates while the other is suppressed (half-wave rectification)
    const absC = Math.abs(cmd);
    for(let k=0;k<this.nDNA;k++){
      // cmd>0 (counterclockwise) → left DNa02 active; cmd<0 (clockwise) → right DNa02 active
      const aligned = (cmd > 0) === (this.dnaSide[k] < 0);
      this.dnaAct[k] = aligned ? absC : Math.max(0, absC*0.1 - 0.05);
    }
    // Downstream DN activity = Σ DNa02[da] × w × wscale
    let tot=0, mx=0;
    for(let d=0;d<this.nDN;d++){
      const inc=this.dna2dn[d]; let s=0;
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.wscale*this.dnaAct[inc[j][0]];
      this.dnAct[d]=Math.max(0,s);
      tot+=this.dnAct[d]; mx=Math.max(mx,this.dnAct[d]);
    }
    this.dnMax=mx; this.dnMean=this.nDN>0?tot/this.nDN:0;
    // Record the left/right channel means (for visualization)
    let r=0,l=0,nr=0,nl=0;
    for(let k=0;k<this.nDNA;k++){
      if(this.dnaSide[k]>0){ r+=this.dnaAct[k]; nr++; }
      else{ l+=this.dnaAct[k]; nl++; }
    }
    this.cmdRight=nr>0?r/nr:0; this.cmdLeft=nl>0?l/nl:0;
  }

  // Downstream DN activation-intensity vector (for visualization: premotor network activity level)
  dnActivationMean(){ return this.dnMean; }

  // Which downstream DN subtypes are most active (top k)
  topDN(k=3){
    if(!this.ok) return [];
    const pairs=Array.from({length:this.nDN},(_,i)=>[this.dnTypes[i],this.dnAct[i]]);
    pairs.sort((a,b)=>b[1]-a[1]);
    return pairs.slice(0,k);
  }
}

// ============================================================
// ConnectomeStateModulator -- M11 real v783 neuromodulatory state-modulation network
// Three classes of neuromodulatory systems apply **global gain modulation** to the entire spatial-cognition circuit:
//
// APL (All-Neurons-Projection) × 2 -- MB KC sparsification
// KC population activation → KC→APL (5177 edges) → APL active
// APL → KC (5162 edges, global inhibition) → maintains KC <5% sparse coding
// Prevents MB over-learning, ensuring the specificity of spatial memory
//
// ExR (Extra Ring neurons) × 26 -- CX compass gain modulation
// ExR→EPG (439 edges): modulates E-PG bump strength and stability
// ExR→PEN (87 edges): modulates P-EN path-integration gain
// Motion/arousal state → ExR active → more stable bump / stronger path integration
//
// OA (Octopamine) × 4 -- global arousal modulation
// OA→MB/DN: globally raises excitatory gain during reward/motion excitation
//
// These three layers do not change the main W·H dynamics; instead they modulate each module's activity via **multiplicative gain**.
//
// Data comes from scripts/export_state_modulator.py → window.STATE_MODULATOR
// ============================================================
class ConnectomeStateModulator {
  constructor(data){
    this.ok = !!(data && data.nAPL !== undefined);
    if(!this.ok) return;

    // ── APL layer ──
    this.nAPL = data.nAPL;
    this.nKC = data.nKC;
    this.aplAct = new Float32Array(this.nAPL); // Current APL activity
    // KC→APL incoming edges aggregated by APL
    this.kc2apl = Array.from({length:this.nAPL}, ()=>[]);
    let awmax=1e-6;
    for(const [kc,ap,w] of data.kc2apl){ this.kc2apl[ap].push([kc,w]); awmax=Math.max(awmax,Math.abs(w)); }
    this.aplScale = 1/awmax;
    // APL→KC inhibition: sum of inhibitory weights aggregated by KC (sparsification strength)
    this.aplInhib = new Float32Array(this.nKC); // Amount of APL inhibition received by each KC
    this.apl2kc_byKC = Array.from({length:this.nKC}, ()=>[]);
    for(const [ap,kc,w] of data.apl2kc){ this.apl2kc_byKC[kc].push([ap,w]); }
    this.aplGain = 0; // Mean APL activity (higher → stronger sparsity)

    // ── ExR layer ──
    this.nExR = data.nExR;
    this.nEPG = data.nEPG;
    this.nPEN = data.nPEN;
    this.exrPhase = data.exrPhase; // EPG modulation phase of each ExR
    this.exrAct = new Float32Array(this.nExR);
    // ExR→EPG incoming edges aggregated by EPG
    this.exr2epg = Array.from({length:this.nEPG}, ()=>[]);
    // ExR→PEN incoming edges aggregated by PEN
    this.exr2pen = Array.from({length:this.nPEN}, ()=>[]);
    let ewmax=1e-6;
    for(const [ex,ep,w] of data.exr2epg){ this.exr2epg[ep].push([ex,w]); ewmax=Math.max(ewmax,Math.abs(w)); }
    for(const [ex,pn,w] of data.exr2pen){ this.exr2pen[pn].push([ex,w]); ewmax=Math.max(ewmax,Math.abs(w)); }
    this.exrScale = 1/ewmax;
    this.exrGain = 0; // Mean ExR activity

    // ── OA layer ──
    this.nOA = data.nOA;
    this.oaTypes = data.oaTypes;
    this.oaAct = new Float32Array(this.nOA).fill(0.2); // OA resting baseline activity
    this.oaGain = 0.2; // OA global gain level

    // State fields
    this.kcSparseLevel = 0; // Current KC sparsity [0,1]
    this.exrBumpBoost = 0; // Net ExR enhancement of the bump
  }

  // ── APL: update APL inhibition based on the current KC activity ──
  // kcAct: Float32Array (KC activation vector of the connectome MB)
  updateAPL(kcAct){
    if(!this.ok) return 0;
    // KC→APL feedforward
    let aplSum=0;
    for(let a=0;a<this.nAPL;a++){
      const inc=this.kc2apl[a]; let s=0;
      // kcAct may be indexed in a different KC space (MB export uses fewer KCs than the
      // state-modulator export), so guard out-of-range reads to avoid NaN propagation.
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.aplScale*(kcAct[inc[j][0]]||0);
      this.aplAct[a]=Math.max(0,s);
      aplSum+=this.aplAct[a];
    }
    this.aplGain = this.nAPL>0 ? aplSum/this.nAPL : 0;
    // APL→KC inhibition (weighted by APL activity)
    let inhSum=0,inhN=0;
    for(let k=0;k<this.nKC;k++){
      const inc=this.apl2kc_byKC[k]; let inh=0;
      for(let j=0;j<inc.length;j++) inh+=this.aplAct[inc[j][0]]*Math.abs(inc[j][1])*this.aplScale;
      this.aplInhib[k]=inh; inhSum+=inh; inhN++;
    }
    this.kcSparseLevel = inhN>0 ? Math.min(1, inhSum/inhN) : 0;
    return this.aplGain;
  }

  // ── ExR: update ExR activity based on motion state / arousal level ──
  // motionLevel: [0,1] motion intensity; awarenessLevel: [0,1] arousal level
  updateExR(motionLevel, awarenessLevel=1.0){
    if(!this.ok) return 0;
    // ExR activity depends on motion state: ExR is strong during motion → the bump is more stable
    const base = 0.3 + motionLevel * 0.5 + awarenessLevel * 0.2;
    // Each ExR is activated uniformly by its phase (no directional preference, global gain)
    let s=0;
    for(let x=0;x<this.nExR;x++){
      this.exrAct[x] = clamp(base + 0.1*(Math.random()-0.5), 0, 1);
      s+=this.exrAct[x];
    }
    this.exrGain = this.nExR>0 ? s/this.nExR : 0;
    return this.exrGain;
  }

  // ExR's modulation contribution to EPG (local EPG index → modulation gain ∈ [0,1])
  // Returns an nEPG-dimensional vector: the ExR modulation drive received by each EPG
  epgModulation(){
    const out=new Float32Array(this.nEPG);
    if(!this.ok) return out;
    for(let k=0;k<this.nEPG;k++){
      const inc=this.exr2epg[k]; let s=0;
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.exrScale*this.exrAct[inc[j][0]];
      out[k]=s;
    }
    return out;
  }

  // ExR's modulation contribution to PEN
  penModulation(){
    const out=new Float32Array(this.nPEN);
    if(!this.ok) return out;
    for(let k=0;k<this.nPEN;k++){
      const inc=this.exr2pen[k]; let s=0;
      for(let j=0;j<inc.length;j++) s+=inc[j][1]*this.exrScale*this.exrAct[inc[j][0]];
      out[k]=s;
    }
    return out;
  }

  // ── OA: update octopamine activity on reward/motion ──
  // reward: >0 reward / <0 punishment / 0 neutral; motion: [0,1] motion intensity
  updateOA(reward, motion){
    if(!this.ok) return 0;
    const base = 0.2 + motion*0.3;
    const rewardBoost = reward>0 ? 0.5 : (reward<0 ? -0.1 : 0);
    let s=0;
    for(let k=0;k<this.nOA;k++){
      this.oaAct[k] = clamp(base + rewardBoost + 0.05*(Math.random()-0.5), 0, 1);
      s+=this.oaAct[k];
    }
    this.oaGain = this.nOA>0 ? s/this.nOA : 0;
    return this.oaGain;
  }

  // Global gain summary (for app.js to read the current modulation state)
  summary(){
    return {
      aplGain: this.aplGain,
      kcSparseLevel: this.kcSparseLevel,
      exrGain: this.exrGain,
      oaGain: this.oaGain,
    };
  }
}

// Align with the SpatialMemory-style interface so app.js can swap it in (mbonApproach/mbonAvoid/kc...)

// Attach the utility functions to globalThis for use by world.js/graph.js/viz.js
// (shared across <script> tags in the browser; shared across require in node)
globalThis.TAU = TAU; globalThis.deg = deg; globalThis.rad = rad;
globalThis.wrapAngle = wrapAngle; globalThis.clamp = clamp;

// Export to the global scope (browser environment)
if (typeof window !== 'undefined') {
  window.SIS = { CompassCore, PathIntegrator, VectorPlanner, SpatialMemory,
                 ConnectomeDynamics, ConnectomeMemory, ConnectomeSteering,
                 ConnectomeSelfMotion, ConnectomeMotorOutput, ConnectomeStateModulator,
                 steer, TAU, deg, rad, wrapAngle, clamp };
}
// Node compatibility
if (typeof module !== 'undefined') {
  module.exports = { CompassCore, PathIntegrator, VectorPlanner, SpatialMemory,
                     ConnectomeDynamics, ConnectomeMemory, ConnectomeSteering,
                     ConnectomeSelfMotion, ConnectomeMotorOutput, ConnectomeStateModulator,
                     steer, TAU, deg, rad, wrapAngle, clamp };
}
