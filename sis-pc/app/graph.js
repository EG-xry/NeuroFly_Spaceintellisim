// ============================================================
// SpaceIntelliSim v2 · graph.js
// Neuron activation pathway graph: build + render + click to trace upstream/downstream paths
// Biologically aligned circuit: sensory/visual -> ER -> E-PG ring -> P-EN -> [MB: KC->DAN->MBON] -> FB -> PFL3 -> DN -> motor
//
// v2.1: Supports loading the **real FlyWire v783 connectome subgraph** (connectome_viz.json),
// exported from walk_small.pt by scripts/export_viz_graph.py.
// If no real data is provided, falls back to the built-in hand-written simplified graph (buildSynthetic).
// ============================================================
'use strict';

const COL = { aff:'#3b82f6', intr:'#22c55e', eff:'#f97316', mem:'#a855f7' };

class NeuroGraph {
  constructor(compassN=16, nKCviz=12, connectome=null){
    this.nodes = []; this.edges = []; // edges: [a, b] (indices), may carry weights edgeW
    this.edgeW = []; // Signed weights aligned with edges (real graph)
    this.adjOut = {}; this.adjIn = {};
    this.selected = null;
    this.tracePath = new Set();
    this.modules = {}; // Module name -> [node id...] (exposed uniformly for real/synthetic)
    this.real = false; // Whether this is a real connectome
    this.meta = null;

    if (connectome && connectome.nodes && connectome.nodes.length){
      this.loadConnectome(connectome);
    } else {
      this.buildSynthetic(compassN, nKCviz);
    }
    // Backward compatibility: app.js can still use graph.epg / graph.kc
    this.epg = this.modules['EPG'] || [];
    this.kc = this.modules['KC'] || [];
  }

  _add(id,label,type,x,y,extra){
    const n = {id,label,type,x,y,act:0};
    if (extra) Object.assign(n, extra);
    this.nodes.push(n); return id;
  }
  _edge(a,b,w){
    this.edges.push([a,b]); this.edgeW.push(w==null?null:w);
    (this.adjOut[a]=this.adjOut[a]||[]).push(b);
    (this.adjIn[b]=this.adjIn[b]||[]).push(a);
  }

  // -------- Load real connectome subgraph (connectome_viz.json) --------
  loadConnectome(data){
    this.real = true; this.meta = data.meta || null;
    // Nodes (index = order in the JSON)
    for (const nd of data.nodes){
      this._add(nd.id, nd.label||'', nd.type||'intr', nd.x, nd.y, {
        mod: nd.mod, rootId: nd.rootId, cellType: nd.cellType||''
      });
    }
    // id -> index mapping (adjacency uses id strings, consistent with node(id) in rendering)
    const idOf = i => data.nodes[i].id;
    for (const e of data.edges){
      const [si, di, w] = e;
      this._edge(idOf(si), idOf(di), w);
    }
    // Module grouping (id lists)
    this.modules = {};
    for (const m in (data.modules||{})){
      this.modules[m] = data.modules[m].map(i => idOf(i));
    }
  }

  // -------- Built-in hand-written simplified graph (fallback) --------
  buildSynthetic(cn, nKC){
    this._add('SEN','Sensory','aff',0.06,0.45);
    this._add('VIS','Visual','aff',0.06,0.65);
    this._add('ER','ER','aff',0.20,0.32);
    const epg=[];
    for(let i=0;i<cn;i++){
      const a=i/cn*TAU-Math.PI/2;
      this._add('EPG'+i,'','intr',0.42+0.09*Math.cos(a),0.42+0.16*Math.sin(a));
      epg.push('EPG'+i);
    }
    this._add('PEN','P-EN','intr',0.42,0.74);
    const kc=[];
    for(let i=0;i<nKC;i++){
      this._add('KC'+i,'','mem',0.18+0.10*(i%2),0.80+0.03*Math.floor(i/2)-0.16);
      kc.push('KC'+i);
    }
    this._add('DAN','DAN','mem',0.30,0.90);
    this._add('MBON','MBON','mem',0.46,0.90);
    this._add('FB','FB·hΔ','intr',0.62,0.58);
    this._add('PFL','PFL3','eff',0.74,0.40);
    this._add('DN','DN','eff',0.86,0.52);
    this._add('MOT','Motor','eff',0.92,0.70);

    this._edge('SEN','ER'); this._edge('VIS','ER');
    epg.forEach(i=> this._edge('ER',i));
    for(let i=0;i<cn;i++) this._edge(epg[i], epg[(i+1)%cn]);
    epg.forEach(i=>{ this._edge('PEN',i); this._edge(i,'PEN'); });
    kc.forEach(i=> this._edge('VIS',i));
    kc.forEach(i=> this._edge(i,'MBON'));
    this._edge('DAN','MBON');
    this._edge('MBON','FB');
    epg.forEach(i=> this._edge(i,'FB'));
    this._edge('FB','PFL');
    this._edge('PFL','DN'); this._edge('DN','MOT');

    // Unified module exposure (same interface as the real graph)
    this.modules = {
      SEN:['SEN'], VIS:['VIS'], ER:['ER'], EPG:epg, PEN:['PEN'],
      KC:kc, DAN:['DAN'], MBON:['MBON'], FB:['FB'], PFL:['PFL'],
      DN:['DN'], MOT:['MOT'],
    };
  }

  node(id){ return this._idx || (this._idx = Object.fromEntries(this.nodes.map(n=>[n.id,n]))), this._idx[id]; }
  setAct(id,v){ const n=this.node(id); if(n) n.act=clamp(v,0,1); }
  // Set activation for an entire module in bulk (real graph: a module contains many neurons)
  setModuleAct(mod, v, jitter=0.12){
    const ids=this.modules[mod]; if(!ids) return;
    for(const id of ids){
      const j = jitter? (1 - jitter + Math.random()*jitter*2) : 1;
      this.setAct(id, v*j);
    }
  }

  select(id){
    if(this.selected===id){ this.selected=null; this.tracePath.clear(); return; }
    this.selected=id; this.tracePath=new Set([id]);
    let q=[id], seen=new Set([id]);
    while(q.length){ const c=q.shift(); for(const p of (this.adjIn[c]||[])) if(!seen.has(p)){ seen.add(p); this.tracePath.add(p); q.push(p);} }
    q=[id]; seen=new Set([id]);
    while(q.length){ const c=q.shift(); for(const p of (this.adjOut[c]||[])) if(!seen.has(p)){ seen.add(p); this.tracePath.add(p); q.push(p);} }
  }

  // Details of the currently selected neuron (for the sidebar panel; real graph includes root_id/cell_type/Codex link)
  selectedInfo(){
    if(this.selected===null) return null;
    const n=this.node(this.selected); if(!n) return null;
    const upstream=(this.adjIn[this.selected]||[]).length;
    const downstream=(this.adjOut[this.selected]||[]).length;
    // Take several representative upstream/downstream neurons (grouped by module) for display
    const upMods={}, downMods={};
    for(const p of (this.adjIn[this.selected]||[])){ const m=this.node(p); if(m) upMods[m.mod||m.id]=(upMods[m.mod||m.id]||0)+1; }
    for(const p of (this.adjOut[this.selected]||[])){ const m=this.node(p); if(m) downMods[m.mod||m.id]=(downMods[m.mod||m.id]||0)+1; }
    // rootId is a string (an 18-digit integer exceeds JS's safe integer range, so it must be a string to avoid precision loss)
    const rid = n.rootId; const hasReal = (rid && rid !== '0' && rid !== 0);
    return {
      id:n.id, mod:n.mod||'-', cellType:n.cellType||'',
      rootId: hasReal ? String(rid) : '', type:n.type,
      upstream, downstream,
      pathSize:this.tracePath.size,
      upMods, downMods,
      real:this.real,
      // FlyWire Codex neuron details page (only meaningful for a real root_id; standard parameter name root_id)
      codexUrl: (this.real && hasReal) ? `https://codex.flywire.ai/app/cell_details?data_version=783&root_id=${rid}` : null,
    };
  }

  // Statistics for the whole graph (for the connectome stats card)
  connectomeStats(){
    let pos=0, neg=0, real=0;
    for(let k=0;k<this.edgeW.length;k++){
      const w=this.edgeW[k];
      if(w==null){ continue; }
      if(w>0) pos++; else if(w<0) neg++;
      if(w!==0) real++;
    }
    const modCounts={};
    for(const m in this.modules) modCounts[m]=this.modules[m].length;
    return {
      real:this.real,
      nNodes:this.nodes.length, nEdges:this.edges.length,
      nPos:pos, nNeg:neg, nRealEdges:real,
      version:(this.meta&&this.meta.version)||null,
      modCounts,
    };
  }

  hit(mx,my){
    const W=this._W||800, H=this._H||600;
    let best=null, bd=1e9;
    for(const n of this.nodes){
      const [x,y]=this.xy(n,W,H);
      const r=5+n.act*12;
      const d2=(mx-x)**2+(my-y)**2;
      const hitR=Math.max(r+8, 11);
      if(d2 < hitR*hitR && d2 < bd){ bd=d2; best=n.id; }
    }
    return best;
  }
  xy(n,W,H){ return [30+n.x*(W-60), 24+n.y*(H-48)]; }

  draw(ctx,W,H){
    this._W=W; this._H=H;
    ctx.clearRect(0,0,W,H);
    const tracing = this.selected!==null;
    // Edges
    for(let k=0;k<this.edges.length;k++){
      const [a,b]=this.edges[k];
      const na=this.node(a), nb=this.node(b);
      if(!na||!nb) continue;
      const [x1,y1]=this.xy(na,W,H), [x2,y2]=this.xy(nb,W,H);
      const flow=Math.min(na.act,nb.act);
      const onPath = tracing && this.tracePath.has(a) && this.tracePath.has(b);
      const w=this.edgeW[k];
      const inhib = (w!=null && w<0); // Real inhibitory edge -> tinted red
      ctx.beginPath(); ctx.moveTo(x1,y1); ctx.lineTo(x2,y2);
      if(onPath){ ctx.strokeStyle='rgba(255,220,90,0.9)'; ctx.lineWidth=2; }
      else if(tracing){ ctx.strokeStyle='rgba(120,140,160,0.05)'; ctx.lineWidth=0.5; }
      else if(flow>0.32){
        ctx.strokeStyle = inhib ? `rgba(248,113,113,${0.15+flow*0.6})`
                                : `rgba(255,255,255,${0.12+flow*0.7})`;
        ctx.lineWidth=0.5+flow*2.2;
      }
      else { ctx.strokeStyle = inhib?'rgba(248,113,113,0.10)':'rgba(120,140,160,0.10)'; ctx.lineWidth=0.5; }
      ctx.stroke();
    }
    // Nodes
    for(const n of this.nodes){
      const [x,y]=this.xy(n,W,H);
      const base=COL[n.type]||'#888';
      const r=(this.real?3:4)+n.act*(this.real?10:12);
      const dim = tracing && !this.tracePath.has(n.id);
      if(n.act>0.3 && !dim){
        const g=ctx.createRadialGradient(x,y,0,x,y,r*2.2);
        g.addColorStop(0,hexA(base,0.5*n.act)); g.addColorStop(1,hexA(base,0));
        ctx.fillStyle=g; ctx.beginPath(); ctx.arc(x,y,r*2.2,0,TAU); ctx.fill();
      }
      ctx.beginPath(); ctx.arc(x,y,r,0,TAU);
      ctx.fillStyle = dim ? hexA(base,0.18) : mixWhite(base,n.act*0.6);
      ctx.fill();
      ctx.lineWidth = (n.id===this.selected)?2.5:1;
      ctx.strokeStyle = (n.id===this.selected)?'#fbbf24':hexA(base, dim?0.3:0.9);
      ctx.stroke();
      if(n.label && !dim){
        ctx.fillStyle='#cdd9e5'; ctx.font='10px -apple-system,Arial'; ctx.textAlign='center';
        ctx.fillText(n.label, x, y+r+12);
      }
    }
    // Hint
    ctx.fillStyle='#5b6b7b'; ctx.font='11px -apple-system'; ctx.textAlign='left';
    if(tracing){
      const sel=this.node(this.selected);
      const extra = (this.real && sel && sel.rootId)
        ? ` [${sel.cellType||sel.mod} · root ${sel.rootId}]` : '';
      ctx.fillText(`Tracing: upstream/downstream activation path of ${this.selected} (click again to cancel)${extra}`, 14, 18);
    } else {
      const tag = this.real
        ? `Real FlyWire v783 subgraph · ${this.nodes.length} neurons / ${this.edges.length} synaptic connections - click a neuron to trace its path`
        : 'Click any neuron → trace its full activation path';
      ctx.fillText(tag, 14, 18);
    }
  }
}

// Color utilities
function hexA(hex,a){ const n=parseInt(hex.slice(1),16);
  return `rgba(${(n>>16)&255},${(n>>8)&255},${n&255},${a})`; }
function mixWhite(hex,t){ const n=parseInt(hex.slice(1),16);
  const r=(n>>16)&255,g=(n>>8)&255,b=n&255; const m=v=>Math.round(v+(255-v)*t);
  return `rgb(${m(r)},${m(g)},${m(b)})`; }

if (typeof window !== 'undefined') { window.NeuroGraph=NeuroGraph; window.GCOL=COL; }
if (typeof module !== 'undefined') module.exports = { NeuroGraph, COL };
