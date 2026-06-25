// ============================================================
// SpaceIntelliSim v2 · world.js
// 2D embodied world: an agent (virtual fly) moves through a scene with goals / food (reward) / danger / landmarks / trail
// Provides sensory input (direction to goal / landmark bearing) and receives motor commands
// ============================================================
'use strict';

class World {
  constructor(size=10){
    this.size = size; // World half-extent (on the order of cm, matched to fly scale)
    this.agent = { x:0, y:0, theta:0 };// Position + true heading
    this.trail = []; // Trail
    this.goals = []; // [{x,y,type:'food'|'danger',value}]
    this.landmarks = []; // Visual landmarks [{x,y}]
    this.reset();
  }
  reset(){
    this.agent = { x:0, y:0, theta:rad(0) };
    this.trail = [{x:0,y:0}];
    // Default: one food goal + a few landmarks
    this.goals = [ {x:6, y:4, type:'food', value:1, reached:false} ];
    this.landmarks = [ {x:8,y:-6}, {x:-7,y:7}, {x:0,y:9} ];
  }
  addGoal(x,y,type='food'){
    this.goals.push({x,y,type, value: type==='food'?1:-1, reached:false});
  }
  addLandmark(x,y){ this.landmarks.push({x,y}); }
  clearGoals(){ this.goals=[]; }

  // Agent executes motion: steering command + forward movement
  move(steerCmd, forwardSpeed=0.06){
    const a = this.agent;
    const prev = {x:a.x, y:a.y};
    a.theta = (a.theta + 0.06*steerCmd + TAU) % TAU;
    a.x += forwardSpeed*Math.cos(a.theta);
    a.y += forwardSpeed*Math.sin(a.theta);
    // Bounce off boundaries
    a.x = clamp(a.x, -this.size, this.size);
    a.y = clamp(a.y, -this.size, this.size);
    this.trail.push({x:a.x, y:a.y});
    if(this.trail.length>1500) this.trail.shift();
    return { dx:a.x-prev.x, dy:a.y-prev.y };
  }

  // Direction + distance to the nearest active goal (sensory: olfactory/visual approach cue)
  nearestGoal(){
    let best=null, bd=1e9;
    for(const g of this.goals){
      if(g.reached) continue;
      const d = Math.hypot(g.x-this.agent.x, g.y-this.agent.y);
      if(d<bd){ bd=d; best=g; }
    }
    if(!best) return null;
    return {
      ang: Math.atan2(best.y-this.agent.y, best.x-this.agent.x),
      dist: bd, goal: best
    };
  }

  // Check whether a goal has been reached -> return reward signal (for DAN)
  checkReward(){
    let reward = 0;
    for(const g of this.goals){
      if(g.reached) continue;
      const d = Math.hypot(g.x-this.agent.x, g.y-this.agent.y);
      if(d < 0.6){
        g.reached = true;
        reward += g.type==='food' ? 1 : -1;
      }
    }
    return reward;
  }

  // Bearing of the primary visual landmark (used for ER anchoring): returns phase in [0,1)
  landmarkPhase(){
    if(this.landmarks.length===0) return null;
    // Use the most salient (nearest) landmark
    let best=null, bd=1e9;
    for(const lm of this.landmarks){
      const d = Math.hypot(lm.x-this.agent.x, lm.y-this.agent.y);
      if(d<bd){ bd=d; best=lm; }
    }
    const ang = Math.atan2(best.y-this.agent.y, best.x-this.agent.x);
    return (deg(ang)/360);
  }

  allReached(){ return this.goals.length>0 && this.goals.every(g=>g.reached); }
}

if (typeof window !== 'undefined') window.World = World;
if (typeof module !== 'undefined') module.exports = { World };
