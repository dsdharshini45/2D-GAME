#!/usr/bin/env python3
"""G0774: Airport Tug - run `python airport_tug.py` (Python 3.8+, no installs)."""
import http.server, socketserver, threading, webbrowser

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Airport Tug</title>
<style>
:root{--bg:#0a0e17;--card:#131a2a;--line:#25304a;--txt:#e8ecf8;--mut:#8c97b5;--acc:#fbbf24}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;min-height:100vh;background:radial-gradient(circle at 50% 0,#18213a,var(--bg));color:var(--txt);
font-family:Inter,system-ui,Segoe UI,Roboto,sans-serif;display:flex;flex-direction:column;align-items:center;padding:12px;gap:10px;user-select:none}
header{width:100%;max-width:960px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px}
h1{font-size:clamp(16px,3vw,22px);margin:0}h1 span{color:var(--acc)}
.tag{font-size:12px;color:var(--mut)}
#wrap{width:100%;max-width:960px;border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:0 10px 40px #0009}
canvas{display:block;width:100%;height:auto;touch-action:none}
.bar{width:100%;max-width:960px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
button{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:10px 18px;font-size:14px;cursor:pointer;transition:.15s;touch-action:none}
button:hover{border-color:var(--acc)}button:active,button.on{transform:scale(.95);background:#222c46}
button.p{background:var(--acc);color:#2a1d00;border-color:var(--acc);font-weight:700}
#pad{display:none;width:100%;max-width:960px;justify-content:space-between;align-items:center;padding:0 6px}
#pad .g{display:flex;gap:8px}#pad button{width:64px;height:64px;font-size:22px;padding:0}
@media (pointer:coarse){#pad{display:flex}}
.help{max-width:960px;font-size:12.5px;color:var(--mut);text-align:center;line-height:1.7}
kbd{background:#1d2540;border:1px solid var(--line);border-radius:5px;padding:1px 6px;color:var(--txt)}
</style></head><body>
<header><h1>G0774 &middot; <span>Airport Tug</span></h1><div class="tag">Vehicle &middot; Medium</div></header>
<div id="wrap"><canvas id="c" width="1920" height="1080"></canvas></div>
<div id="pad">
 <div class="g"><button data-k="left">&#9664;</button><button data-k="right">&#9654;</button></div>
 <button id="hk" class="p" style="width:96px">HOOK</button>
 <div class="g"><button data-k="down">&#9660;</button><button data-k="up">&#9650;</button></div>
</div>
<div class="bar"><button id="go" class="p">Start</button><button id="hb">Hook / Release (Space)</button><button id="ps">Pause (P)</button><button id="mu">Sound: On</button><button id="rs">Restart</button><button id="mn">Menu</button></div>
<div class="help">Drive with <kbd>&uarr;</kbd><kbd>&darr;</kbd><kbd>&larr;</kbd><kbd>&rarr;</kbd> or <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>. Park near an aircraft and press <kbd>Space</kbd> to hook it,
tow it into the gate of its colour facing the terminal and press <kbd>Space</kbd> again to park (bonus for perfect alignment). Don't leave aircraft blocking the taxi lanes - traffic that waits too long ends your shift. <kbd>Enter</kbd> start/next &middot; <kbd>R</kbd> restart.</div>
<script>
const cv=document.getElementById('c'),ctx=cv.getContext('2d'),W=960,H=540,GW=170,GH=95,GY=28;ctx.scale(2,2);
const COL=['#38bdf8','#f472b6','#a3e635','#fb923c'],LET=['A','B','C','D'];
const SZ={
 s:{name:'Small Jet',sc:.78,rope:54,rad:22,spd:138,turn:.95},
 m:{name:'Medium Jet',sc:1,rope:70,rad:28,spd:120,turn:.76},
 l:{name:'Cargo Plane',sc:1.24,rope:90,rad:34,spd:102,turn:.56}};
const LV=[
 {name:'Training Apron',time:0,gates:[180,630],ac:[[250,445,'s'],[650,455,'m']],lanes:[{y:300,s:60,n:2}],obs:[],
  obj:'Objective: Tow 2 aircraft to Gates A & B (no timer)',
  tip:'Learn to hook (Space) and feel small vs medium jet handling'},
 {name:'Rush Hour',time:95,gates:[180,630],ac:[[230,455,'s'],[670,455,'l']],lanes:[{y:250,s:75,n:3},{y:350,s:-82,n:3}],
  obs:[{w:120,h:18,x:420,y:158,ax:220,sp:.6}],
  obj:'Objective: Tow 2 aircraft across 2 lanes within 95s',
  tip:'Large cargo planes use longer ropes and turn much wider'},
 {name:'Night Shift',time:85,night:true,fuel:{x:280,y:44,w:66,h:66},gates:[60,395,730],ac:[[130,450,'s'],[470,465,'m'],[820,450,'l']],lanes:[{y:250,s:88,n:3},{y:345,s:-96,n:3}],
  obs:[{w:100,h:18,x:260,y:178,ax:0,sp:0},{w:100,h:18,x:600,y:178,ax:0,sp:0}],
  obj:'Objective: Tow 3 aircraft to Gates A-C in 85s (night)',
  tip:'Night mode - follow runway lights and refuel on the apron if low'},
 {name:'Storm Front',time:90,weather:true,slip:true,emg:true,fuel:{x:280,y:44,w:66,h:66},gates:[60,395,730],ac:[[130,455,'s'],[470,465,'l'],[820,455,'m']],lanes:[{y:225,s:96,n:3},{y:305,s:-104,n:3},{y:385,s:110,n:3}],
  obs:[{w:120,h:18,x:300,y:158,ax:190,sp:.7},{w:120,h:18,x:660,y:158,ax:190,sp:.7,ph:3.14}],
  obj:'Objective: Tow 3 aircraft across 3 slick lanes in 90s',
  tip:'Bad weather - rain, fog, slippery drift, emergency lanes & refuel pad'},
 {name:'Midnight Storm',time:105,night:true,weather:true,slip:true,emg:true,fuel:{x:885,y:44,w:64,h:66},gates:[30,255,480,705],ac:[[100,470,'s'],[330,470,'m'],[560,470,'l'],[790,470,'l']],lanes:[{y:225,s:112,n:4},{y:310,s:-120,n:4},{y:395,s:128,n:4}],
  obs:[{w:115,h:18,x:250,y:158,ax:185,sp:.9},{w:115,h:18,x:700,y:158,ax:185,sp:.9,ph:3.14},{w:16,h:36,x:210,y:450,ax:0,sp:0},{w:16,h:36,x:670,y:450,ax:0,sp:0}],
  obj:'Objective: Tow all 4 aircraft across 3 fast lanes in 105s',
  tip:'FINALE - night storm, slippery handling, emergency lanes & refuel pad'}];
let Li=0,S,keys={},clock=0,last=performance.now(),total=0;
const cl=(v,a,b)=>Math.max(a,Math.min(b,v));
const lcv=document.createElement('canvas');lcv.width=W;lcv.height=H;const lctx=lcv.getContext('2d');
const RAIN=Array.from({length:140},()=>({x:Math.random()*W,y:Math.random()*H,l:10+Math.random()*14,sp:380+Math.random()*160}));
function load(i,keep){Li=i;const d=LV[i];if(!keep)total=0;
 S={d,tug:{x:480,y:505,a:-Math.PI/2,v:0,vx:0,vy:0},hook:null,t:0,score:total,state:'ready',msg:'',cd:0,flash:0,fuel:100,fuelT:0,hint:'',hintT:0,combo:0,
 emg:null,emgNext:d.emg?10+Math.random()*9:0,sirenT:0,sirenHi:true,
 ac:d.ac.map((p,k)=>({x:p[0],y:p[1],sz:p[2]||'m',a:-Math.PI/2,park:false,id:k})),
 veh:d.lanes.flatMap(l=>Array.from({length:l.n},(_,k)=>({x:k*(W+120)/l.n,y:l.y,s:l.s,stop:0}))),
 obs:d.obs.map(o=>({...o,cx:o.x}))};}
function angDiff(a,b){let d=(a-b+Math.PI)%(Math.PI*2);if(d<0)d+=Math.PI*2;return Math.abs(d-Math.PI);}
function laneBlocked(ly){const t=S.tug;return Math.abs(t.y-ly)<34||S.ac.some(a=>!a.park&&Math.abs(a.y-ly)<14+SZ[a.sz].rad);}
function hit(cx,cy,r,x,y,w,h){const nx=cl(cx,x,x+w),ny=cl(cy,y,y+h);return Math.hypot(cx-nx,cy-ny)<r;}
function push(c,r,x,y,w,h){const nx=cl(c.x,x,x+w),ny=cl(c.y,y,y+h);let dx=c.x-nx,dy=c.y-ny,d=Math.hypot(dx,dy);
 if(d>=r)return false;if(d<.01){dx=0;dy=-1;d=1;}c.x=nx+dx/d*r;c.y=ny+dy/d*r;return true;}
function end(st,msg){S.state=st;S.msg=msg;S.hook=null;if(st==='won'){SFX.win();saveBest();}else SFX.lose();}
function toggleHook(){if(S.state!=='play')return;const t=S.tug;
 if(S.hook){const a=S.hook,g=S.d.gates[a.id];
  if(a.x>g&&a.x<g+GW&&a.y>GY&&a.y<GY+GH+25){
   const diff=angDiff(a.a,-Math.PI/2);
   if(diff>.62){S.hook=null;SFX.warn();S.hint='Nose must face terminal to park!';S.hintT=2.2;return;}
   const perf=diff<=.14;a.park=true;a.x=g+GW/2;a.y=GY+GH/2+5;a.a=-Math.PI/2;S.hook=null;
   S.combo++;const cb=S.combo>1?(S.combo-1)*50:0;
   S.score+=100+(perf?50:0)+cb;S.flash=1;SFX.park();sparkle(a.x,a.y);
   if(perf||cb){sparkle(a.x,a.y-12);S.hint=(cb?'COMBO x'+S.combo+' +'+cb:'')+(cb&&perf?' & ':'')+(perf?'PERFECT +50':'')+'!';S.hintT=2.2;}
   if(S.ac.every(q=>q.park)){const b=S.d.time?Math.round((S.d.time-S.t)*3):Math.max(0,Math.round(90-S.t));S.score+=b;total=S.score;
    end('won',(Li+1<LV.length?'Shift complete!':'All gates cleared!')+'  Time bonus +'+b);}}
  else{S.hook=null;SFX.free();}return;}
 let best=null,bd=110;S.ac.forEach(a=>{if(a.park)return;const d=Math.hypot(a.x-t.x,a.y-t.y);if(d<72+SZ[a.sz].rad&&d<bd){bd=d;best=a;}});if(best){S.hook=best;SFX.hook();}}
function update(dt){
 clock+=dt;S.flash=Math.max(0,S.flash-dt*2);S.cd=Math.max(0,S.cd-dt);S.hintT=Math.max(0,S.hintT-dt);P.forEach(q=>{q.x+=q.vx*dt;q.y+=q.vy*dt;q.l-=dt;});P=P.filter(q=>q.l>0);
 if(S.d.weather)RAIN.forEach(r=>{r.x-=r.sp*.32*dt;r.y+=r.sp*dt;if(r.y>H){r.y=-r.l;r.x=Math.random()*(W+180);}if(r.x<-20)r.x+=W+180;});
 S.obs.forEach(o=>o.cx=o.x+Math.sin(clock*o.sp+(o.ph||0))*o.ax);
 if(S.state!=='play')return;
 const d=S.d;S.t+=dt;if(d.time&&d.time-S.t<=0)return end('lost','Time is up - gates not cleared!');
 const t=S.tug,up=keys.ArrowUp||keys.w,dn=keys.ArrowDown||keys.s,lf=keys.ArrowLeft||keys.a,rt=keys.ArrowRight||keys.d;
 const hz=S.hook?SZ[S.hook.sz]:null,mx=hz?hz.spd:165,acc=d.slip?165:230,drag=d.slip?.9:3;
 if(up)t.v+=acc*dt;else if(dn)t.v-=acc*dt;else t.v*=Math.max(0,1-drag*dt);
 t.v=cl(t.v,-80,mx);t.a+=((rt?1:0)-(lf?1:0))*(d.slip?2.6:2.3)*(hz?hz.turn:1)*dt*cl(t.v/70,-1,1);
 const tvx=Math.cos(t.a)*t.v,tvy=Math.sin(t.a)*t.v;
 if(d.slip){const gp=Math.min(1,3.2*dt);t.vx+=(tvx-t.vx)*gp;t.vy+=(tvy-t.vy)*gp;
  if(Math.hypot(tvx-t.vx,tvy-t.vy)>28&&Math.random()<.6)P.push({x:t.x,y:t.y,vx:(Math.random()-.5)*20,vy:(Math.random()-.5)*20,l:.35,m:.35,c:'148,163,184'});}
 else{t.vx=tvx;t.vy=tvy;}
 t.x+=t.vx*dt;t.y+=t.vy*dt;t.x=cl(t.x,16,W-16);t.y=cl(t.y,16,H-16);
 const spd=Math.hypot(t.vx,t.vy);
 if(spd>4)S.fuel=Math.max(0,S.fuel-(spd/165)*(S.hook?3:2.2)*dt);
 if(d.fuel){const fp=d.fuel;if(t.x>fp.x-8&&t.x<fp.x+fp.w+8&&t.y>fp.y-8&&t.y<fp.y+fp.h+8&&S.fuel<100){
  S.fuel=Math.min(100,S.fuel+48*dt);S.fuelT-=dt;if(S.fuelT<=0){SFX.fuel();S.fuelT=.2;
   P.push({x:t.x+(Math.random()-.5)*16,y:t.y+(Math.random()-.5)*16,vx:0,vy:-30,l:.45,m:.45,c:'52,211,153'});}}}
 if(S.fuel<=0)return end('lost','Out of fuel!');
 if(Math.abs(t.v)>20&&Math.random()<.5)P.push({x:t.x-Math.cos(t.a)*16,y:t.y-Math.sin(t.a)*16,vx:-Math.cos(t.a)*20+(Math.random()-.5)*24,vy:-Math.sin(t.a)*20+(Math.random()-.5)*24,l:.5,m:.5,c:'210,220,240'});
 let bumped=false;
 S.obs.forEach(o=>{if(push(t,14,o.cx,o.y,o.w,o.h)){bumped=true;if(d.slip){t.vx*=.7;t.vy*=.7;}}});
 S.veh.forEach(v=>{if(push(t,14,v.x-24,v.y-11,48,22)){bumped=true;if(d.slip){t.vx*=.6;t.vy*=.6;}if(S.cd<=0){S.score=Math.max(0,S.score-25);S.cd=1;S.bump=1;SFX.bump();}}});
 if(S.hook){const a=S.hook,z=SZ[a.sz];let dx=t.x-a.x,dy=t.y-a.y,d=Math.hypot(dx,dy)||1;a.x=t.x-dx/d*z.rope;a.y=t.y-dy/d*z.rope;a.a=Math.atan2(dy,dx);
  S.obs.forEach(o=>{if(push(a,z.rad,o.cx,o.y,o.w,o.h))bumped=true;});a.x=cl(a.x,z.rad+2,W-z.rad-2);a.y=cl(a.y,z.rad+2,H-z.rad-2);}
 if(bumped){if(S.combo>0){S.hint='BUMP! COMBO RESET';S.hintT=1.6;}S.combo=0;if(S.cd<=0){S.cd=.7;SFX.bump();}}
 const blockers=[[t.x,t.y,16],...S.ac.filter(a=>!a.park).map(a=>[a.x,a.y,SZ[a.sz].rad])];S.maxStop=0;
 S.veh.forEach(v=>{const dir=Math.sign(v.s),lx=dir>0?v.x+24:v.x-24-55;
  const blk=blockers.some(b=>hit(b[0],b[1],b[2],lx,v.y-13,55,26));
  if(blk)v.stop+=dt;else{v.stop=Math.max(0,v.stop-dt*2);v.x+=v.s*dt;if(v.x>W+60)v.x=-60;if(v.x<-60)v.x=W+60;}
  S.maxStop=Math.max(S.maxStop,v.stop);});
 if(S.maxStop>4)end('lost','Traffic blocked too long!');else if(S.maxStop>2.5){warnT-=dt;if(warnT<=0){SFX.warn();warnT=.5;}}
 if(d.emg){
  if(!S.emg){S.emgNext-=dt;if(S.emgNext<=0){const li=Math.floor(Math.random()*d.lanes.length),l=d.lanes[li],dir=Math.sign(l.s);
   S.emg={li,y:l.y,dir,x:dir>0?18:W-18,wait:5,run:false};S.sirenT=0;S.sirenHi=true;}}
  else{const em=S.emg;S.sirenT-=dt;if(S.sirenT<=0){SFX.siren(S.sirenHi);S.sirenHi=!S.sirenHi;S.sirenT=.28;}
   if(!em.run){em.wait-=dt;if(em.wait<=0){if(laneBlocked(em.y))return end('lost','Emergency lane not cleared in 5s!');em.run=true;em.x=em.dir>0?-32:W+32;}}
   else{em.x+=em.dir*380*dt;
    if(hit(t.x,t.y,14,em.x-28,em.y-12,56,24)||S.ac.some(a=>!a.park&&hit(a.x,a.y,SZ[a.sz].rad-2,em.x-28,em.y-12,56,24)))return end('lost','Blocked emergency vehicle!');
    if(em.x>W+60||em.x<-60){S.emg=null;S.emgNext=16+Math.random()*10;}}
  }
 }
}
function cut(x,y,r,a){const g=lctx.createRadialGradient(x,y,r*.15,x,y,r);g.addColorStop(0,'rgba(0,0,0,'+(a||1)+')');g.addColorStop(1,'rgba(0,0,0,0)');lctx.fillStyle=g;lctx.beginPath();lctx.arc(x,y,r,0,7);lctx.fill();}
function rr(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function plane(a,col,ghost){const z=SZ[a.sz];ctx.save();ctx.translate(a.x,a.y);ctx.rotate(a.a);ctx.scale(z.sc,z.sc);ctx.fillStyle='#0007';ctx.beginPath();ctx.ellipse(6,9,52,11,0,0,7);ctx.fill();ctx.globalAlpha=ghost?.9:1;
 ctx.fillStyle='#cbd5e1';ctx.beginPath();ctx.moveTo(6,-6);ctx.lineTo(-14,-48);ctx.lineTo(-27,-48);ctx.lineTo(-12,-6);ctx.moveTo(6,6);ctx.lineTo(-14,48);ctx.lineTo(-27,48);ctx.lineTo(-12,6);
 ctx.moveTo(-38,-4);ctx.lineTo(-48,-20);ctx.lineTo(-54,-20);ctx.lineTo(-46,-4);ctx.moveTo(-38,4);ctx.lineTo(-48,20);ctx.lineTo(-54,20);ctx.lineTo(-46,4);ctx.fill();
 if(a.sz==='l'){ctx.fillStyle='#475569';ctx.fillRect(-10,-32,12,7);ctx.fillRect(-10,25,12,7);ctx.fillRect(-4,-18,14,7);ctx.fillRect(-4,11,14,7);}
 else if(a.sz==='m'){ctx.fillStyle='#475569';ctx.fillRect(-6,-24,11,6);ctx.fillRect(-6,18,11,6);}
 ctx.fillStyle='#f1f5f9';rr(-52,a.sz==='l'?-10:-8,100,a.sz==='l'?20:16,8);ctx.fill();ctx.fillStyle=col;ctx.fillRect(-34,-3,60,6);
 ctx.beginPath();ctx.arc(40,0,4,0,7);ctx.fill();ctx.restore();ctx.globalAlpha=1;}
function draw(){
 const d=S.d,t=S.tug;
 const bg=ctx.createLinearGradient(0,0,0,H);if(d.night){bg.addColorStop(0,'#090d1c');bg.addColorStop(1,'#050811');}else if(d.weather){bg.addColorStop(0,'#1b2538');bg.addColorStop(1,'#101726');}else if(Li){bg.addColorStop(0,'#2d2347');bg.addColorStop(1,'#141a2e');}else{bg.addColorStop(0,'#26335a');bg.addColorStop(1,'#192238');}ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
 ctx.strokeStyle=d.night?'#131b2e':'#202a40';ctx.lineWidth=1;for(let x=0;x<W;x+=40){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}
 for(let y=0;y<H;y+=40){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
 ctx.fillStyle=d.night?'#070b15':'#0f1524';ctx.fillRect(0,0,W,GY+GH+22);ctx.fillStyle='#2b3555';ctx.fillRect(0,GY+GH+22,W,4);
 for(let x=10;x<W;x+=34){ctx.fillStyle=d.night?'#fbbf24':Li?'#fde68a':'#7dd3fc';ctx.globalAlpha=d.night?.7+.3*Math.sin(clock*3+x):.55+.25*Math.sin(x);ctx.fillRect(x,4,22,8);}ctx.globalAlpha=1;ctx.fillStyle='#fbbf2455';ctx.fillRect(0,GY+GH+27,W,2);
 // lanes
 d.lanes.forEach(l=>{ctx.fillStyle=d.night?'#151c2e':'#232c44';ctx.fillRect(0,l.y-26,W,52);ctx.fillStyle='#ffffff22';ctx.fillRect(0,l.y-26,W,2);ctx.fillRect(0,l.y+24,W,2);ctx.strokeStyle='#fbbf2466';ctx.setLineDash([16,14]);ctx.lineWidth=2;
  ctx.beginPath();ctx.moveTo(0,l.y);ctx.lineTo(W,l.y);ctx.stroke();ctx.setLineDash([]);});
 // gates
 d.gates.forEach((g,i)=>{const a=S.ac[i],near=S.hook===a&&a.x>g&&a.x<g+GW&&a.y>GY&&a.y<GY+GH+25;
  const diff=near?angDiff(a.a,-Math.PI/2):9,ok=near&&diff<=.62,perf=near&&diff<=.14;
  const gc=near?(!ok?'#f87171':perf?'#fbbf24':COL[i]):COL[i];
  ctx.fillStyle=gc+(near?'44':'18');rr(g,GY,GW,GH,10);ctx.fill();ctx.strokeStyle=gc;ctx.lineWidth=near?3:1.5;ctx.setLineDash(near?[]:[8,6]);ctx.stroke();ctx.setLineDash([]);
  if(!a.park){ctx.strokeStyle=gc+'aa';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(g+GW/2-9,GY+20);ctx.lineTo(g+GW/2,GY+10);ctx.lineTo(g+GW/2+9,GY+20);ctx.stroke();}
  ctx.fillStyle=gc;ctx.font='700 13px system-ui';ctx.textAlign='center';
  ctx.fillText(near?(!ok?'TURN NOSE UP':perf?'PERFECT! SPACE':'SPACE TO PARK'):'GATE '+LET[i],g+GW/2,GY+GH+14);});
 // refuel station
 if(d.fuel){const fp=d.fuel,on=t.x>fp.x-8&&t.x<fp.x+fp.w+8&&t.y>fp.y-8&&t.y<fp.y+fp.h+8;
  ctx.fillStyle=on?'rgba(34,197,94,.28)':'rgba(16,185,129,.12)';rr(fp.x,fp.y,fp.w,fp.h,10);ctx.fill();
  ctx.strokeStyle=on?'#4ade80':'#22c55e';ctx.lineWidth=on?2.5:1.5;ctx.setLineDash(on?[]:[5,4]);ctx.stroke();ctx.setLineDash([]);
  ctx.fillStyle='#4ade80';ctx.fillRect(fp.x+fp.w/2-9,fp.y+15,18,22);ctx.fillStyle='#0f172a';ctx.fillRect(fp.x+fp.w/2-5,fp.y+19,10,8);
  ctx.font='700 11px system-ui';ctx.textAlign='center';ctx.fillStyle='#4ade80';ctx.fillText('FUEL',fp.x+fp.w/2,fp.y+54);}
 // obstacles
 S.obs.forEach(o=>{ctx.fillStyle='#ef4444';rr(o.cx,o.y,o.w,o.h,4);ctx.fill();ctx.fillStyle='#fff';
  for(let k=0;k<Math.max(o.w,o.h);k+=18){ctx.fillRect(o.w>o.h?o.cx+k:o.cx,o.w>o.h?o.y:o.y+k,o.w>o.h?9:o.w,o.w>o.h?o.h:9);}});
 // vehicles
 S.veh.forEach(v=>{if(d.night||d.weather){const dir=Math.sign(v.s);ctx.fillStyle='rgba(254,240,138,.12)';ctx.beginPath();ctx.moveTo(v.x+dir*22,v.y);ctx.lineTo(v.x+dir*95,v.y-22);ctx.lineTo(v.x+dir*95,v.y+22);ctx.closePath();ctx.fill();}
  ctx.fillStyle=v.stop>0?'#fb923c':'#e2e8f0';rr(v.x-24,v.y-11,48,22,5);ctx.fill();ctx.fillStyle='#334155';ctx.fillRect(v.x+(v.s>0?10:-18),v.y-7,8,14);});
 // emergency vehicle
 if(S.emg){const em=S.emg,fl=Math.sin(clock*16)>0;
  if(d.night||d.weather){ctx.fillStyle='rgba(254,240,138,.18)';ctx.beginPath();ctx.moveTo(em.x+em.dir*26,em.y);ctx.lineTo(em.x+em.dir*135,em.y-30);ctx.lineTo(em.x+em.dir*135,em.y+30);ctx.closePath();ctx.fill();}
  ctx.fillStyle='#dc2626';rr(em.x-28,em.y-12,56,24,6);ctx.fill();ctx.fillStyle='#fff';ctx.fillRect(em.x-22,em.y-2,44,4);
  ctx.fillStyle='#1e293b';ctx.fillRect(em.x+(em.dir>0?12:-20),em.y-8,8,16);
  ctx.fillStyle=fl?'#ef4444':'#3b82f6';ctx.beginPath();ctx.arc(em.x-2,em.y-4,4,0,7);ctx.fill();
  ctx.fillStyle=fl?'#3b82f6':'#ef4444';ctx.beginPath();ctx.arc(em.x-2,em.y+4,4,0,7);ctx.fill();}
 // aircraft
 S.ac.forEach(a=>plane(a,COL[a.id],a.park));
 if(S.hook){const hs=SZ[S.hook.sz];ctx.strokeStyle='#fbbf24';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(S.hook.x+Math.cos(S.hook.a)*40*hs.sc,S.hook.y+Math.sin(S.hook.a)*40*hs.sc);ctx.lineTo(t.x,t.y);ctx.stroke();}
 else if(S.state==='play'){S.ac.forEach(a=>{const z=SZ[a.sz];if(!a.park&&Math.hypot(a.x-t.x,a.y-t.y)<72+z.rad){ctx.strokeStyle='#fbbf24';ctx.lineWidth=2;ctx.setLineDash([5,5]);ctx.beginPath();ctx.arc(a.x,a.y,z.rad+6,0,7);ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#fde68a';ctx.font='700 10px system-ui';ctx.textAlign='center';ctx.fillText(z.name.toUpperCase(),a.x,a.y+z.rad+18);}});}
 P.forEach(q=>{ctx.fillStyle='rgba('+q.c+','+(q.l/q.m)+')';ctx.beginPath();ctx.arc(q.x,q.y,3,0,7);ctx.fill();});
 // tug & headlights
 if(d.night||d.weather){ctx.save();ctx.translate(t.x,t.y);ctx.rotate(t.a);const hg=ctx.createLinearGradient(14,0,185,0);hg.addColorStop(0,'rgba(254,249,195,.28)');hg.addColorStop(1,'rgba(254,249,195,0)');ctx.fillStyle=hg;ctx.beginPath();ctx.moveTo(14,-8);ctx.lineTo(185,-56);ctx.lineTo(185,56);ctx.lineTo(14,8);ctx.closePath();ctx.fill();ctx.restore();}
 ctx.save();ctx.translate(t.x,t.y);ctx.rotate(t.a);ctx.fillStyle='#0007';rr(-13,-6,32,20,5);ctx.fill();ctx.fillStyle='#fbbf24';rr(-16,-10,32,20,5);ctx.fill();ctx.fillStyle=Math.sin(clock*10)>0?'#f97316':'#7c2d12';ctx.beginPath();ctx.arc(-8,0,3,0,7);ctx.fill();ctx.fillStyle='#1e293b';ctx.fillRect(2,-7,8,14);ctx.fillStyle='#fff';ctx.fillRect(14,-8,3,4);ctx.fillRect(14,4,3,4);ctx.restore();
 // night darkness & fog visibility mask
 if(d.night||d.weather){
  lctx.globalCompositeOperation='source-over';lctx.clearRect(0,0,W,H);
  lctx.fillStyle=d.night&&d.weather?'rgba(2,6,16,.89)':d.night?'rgba(3,6,18,.86)':'rgba(18,28,46,.76)';
  lctx.fillRect(0,0,W,H);lctx.globalCompositeOperation='destination-out';
  const r0=d.night&&d.weather?125:d.night?150:162;
  cut(t.x,t.y,r0,1);cut(t.x+Math.cos(t.a)*115,t.y+Math.sin(t.a)*115,d.night&&d.weather?105:130,.92);
  d.gates.forEach(g=>cut(g+GW/2,GY+GH/2,75,.55));
  if(d.fuel)cut(d.fuel.x+d.fuel.w/2,d.fuel.y+d.fuel.h/2,72,.75);
  S.ac.forEach(a=>cut(a.x,a.y,S.hook===a?72:46,S.hook===a?.72:.48));
  S.veh.forEach(v=>cut(v.x+Math.sign(v.s)*42,v.y,64,.62));
  if(S.emg){cut(S.emg.x,S.emg.y,95,.9);cut(S.emg.x+S.emg.dir*75,S.emg.y,75,.75);}
  if(d.night)d.lanes.forEach(l=>{for(let x=24;x<W;x+=48){cut(x,l.y-25,22,.42);cut(x,l.y+25,22,.42);}});
  lctx.globalCompositeOperation='source-over';ctx.drawImage(lcv,0,0);
 }
 // runway lights glowing through night
 if(d.night){
  d.lanes.forEach(l=>{for(let x=24;x<W;x+=48){const p=.65+.35*Math.sin(clock*4+x*.1);ctx.fillStyle=x%96===24?'rgba(56,189,248,'+p+')':'rgba(251,191,36,'+p+')';
   ctx.beginPath();ctx.arc(x,l.y-25,2.2,0,7);ctx.arc(x,l.y+25,2.2,0,7);ctx.fill();}});
  d.gates.forEach((g,i)=>{for(let k=0;k<3;k++){const p=.4+.6*Math.max(0,Math.sin(clock*6-k*1.2));ctx.fillStyle=COL[i];ctx.globalAlpha=p;
   ctx.beginPath();ctx.arc(g+12,GY+GH-k*28,2.5,0,7);ctx.arc(g+GW-12,GY+GH-k*28,2.5,0,7);ctx.fill();}});
  if(d.fuel){const fp=d.fuel;ctx.fillStyle='#4ade80';ctx.globalAlpha=.65+.35*Math.sin(clock*5);
   [[fp.x+5,fp.y+5],[fp.x+fp.w-5,fp.y+5],[fp.x+5,fp.y+fp.h-5],[fp.x+fp.w-5,fp.y+fp.h-5]].forEach(p=>{ctx.beginPath();ctx.arc(p[0],p[1],2.4,0,7);ctx.fill();});}
  S.ac.forEach(a=>{if(a.park)return;ctx.fillStyle=Math.sin(clock*7+a.id)>0?'#f87171':'#4ade80';ctx.beginPath();ctx.arc(a.x,a.y,2.2,0,7);ctx.fill();});
  ctx.globalAlpha=1;
 }
 // rain & fog wisps
 if(d.weather){
  ctx.strokeStyle='rgba(186,230,253,.32)';ctx.lineWidth=1.2;ctx.beginPath();
  RAIN.forEach(r=>{ctx.moveTo(r.x,r.y);ctx.lineTo(r.x-r.l*.32,r.y+r.l);});ctx.stroke();
  for(let k=0;k<5;k++){const fx=((clock*(22+k*7)+k*210)%(W+260))-130,fy=140+k*78;
   const fg=ctx.createRadialGradient(fx,fy,15,fx,fy,135);fg.addColorStop(0,'rgba(203,213,225,.09)');fg.addColorStop(1,'rgba(203,213,225,0)');
   ctx.fillStyle=fg;ctx.beginPath();ctx.arc(fx,fy,135,0,7);ctx.fill();}
 }
 // flashing emergency lane warning
 if(S.emg){const em=S.emg,fl=Math.sin(clock*16)>0;
  ctx.fillStyle=fl?'rgba(239,68,68,.24)':'rgba(59,130,246,.24)';ctx.fillRect(0,em.y-26,W,52);
  ctx.strokeStyle=fl?'#f87171':'#60a5fa';ctx.lineWidth=2;ctx.setLineDash([14,10]);
  ctx.beginPath();ctx.moveTo(0,em.y-26);ctx.lineTo(W,em.y-26);ctx.moveTo(0,em.y+26);ctx.lineTo(W,em.y+26);ctx.stroke();ctx.setLineDash([]);
  ctx.fillStyle=fl?'rgba(254,202,202,.7)':'rgba(191,219,254,.7)';ctx.font='800 15px system-ui';ctx.textAlign='center';
  const ch=em.dir>0?'>>>':'<<<';for(let x=((clock*140*em.dir)%160+160)%160;x<W;x+=160)ctx.fillText(ch,x,em.y+5);
  ctx.fillStyle=fl?'rgba(239,68,68,.95)':'rgba(37,99,235,.95)';
  const msg=em.run?'EMERGENCY CROSSING LANE '+(em.li+1)+'!':'EMERGENCY IN LANE '+(em.li+1)+' - CLEAR IN '+Math.max(0,em.wait).toFixed(1)+'s!';
  ctx.font='800 13px system-ui';const ew=ctx.measureText(msg).width+32;rr(W/2-ew/2,4,ew,24,12);ctx.fill();
  ctx.strokeStyle='#fff';ctx.lineWidth=1.5;ctx.stroke();ctx.fillStyle='#fff';ctx.fillText(msg,W/2,20);
  if(!em.run&&em.wait<2.5&&laneBlocked(em.y)&&fl){ctx.strokeStyle='rgba(239,68,68,.65)';ctx.lineWidth=8;ctx.strokeRect(4,4,W-8,H-8);}
 }
 // HUD
 ctx.fillStyle='#0009';rr(10,H-46,W-20,36,10);ctx.fill();ctx.textAlign='left';ctx.fillStyle='#e8ecf8';ctx.font='600 13px system-ui';
 ctx.fillText('L'+(Li+1)+'/'+LV.length+' '+d.name,22,H-23);
 const clk=d.time?Math.max(0,d.time-S.t):S.t;ctx.textAlign='center';ctx.fillStyle=d.time&&clk<15?'#f87171':'#e8ecf8';
 ctx.fillText((d.time?'TIME LEFT ':'TIME ')+clk.toFixed(1)+'s',242,H-23);
 ctx.fillStyle='#fbbf24';ctx.fillText('SCORE '+S.score,348,H-23);
 ctx.fillStyle='#e8ecf8';ctx.fillText('PARKED '+S.ac.filter(a=>a.park).length+'/'+S.ac.length,445,H-23);
 const f=cl(S.fuel/100,0,1);ctx.textAlign='right';ctx.font='11px system-ui';ctx.fillStyle=f<.25&&Math.sin(clock*12)>0?'#f87171':'#8c97b5';ctx.fillText('FUEL',542,H-23);
 ctx.fillStyle='#26304a';rr(550,H-31,96,10,5);ctx.fill();ctx.fillStyle=f<.25?'#ef4444':f<.5?'#fbbf24':'#34d399';rr(550,H-31,Math.max(2,96*f),10,5);ctx.fill();
 ctx.textAlign='center';ctx.font='700 12px system-ui';ctx.fillStyle=S.combo>1?'#fbbf24':S.combo?'#94a3b8':'#475569';ctx.fillText('COMBO x'+S.combo,686,H-23);
 ctx.textAlign='right';ctx.font='11px system-ui';ctx.fillStyle='#8c97b5';ctx.fillText('TRAFFIC BLOCK',812,H-23);
 const m=cl((S.maxStop||0)/4,0,1);ctx.fillStyle='#26304a';rr(W-140,H-31,110,10,5);ctx.fill();ctx.fillStyle=m>.7?'#ef4444':m>.4?'#fbbf24':'#34d399';rr(W-140,H-31,Math.max(2,110*m),10,5);ctx.fill();
 if(S.flash>0){ctx.fillStyle='rgba(52,211,153,'+S.flash*.18+')';ctx.fillRect(0,0,W,H);}
 if(!menu&&S.state==='play'&&S.t<4&&!S.emg){const a=cl((4-S.t)/.8,0,1);ctx.save();ctx.globalAlpha=a;ctx.font='600 13px system-ui';
  const tw=ctx.measureText(d.obj).width+28;ctx.fillStyle='rgba(10,14,23,.86)';rr(W/2-tw/2,4,tw,22,11);ctx.fill();
  ctx.strokeStyle='#fbbf2488';ctx.lineWidth=1;ctx.stroke();ctx.fillStyle='#fde68a';ctx.textAlign='center';ctx.fillText(d.obj,W/2,19);ctx.restore();}
 if(!menu&&S.state==='play'&&S.hintT>0){const a=cl(S.hintT/.5,0,1),gd=S.hint.includes('+');ctx.save();ctx.globalAlpha=a;ctx.font='700 13px system-ui';
  const hw=ctx.measureText(S.hint).width+28;ctx.fillStyle=gd?'rgba(20,83,45,.92)':'rgba(127,29,29,.92)';rr(W/2-hw/2,H-76,hw,24,12);ctx.fill();
  ctx.strokeStyle=gd?'#fbbf24':'#f87171';ctx.lineWidth=1.5;ctx.stroke();ctx.fillStyle=gd?'#fde68a':'#fecaca';ctx.textAlign='center';ctx.fillText(S.hint,W/2,H-60);ctx.restore();}
 // overlay
 if(menu){drawMenu();}else if(S.state==='pause'){ctx.fillStyle='#000a';ctx.fillRect(0,0,W,H);ctx.textAlign='center';ctx.fillStyle='#fbbf24';ctx.font='700 34px system-ui';ctx.fillText('PAUSED',W/2,250);ctx.fillStyle='#8c97b5';ctx.font='13px system-ui';ctx.fillText('Press P or tap to resume',W/2,280);}else if(S.state!=='play'){ctx.fillStyle='#000b';ctx.fillRect(0,0,W,H);ctx.textAlign='center';
  const c=S.state==='won'?'#34d399':S.state==='lost'?'#f87171':'#fbbf24';ctx.fillStyle=c;ctx.font='700 34px system-ui';
  ctx.fillText(S.state==='ready'?'LEVEL '+(Li+1)+': '+d.name.toUpperCase():S.state==='won'?'WELL TOWED!':'SHIFT FAILED',W/2,205);
  ctx.fillStyle='#e8ecf8';ctx.font='600 16px system-ui';
  ctx.fillText(S.state==='ready'?d.obj:S.msg,W/2,242);
  if(S.state==='ready'){ctx.fillStyle='#cbd5e1';ctx.font='14px system-ui';ctx.fillText(d.tip,W/2,270);}
  ctx.fillStyle='#8c97b5';ctx.font='13px system-ui';ctx.fillText(S.state==='won'?'Final score '+S.score+' - press Enter':'Press Enter or the button to '+(S.state==='lost'?'retry':'begin'),W/2,S.state==='ready'?302:278);}
 document.getElementById('go').textContent=S.state==='play'?'Playing':S.state==='won'?(Li+1<LV.length?'Next Level':'Play Again'):S.state==='lost'?'Retry':'Start';
}
function advance(){if(menu){load(0);S.state='play';menu=false;return;}if(S.state==='pause'){pause();return;}if(S.state==='ready')S.state='play';else if(S.state==='lost')load(Li,true);else if(S.state==='won'){Li+1<LV.length?load(Li+1,true):load(0);}}
let menu=true,P=[],warnT=0,AC=null,eng=null,eg=null,muted=false,best=Array(LV.length).fill(0);
try{best=JSON.parse(localStorage.getItem('tugBest'))||best;}catch(e){}best=Array.from({length:LV.length},(_,i)=>(best[i]||0));
function saveBest(){if(S.score>(best[Li]||0)){best[Li]=S.score;try{localStorage.setItem('tugBest',JSON.stringify(best));}catch(e){}}}
function sparkle(x,y){for(let i=0;i<30;i++){const an=Math.random()*6.28,sp=40+Math.random()*120;P.push({x,y,vx:Math.cos(an)*sp,vy:Math.sin(an)*sp,l:.8,m:.8,c:'251,191,36'});}}
function aud(){if(AC){if(AC.state==='suspended')AC.resume();return;}try{AC=new(window.AudioContext||window.webkitAudioContext)();eng=AC.createOscillator();eg=AC.createGain();eng.type='sawtooth';eng.frequency.value=50;eg.gain.value=0;eng.connect(eg);eg.connect(AC.destination);eng.start();}catch(e){AC=null;}}
function tone(f,d,ty,vol,sl){if(!AC||muted)return;const o=AC.createOscillator(),g=AC.createGain(),n=AC.currentTime;o.type=ty||'square';o.frequency.setValueAtTime(f,n);if(sl)o.frequency.exponentialRampToValueAtTime(sl,n+d);g.gain.setValueAtTime(vol||.08,n);g.gain.exponentialRampToValueAtTime(.001,n+d);o.connect(g);g.connect(AC.destination);o.start();o.stop(n+d);}
const seq=(fs,d,ty,v,gap)=>fs.forEach((f,i)=>setTimeout(()=>tone(f,d,ty,v),i*gap));
const SFX={hook:()=>tone(520,.08,'square',.07),free:()=>tone(320,.1,'square',.07),bump:()=>tone(140,.25,'sawtooth',.12,50),park:()=>seq([523,659,784,1047],.18,'triangle',.1,90),warn:()=>tone(880,.12,'square',.05),siren:hi=>tone(hi?760:540,.24,'sawtooth',.055,hi?920:470),fuel:()=>tone(660,.07,'triangle',.06,820),win:()=>setTimeout(()=>seq([392,523,659,784],.25,'triangle',.1,140),500),lose:()=>tone(300,.7,'sawtooth',.1,60)};
function hum(){const on=!muted&&!menu&&S.state==='play',spd=Math.hypot(S.tug.vx||0,S.tug.vy||0)||Math.abs(S.tug.v);eg.gain.value=on?.012+.03*spd/165:0;eng.frequency.value=45+spd*.5;}
function mute(){muted=!muted;document.getElementById('mu').textContent='Sound: '+(muted?'Off':'On');}
function pause(){if(S.state==='play')S.state='pause';else if(S.state==='pause')S.state='play';}
const CARDS=LV.map((_,i)=>({x:i<3?45+i*295:195+(i-3)*295,y:175+Math.floor(i/3)*150,w:275,h:130}));
function drawMenu(){ctx.fillStyle='#000d';ctx.fillRect(0,0,W,H);ctx.textAlign='center';ctx.fillStyle='#fbbf24';ctx.font='800 44px system-ui';ctx.fillText('AIRPORT TUG',W/2,95);
 ctx.fillStyle='#8c97b5';ctx.font='15px system-ui';ctx.fillText('Move aircraft to gates without blocking other traffic',W/2,128);
 CARDS.forEach((c,i)=>{const cc=i===LV.length-1?'#f87171':COL[i%4];ctx.fillStyle='#141c30';rr(c.x,c.y,c.w,c.h,14);ctx.fill();ctx.strokeStyle=cc;ctx.lineWidth=2;ctx.stroke();
  ctx.fillStyle=cc;ctx.font='700 13px system-ui';ctx.fillText('LEVEL '+(i+1)+(i===LV.length-1?' FINALE':''),c.x+c.w/2,c.y+28);
  ctx.fillStyle='#e8ecf8';ctx.font='700 18px system-ui';ctx.fillText(LV[i].name,c.x+c.w/2,c.y+56);
  ctx.fillStyle='#8c97b5';ctx.font='12px system-ui';ctx.fillText(LV[i].ac.length+' aircraft - '+(LV[i].time?LV[i].time+'s countdown':'no time limit'),c.x+c.w/2,c.y+82);
  ctx.fillText('Best: '+(best[i]||'-')+'   -   tap to play',c.x+c.w/2,c.y+108);});
 ctx.fillStyle='#8c97b5';ctx.font='13px system-ui';ctx.fillText('Arrows/WASD drive - Space hook - P pause - M sound - Enter quick start',W/2,500);}
function loop(n){const dt=Math.min(.05,(n-last)/1000);last=n;update(dt);draw();if(eg&&AC)hum();requestAnimationFrame(loop);}
const K=e=>e.key.length>1?e.key:e.key.toLowerCase();
addEventListener('keydown',e=>{const k=K(e);keys[k]=true;aud();
 if(k===' '){e.preventDefault();if(!e.repeat)toggleHook();}else if(k==='Enter')advance();else if(k==='r')load(Li);else if(k==='p')pause();else if(k==='m')mute();
 if(k.startsWith('Arrow'))e.preventDefault();});
addEventListener('keyup',e=>delete keys[K(e)]);
document.querySelectorAll('[data-k]').forEach(b=>{const k={left:'ArrowLeft',right:'ArrowRight',up:'ArrowUp',down:'ArrowDown'}[b.dataset.k];
 const on=e=>{e.preventDefault();keys[k]=true;b.classList.add('on');},off=()=>{delete keys[k];b.classList.remove('on');};
 b.addEventListener('pointerdown',on);['pointerup','pointerleave','pointercancel'].forEach(t=>b.addEventListener(t,off));});
document.getElementById('go').onclick=advance;document.getElementById('hb').onclick=toggleHook;
document.getElementById('hk').addEventListener('pointerdown',e=>{e.preventDefault();toggleHook();});
document.getElementById('rs').onclick=()=>load(Li);document.getElementById('ps').onclick=pause;document.getElementById('mu').onclick=mute;document.getElementById('mn').onclick=()=>{menu=true;load(Li);};
cv.addEventListener('pointerdown',e=>{aud();if(menu){const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*W/r.width,y=(e.clientY-r.top)*H/r.height;CARDS.forEach((c,i)=>{if(x>c.x&&x<c.x+c.w&&y>c.y&&y<c.y+c.h){load(i);S.state='play';menu=false;}});return;}if(S.state==='pause')pause();else if(S.state!=='play')advance();});
load(0);requestAnimationFrame(loop);
</script></body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    for port in range(8774, 8790):
        try:
            srv = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No free port found.")
    url = f"http://127.0.0.1:{port}"
    print(f"Airport Tug running at {url}  (Ctrl+C to quit)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == "__main__":
    main()