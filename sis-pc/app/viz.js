// ============================================================
// SpaceIntelliSim v2 · viz.js
// Auxiliary visualization panels: embodied world view / CX compass / activation timeline heatmap (aligned with Figure 6)
// ============================================================
'use strict';

// ---------- Embodied world view ----------
function drawWorld(ctx, W, H, world){
  ctx.clearRect(0,0,W,H);
  const S=world.size, pad=20;
  const sx = v => pad + (v/S*0.5+0.5)*(W-2*pad);
  const sy = v => pad + (0.5-v/S*0.5)*(H-2*pad);
  // Grid
  ctx.strokeStyle='rgba(80,100,120,0.15)'; ctx.lineWidth=1;
  for(let i=-S;i<=S;i+=S/2){
    ctx.beginPath(); ctx.moveTo(sx(i),sy(-S)); ctx.lineTo(sx(i),sy(S)); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(sx(-S),sy(i)); ctx.lineTo(sx(S),sy(i)); ctx.stroke();
  }
  // Trail
  if(world.trail.length>1){
    ctx.beginPath(); ctx.moveTo(sx(world.trail[0].x), sy(world.trail[0].y));
    for(const p of world.trail) ctx.lineTo(sx(p.x), sy(p.y));
    ctx.strokeStyle='rgba(34,197,94,0.5)'; ctx.lineWidth=1.5; ctx.stroke();
  }
  // Landmarks
  for(const lm of world.landmarks){
    ctx.beginPath(); ctx.arc(sx(lm.x),sy(lm.y),5,0,TAU);
    ctx.fillStyle='#60a5fa'; ctx.fill();
    ctx.strokeStyle='#1e3a8a'; ctx.stroke();
  }
  // Goals
  for(const g of world.goals){
    const x=sx(g.x), y=sy(g.y);
    ctx.beginPath(); ctx.arc(x,y,8,0,TAU);
    if(g.type==='food') ctx.fillStyle = g.reached?'rgba(250,204,21,0.25)':'#facc15';
    else ctx.fillStyle = g.reached?'rgba(239,68,68,0.25)':'#ef4444';
    ctx.fill();
    ctx.fillStyle='#000'; ctx.font='9px Arial'; ctx.textAlign='center';
    ctx.fillText(g.type==='food'?'':'', x, y+3);
  }
  // Agent (virtual fly)
  const a=world.agent, ax=sx(a.x), ay=sy(a.y);
  ctx.save(); ctx.translate(ax,ay); ctx.rotate(-a.theta);
  ctx.beginPath();
  ctx.moveTo(10,0); ctx.lineTo(-6,-5); ctx.lineTo(-3,0); ctx.lineTo(-6,5); ctx.closePath();
  ctx.fillStyle='#f97316'; ctx.fill();
  ctx.strokeStyle='#7c2d12'; ctx.lineWidth=1; ctx.stroke();
  ctx.restore();
  // Title
  ctx.fillStyle='#5b6b7b'; ctx.font='11px -apple-system'; ctx.textAlign='left';
  ctx.fillText('Embodied world (click to place food, Shift+click to place danger)', 12, 14);
}

// ---------- CX compass ----------
function drawCompass(ctx, W, H, compass, targetDeg, trueDeg){
  ctx.clearRect(0,0,W,H);
  const cx=W/2, cy=H/2, R=Math.min(W,H)/2-14;
  ctx.beginPath(); ctx.arc(cx,cy,R,0,TAU);
  ctx.strokeStyle='#2a3543'; ctx.lineWidth=2; ctx.stroke();
  const n=compass.n;
  for(let i=0;i<n;i++){
    const a=i/n*TAU-Math.PI/2, v=compass.act[i];
    const x=cx+R*Math.cos(a), y=cy+R*Math.sin(a);
    ctx.beginPath(); ctx.arc(x,y,2+v*6,0,TAU);
    ctx.fillStyle=`rgba(34,197,94,${0.2+v*0.8})`; ctx.fill();
  }
  const est=deg(compass.heading());
  _arrow(ctx,cx,cy,_d2c(est),R-8,'#22c55e',2.5);
  _arrow(ctx,cx,cy,_d2c(targetDeg),R-18,'#fbbf24',2);
  _arrow(ctx,cx,cy,_d2c(trueDeg),R-2,'rgba(255,255,255,0.3)',1.5);
}
function _d2c(d){ return rad(d)-Math.PI/2; }
function _arrow(ctx,cx,cy,ang,len,color,w){
  const x=cx+len*Math.cos(ang), y=cy+len*Math.sin(ang);
  ctx.beginPath(); ctx.moveTo(cx,cy); ctx.lineTo(x,y);
  ctx.strokeStyle=color; ctx.lineWidth=w; ctx.stroke();
  ctx.beginPath(); ctx.arc(x,y,3,0,TAU); ctx.fillStyle=color; ctx.fill();
}

// ---------- Activation timeline heatmap (aligned with paper Figure 6c) ----------
class Heatmap {
  constructor(maxT=120){
    this.maxT=maxT; this.history=[]; // Each column is the neuron activation vector at one time step
    this.groups = null;
  }
  // Record one frame: nodes grouped by flow type
  push(graph){
    // Aggregate representative activations by type (sensory/intrinsic/memory/efferent: mean + some individuals)
    const byType = {aff:[],intr:[],mem:[],eff:[]};
    for(const n of graph.nodes) byType[n.type].push(n.act);
    const col = [];
    // Order: sensory -> intrinsic (E-PG) -> memory -> efferent, aligned with Figure 6 superclass grouping
    ['aff','intr','mem','eff'].forEach(t=>{
      const arr=byType[t];
      for(const v of arr) col.push({v, t});
    });
    this.groups = col.map(c=>c.t);
    this.history.push(col.map(c=>c.v));
    if(this.history.length>this.maxT) this.history.shift();
  }
  draw(ctx,W,H){
    ctx.clearRect(0,0,W,H);
    if(this.history.length===0) return;
    const nRow = this.history[0].length;
    const cw = W/this.maxT, ch=(H-16)/nRow;
    for(let t=0;t<this.history.length;t++){
      const col=this.history[t];
      for(let r=0;r<col.length;r++){
        const v=col[r];
        ctx.fillStyle=heat(v);
        ctx.fillRect(t*cw, 16+r*ch, Math.ceil(cw), Math.ceil(ch));
      }
    }
    // Group color band (left side)
    const colTypes = this.groups||[];
    const tc={aff:'#3b82f6',intr:'#22c55e',mem:'#a855f7',eff:'#f97316'};
    for(let r=0;r<colTypes.length;r++){
      ctx.fillStyle=tc[colTypes[r]]; ctx.fillRect(0,16+r*ch,3,Math.ceil(ch));
    }
    ctx.fillStyle='#5b6b7b'; ctx.font='10px -apple-system'; ctx.textAlign='left';
    ctx.fillText('Activation timeline heatmap (neuron × time, grouped by flow type - aligned with paper Figure 6c)', 6, 11);
  }
}
function heat(v){ // 0 -> dark, 1 -> bright yellow
  v=Math.max(0,Math.min(1,v));
  const r=Math.round(20+v*235), g=Math.round(20+v*200), b=Math.round(40+v*30);
  return `rgb(${r},${g},${b})`;
}

if (typeof window !== 'undefined') {
  window.VIZ = { drawWorld, drawCompass, Heatmap };
}
if (typeof module !== 'undefined') module.exports = { drawWorld, drawCompass, Heatmap };
