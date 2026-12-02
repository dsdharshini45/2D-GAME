#!/usr/bin/env python3
"""G0686: Granary Micrometer - run `python granary_micrometer.py` (Python 3.8+, no installs)."""
import http.server, socketserver, threading, webbrowser

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Granary Micrometer</title>
<style>
:root{--bg:#0b0f1a;--card:#141a2b;--line:#26304a;--txt:#e8ecf8;--mut:#8c97b5;--acc:#5eead4}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;background:radial-gradient(circle at 50% 0,#17203a,var(--bg));color:var(--txt);
font-family:Inter,system-ui,Segoe UI,Roboto,sans-serif;display:flex;flex-direction:column;align-items:center;padding:12px;gap:10px}
header{width:100%;max-width:960px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px}
h1{font-size:clamp(16px,3vw,22px);margin:0}h1 span{color:var(--acc)}
.tag{font-size:12px;color:var(--mut)}
#wrap{width:100%;max-width:960px;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--card);box-shadow:0 10px 40px #0008}
canvas{display:block;width:100%;height:auto;touch-action:none;cursor:pointer}
.bar{width:100%;max-width:960px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
button{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:10px 16px;font-size:14px;cursor:pointer;transition:.15s}
button:hover{border-color:var(--acc)}button:active{transform:scale(.96)}
button.p{background:var(--acc);color:#04201c;border-color:var(--acc);font-weight:600}
.help{max-width:960px;font-size:12.5px;color:var(--mut);text-align:center;line-height:1.6}
kbd{background:#1d2540;border:1px solid var(--line);border-radius:5px;padding:1px 6px;color:var(--txt)}
</style></head><body>
<header><h1>G0686 &middot; <span>Granary Micrometer</span></h1><div class="tag">Space &middot; Medium &middot; Dial-driven</div></header>
<div id="wrap"><canvas id="c" width="1920" height="1080"></canvas></div>
<div class="bar">
<button id="bl">&#9664; Dial</button><button id="br">Dial &#9654;</button>
<button id="go" class="p">Release Marble</button><button id="rs">Restart</button>
</div>
<div class="help">Select a micrometer (click / <kbd>1</kbd>-<kbd>5</kbd> / <kbd>Tab</kbd>), turn it with <kbd>&larr;</kbd><kbd>&rarr;</kbd> or <kbd>A</kbd><kbd>D</kbd>, mouse wheel or drag (hold <kbd>Shift</kbd> for fine).
Match every bridge to its target, press <kbd>Space</kbd> to release the marble, pass barriers only when the phase light matches their colour, and dodge the clogged hoppers. <kbd>R</kbd> restarts.</div>
<script>
const cv=document.getElementById('c'),ctx=cv.getContext('2d'),W=960,H=540;ctx.scale(2,2);
const COL=['#f87171','#fbbf24','#22d3ee'],NAME=['RED','AMBER','CYAN'],PH=2.2,R=11;
const LV=[
 {name:'Tutorial Room',tol:.3,exit:910,ys:[120,190,260],
  b:[{x:250,w:120,t:4.2},{x:560,w:120,t:6.4}],bar:[{x:440,c:0}],hop:[]},
 {name:'Silo Steps',tol:.25,exit:910,ys:[120,175,230,285],
  b:[{x:190,w:110,t:3.4},{x:410,w:110,t:6.1},{x:630,w:110,t:4.8}],bar:[{x:340,c:0},{x:565,c:2}],hop:[]},
 {name:'Auger Alley',tol:.2,exit:915,ys:[110,165,220,275],
  b:[{x:170,w:100,t:5.2},{x:390,w:100,t:2.8},{x:610,w:100,t:7.4}],bar:[{x:330,c:1},{x:550,c:2}],
  hop:[{x:440,cy:165,a:45,s:2.2,p:0},{x:660,cy:220,a:45,s:2.6,p:1.5}]},
 {name:'Phase Shift',tol:.15,exit:915,ys:[100,150,200,250,300],
  b:[{x:150,w:90,t:3.1},{x:330,w:90,t:6.7},{x:510,w:90,t:4.4},{x:690,w:90,t:8.2}],
  bar:[{x:285,c:2},{x:465,c:0},{x:645,c:1}],
  hop:[{x:375,cy:150,a:40,s:1.8,p:0},{x:735,cy:250,a:40,s:2.1,p:2}]},
 {name:'Grand Finale',tol:.12,exit:915,ys:[90,128,166,204,242,280],
  b:[{x:110,w:70,t:3.6},{x:255,w:70,t:7.1},{x:400,w:70,t:2.4},{x:545,w:70,t:8.5},{x:690,w:70,t:5.3}],
  bar:[{x:215,c:0},{x:360,c:1},{x:505,c:2},{x:650,c:0}],
  hop:[{x:290,cy:128,a:34,s:2.2,p:0},{x:580,cy:204,a:34,s:2,p:2.4}]}];
const stars=Array.from({length:90},()=>({x:Math.random()*W,y:Math.random()*360,r:Math.random()*1.4+.3,p:Math.random()*6}));
let L=0,S,keys={},drag=null,last=performance.now(),clock=0;
const cl=(v,a,b)=>Math.max(a,Math.min(b,v));
function load(i){L=i;const d=LV[i];
 S={d,v:d.b.map(b=>cl(b.t+(Math.random()<.5?-1:1)*(1.8+Math.random()*2),.5,9.5)),sel:0,
 m:{x:50,y:d.ys[0],vy:0,fall:false},state:'ready',msg:''};}
const ok=i=>Math.abs(S.v[i]-S.d.b[i].t)<=S.d.tol;
const phase=()=>Math.floor(clock/PH)%3;
function turn(dv){S.v[S.sel]=cl(S.v[S.sel]+dv,0,10);}
function release(){if(S.state==='ready'){S.state='roll';}else if(S.state==='won'){L+1<LV.length?load(L+1):load(0);}else if(S.state==='lost')load(L);}
function lose(t){S.state='lost';S.msg=t;S.m.fall=true;}
function update(dt){
 clock+=dt;const d=S.d,m=S.m,n=d.b.length;
 if(S.state==='ready'||S.state==='roll'){
  const f=(keys.Shift?.3:1.6)*dt;
  if(keys.ArrowLeft||keys.a)turn(-f);if(keys.ArrowRight||keys.d)turn(f);}
 if(m.fall){m.vy+=900*dt;m.y+=m.vy*dt;return;}
 let k=0;d.b.forEach(b=>{if(m.x>b.x+b.w)k++;});
 m.y+=(d.ys[k]-m.y)*Math.min(1,dt*10);
 if(S.state!=='roll')return;
 let sp=95,blocked=false;
 d.bar.forEach(b=>{if(m.x<b.x&&m.x+R>=b.x-6&&phase()!==b.c)blocked=true;});
 if(!blocked)m.x+=sp*dt;
 d.b.forEach((b,i)=>{if(m.x>b.x+8&&m.x<b.x+b.w&&!ok(i))lose('Marble dropped into the gap - bridge not calibrated!');});
 d.hop.forEach(h=>{const hy=h.cy+Math.sin(clock*h.s+h.p)*h.a;
  if(Math.hypot(m.x-h.x,m.y-hy)<R+17)lose('Crushed by a clogged auger hopper!');});
 if(m.x>=d.exit&&S.state==='roll'){S.state='won';S.msg=L+1<LV.length?'Level cleared!':'All silos calibrated - you win!';}
}
function rr(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function draw(){
 const d=S.d,g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#0a1024');g.addColorStop(1,'#101a33');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 stars.forEach(s=>{ctx.globalAlpha=.4+.4*Math.sin(clock+s.p);ctx.fillStyle='#fff';ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,7);ctx.fill();});
 ctx.globalAlpha=1;
 // platforms
 const n=d.b.length;
 for(let k=0;k<=n;k++){const x0=k?d.b[k-1].x+d.b[k-1].w:30,x1=k<n?d.b[k].x:930;
  ctx.fillStyle='#2b3555';rr(x0,d.ys[k]+R,x1-x0,16,4);ctx.fill();
  ctx.fillStyle='#3b4772';ctx.fillRect(x0,d.ys[k]+R,x1-x0,4);}
 // exit
 ctx.fillStyle='#34d399';rr(d.exit,d.ys[n]-30,14,42,4);ctx.fill();
 // bridges
 d.b.forEach((b,i)=>{const len=Math.min(b.w*S.v[i]/b.t,b.w*1.15),good=ok(i);
  ctx.fillStyle=good?'#34d399':'#64748b';rr(b.x,d.ys[i]+R,Math.min(len,b.w),9,3);ctx.fill();
  ctx.fillStyle='#8c97b5';ctx.font='11px system-ui';ctx.textAlign='center';ctx.fillText('B'+(i+1),b.x+b.w/2,d.ys[i]+R+30);});
 // barriers
 d.bar.forEach(b=>{const k=d.b.filter(x=>x.x<b.x).length,open=phase()===b.c;
  ctx.globalAlpha=open?.25:1;ctx.fillStyle=COL[b.c];rr(b.x-4,d.ys[k]-34,8,48,3);ctx.fill();ctx.globalAlpha=1;});
 // hoppers
 d.hop.forEach(h=>{const hy=h.cy+Math.sin(clock*h.s+h.p)*h.a;
  ctx.fillStyle='#78350f';ctx.beginPath();ctx.moveTo(h.x-18,hy-16);ctx.lineTo(h.x+18,hy-16);ctx.lineTo(h.x+8,hy+18);ctx.lineTo(h.x-8,hy+18);ctx.closePath();ctx.fill();
  ctx.strokeStyle='#f59e0b';ctx.lineWidth=2;ctx.stroke();});
 // marble
 const m=S.m,mg=ctx.createRadialGradient(m.x-3,m.y-3,2,m.x,m.y,R);mg.addColorStop(0,'#fff');mg.addColorStop(1,'#5eead4');
 ctx.fillStyle=mg;ctx.beginPath();ctx.arc(m.x,m.y,R,0,7);ctx.fill();
 // HUD
 ctx.textAlign='left';ctx.fillStyle='#e8ecf8';ctx.font='600 16px system-ui';ctx.fillText('Level '+(L+1)+'/'+LV.length+' - '+d.name,16,26);
 ctx.font='12px system-ui';ctx.fillStyle='#8c97b5';ctx.fillText(S.state==='ready'?'Calibrate bridges, then release the marble':S.state==='roll'?'Rolling... keep bridges calibrated':'',16,44);
 for(let i=0;i<3;i++){const on=phase()===i;ctx.globalAlpha=on?1:.25;ctx.fillStyle=COL[i];ctx.beginPath();ctx.arc(W-90+i*30,26,10,0,7);ctx.fill();}
 ctx.globalAlpha=1;ctx.textAlign='right';ctx.fillStyle='#8c97b5';ctx.font='11px system-ui';ctx.fillText('PHASE: '+NAME[phase()],W-16,52);
 // micrometers
 const pw=(W-40-(n-1)*10)/n;
 d.b.forEach((b,i)=>{const x=20+i*(pw+10),y=365,sel=i===S.sel,good=ok(i),cx=x+pw/2,cy=y+88;
  ctx.fillStyle='#141a2b';rr(x,y,pw,160,12);ctx.fill();
  ctx.strokeStyle=sel?'#5eead4':good?'#34d399':'#26304a';ctx.lineWidth=sel?2.5:1.5;ctx.stroke();
  ctx.textAlign='center';ctx.fillStyle='#8c97b5';ctx.font='12px system-ui';ctx.fillText('DIAL '+(i+1)+' - target '+b.t.toFixed(2),cx,y+22);
  ctx.save();ctx.translate(cx,cy);ctx.rotate(S.v[i]*Math.PI/5);
  ctx.fillStyle='#1d2540';ctx.beginPath();ctx.arc(0,0,48,0,7);ctx.fill();ctx.strokeStyle=good?'#34d399':'#5b6b99';ctx.lineWidth=3;ctx.stroke();
  for(let t=0;t<20;t++){ctx.rotate(Math.PI/10);ctx.fillStyle='#8c97b5';ctx.fillRect(-1,-48,2,t%5?6:12);}
  ctx.restore();ctx.fillStyle=good?'#34d399':'#e8ecf8';ctx.font='700 18px ui-monospace,monospace';ctx.fillText(S.v[i].toFixed(2),cx,cy+6);
  ctx.font='11px system-ui';ctx.fillStyle=good?'#34d399':'#f87171';ctx.fillText(good?'CALIBRATED':'OFF by '+Math.abs(S.v[i]-b.t).toFixed(2),cx,y+152);});
 // overlay
 if(S.state==='won'||S.state==='lost'){ctx.fillStyle='#000a';ctx.fillRect(0,0,W,H);ctx.textAlign='center';
  ctx.fillStyle=S.state==='won'?'#34d399':'#f87171';ctx.font='700 32px system-ui';ctx.fillText(S.state==='won'?'YOU WIN':'MARBLE LOST',W/2,230);
  ctx.fillStyle='#e8ecf8';ctx.font='16px system-ui';ctx.fillText(S.msg,W/2,262);
  ctx.fillStyle='#8c97b5';ctx.font='13px system-ui';ctx.fillText(S.state==='won'?(L+1<LV.length?'Press Space for next level':'Press Space to play again'):'Press Space or R to retry',W/2,292);}
}
function loop(t){const dt=Math.min(.05,(t-last)/1000);last=t;update(dt);draw();
 document.getElementById('go').textContent=S.state==='won'?'Next':S.state==='lost'?'Retry':'Release Marble';requestAnimationFrame(loop);}
function pos(e){const r=cv.getBoundingClientRect();return{x:(e.clientX-r.left)*W/r.width,y:(e.clientY-r.top)*H/r.height};}
function pick(p){if(p.y<360)return;const n=S.d.b.length,pw=(W-40-(n-1)*10)/n,i=Math.floor((p.x-20)/(pw+10));if(i>=0&&i<n)S.sel=i;}
cv.addEventListener('pointerdown',e=>{const p=pos(e);pick(p);if(p.y>=360){drag=p.x;cv.setPointerCapture(e.pointerId);}else if(S.state!=='roll')release();});
cv.addEventListener('pointermove',e=>{if(drag===null)return;const p=pos(e);if(S.state==='ready'||S.state==='roll')turn((p.x-drag)/40);drag=p.x;});
cv.addEventListener('pointerup',()=>drag=null);
cv.addEventListener('wheel',e=>{e.preventDefault();turn(e.deltaY<0?.05:-.05);},{passive:false});
addEventListener('keydown',e=>{keys[e.key]=true;const n=S.d.b.length;
 if(e.key===' '){e.preventDefault();release();}
 else if(e.key==='r'||e.key==='R')load(L);
 else if(e.key==='Tab'){e.preventDefault();S.sel=(S.sel+1)%n;}
 else if(+e.key>=1&&+e.key<=n)S.sel=+e.key-1;
 if(e.key.startsWith('Arrow'))e.preventDefault();});
addEventListener('keyup',e=>delete keys[e.key]);
const hold=(id,dir)=>{const b=document.getElementById(id);let iv;
 const st=e=>{e.preventDefault();turn(dir*.1);iv=setInterval(()=>turn(dir*.06),50);},en=()=>clearInterval(iv);
 b.addEventListener('pointerdown',st);['pointerup','pointerleave','pointercancel'].forEach(t=>b.addEventListener(t,en));};
hold('bl',-1);hold('br',1);
document.getElementById('go').onclick=release;document.getElementById('rs').onclick=()=>load(L);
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
    for port in range(8686, 8700):
        try:
            srv = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No free port found.")
    url = f"http://127.0.0.1:{port}"
    print(f"Granary Micrometer running at {url}  (Ctrl+C to quit)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == "__main__":
    main()