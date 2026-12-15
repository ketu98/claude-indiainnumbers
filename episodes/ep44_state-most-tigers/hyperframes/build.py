import json,math,random,subprocess,numpy as np,soundfile as sf
random.seed(7); D=16.6; A='tiger/assets/'
for n,w in (('t1',2700),('mangrove',3000),('t2',1600)):
    subprocess.run(['ffmpeg','-v','error','-y','-i',A+n+'.jpg','-vf',f'scale={w}:-2:flags=lanczos,unsharp=7:7:0.7','-q:v','3',A+n+'_x.jpg'],check=True)
G=json.load(open('/home/claude/claude-indiainnumbers/engine/geo/india_states.json'))
S=34.0; k=math.cos(math.radians(22)); X=lambda lo:(lo-82.8)*k*S+540; Y=lambda la:(22.2-la)*S+860
def path(s): return ''.join('M'+'L'.join(f'{X(a):.1f},{Y(b):.1f}' for a,b in r)+'Z' for r in G[s]['p'] if len(r)>3)
def inside(x,y,rings):
    c=False
    for r in rings:
        j=len(r)-1
        for i in range(len(r)):
            (xi,yi),(xj,yj)=r[i],r[j]
            if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi: c=not c
            j=i
    return c
def dots(s,n):
    R=[[(X(a),Y(b)) for a,b in r] for r in G[s]['p']]; xs=[p[0] for r in R for p in r]; ys=[p[1] for r in R for p in r]
    st=12.0
    while True:
        P=[];row=0;y=min(ys)
        while y<max(ys):
            x=min(xs)+(st/2 if row%2 else 0)
            while x<max(xs):
                q=(x+random.uniform(-.18,.18)*st,y+random.uniform(-.18,.18)*st)
                if inside(*q,R): P.append(q)
                x+=st
            y+=st*.866;row+=1
        if len(P)>=n: break
        st*=.985
    P=random.sample(P,n); assert len(P)==n; return P
def dotg(s,n,cls,chunks):
    P=dots(s,n); c=G[s]['c']; P.sort(key=lambda p:math.hypot(p[0]-X(c[0]),p[1]-Y(c[1]))+random.uniform(0,25))
    return ''.join(f'<g class="{cls}">'+''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.95"/>' for x,y in P[i::1][:0] or P[i*n//chunks:(i+1)*n//chunks])+'</g>' for i in range(chunks))
states=''.join(f'<path d="{path(s)}" class="st"/>' for s in G)
c=lambda s:(X(G[s]['c'][0]),Y(G[s]['c'][1])); kx,ky=c('Karnataka'); mx,my=c('Madhya Pradesh')
def cam(x,y,z,ty=790): return f'{{x:{540-x*z:.1f},y:{ty-y*z:.1f},scale:{z}}}'
html=f'''<!doctype html><html><head><meta charset="utf-8"><script src="assets/gsap.min.js"></script><style>
@font-face{{font-family:Anton;src:url(assets/anton.woff2)}}@font-face{{font-family:InterD;src:url(assets/inter.otf);font-weight:700}}
*{{margin:0;box-sizing:border-box}}body{{background:#000}}#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#000}}
.clip{{position:absolute;inset:0;overflow:hidden}}.ph{{position:absolute;transform-origin:0 0}}
.big{{position:absolute;left:0;width:1080px;text-align:center;font-family:Anton;color:#fff;line-height:1.02;text-transform:uppercase;text-shadow:0 8px 40px rgba(0,0,0,.75),0 3px 0 rgba(0,0,0,.5)}}
.y{{color:#FFD21F}}.cr{{position:absolute;left:48px;top:1846px;font:700 24px InterD;color:rgba(255,255,255,.6)}}
.sh{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.05) 45%,rgba(0,0,0,.8) 78%)}}
#map{{background:#F6ECD6}}#map .big{{color:#1C130A;text-shadow:none}}#map svg{{position:absolute;inset:0}}.st{{fill:#E4D2AC;stroke:#F6ECD6;stroke-width:1.4}}
.hi{{stroke:#1C130A;stroke-width:.8;fill:#F9B84B}}circle{{fill:#1C130A}}
#strike{{position:absolute;height:26px;background:#FF3B1F;transform-origin:0 50%;left:210px;top:1165px;width:660px;border-radius:6px}}
</style></head><body><div id="root" data-composition-id="root" data-start="0" data-duration="{D}" data-width="1080" data-height="1920" data-fps="30">
<div id="s0" class="clip" data-start="0" data-duration="2.8" style="z-index:5"><div class="ph" id="t1w"><img src="assets/t1_x.jpg" width="2700"></div><div class="sh"></div>
 <div class="big" id="h1" style="top:1060px;font-size:218px">Bengal<br>tiger?</div><div class="big y" id="h2" style="top:1060px;font-size:176px">Most don’t<br>live in Bengal</div></div>
<div id="s1" class="clip" data-start="2.8" data-duration="2.95" style="z-index:4"><div class="ph" id="mgw"><img src="assets/mangrove_x.jpg" width="3000"></div><div style="position:absolute;inset:0;background:rgba(4,20,14,.5)"></div>
 <div class="big" id="wb" style="top:420px;font-size:150px">West Bengal</div><div class="big y" id="n103" style="top:600px;font-size:640px">103</div><div class="big" id="wt" style="top:1290px;font-size:150px">tigers</div>
 <div class="cr">Photo: Kingshuk Mondal, CC BY 4.0</div></div>
<div id="map" class="clip" data-start="5.75" data-duration="7.65" style="z-index:3"><svg viewBox="0 0 1080 1920" width="1080" height="1920"><defs><clipPath id="mpc"><path d="{path('Madhya Pradesh')}"/></clipPath></defs>
 <g id="cam">{states}<path d="{path('West Bengal')}" class="hi"/>{dotg('West Bengal',103,'db',1)}
 <g id="kg"><path d="{path('Karnataka')}" class="hi"/>{dotg('Karnataka',563,'dk',24)}</g>
 <g id="mp" ><path d="{path('Madhya Pradesh')}" fill="#FF8A00" stroke="#1C130A" stroke-width="2.4"/><g clip-path="url(#mpc)"><image id="mpt" href="assets/t2_x.jpg" x="{X(74.0)-62:.0f}" y="{Y(26.9)-18:.0f}" width="360" height="240"/></g></g>
 <g id="mpd">{dotg('Madhya Pradesh',785,'dm',26)}</g></g></svg>
 <div id="kt"><div class="big" style="top:210px;font-size:170px">Karnataka</div><div class="big" id="nk" style="top:1190px;font-size:310px">0</div></div>
 <div class="big" id="but" style="top:215px;font-size:140px">One state<br>beats them all</div>
 <div id="mt"><div class="big" style="top:230px;font-size:146px">Madhya Pradesh</div><div class="big" id="nm" style="top:1110px;font-size:400px;color:#E04A00">0</div></div>
 <div id="key" style="position:absolute;left:0;width:1080px;text-align:center;top:1555px;font:700 32px InterD;color:#5b4a30">1 dot = 1 tiger · official 2022 estimate (NTCA)</div></div>
<div id="s5" class="clip" data-start="13.4" data-duration="{D-13.4:.2f}" style="z-index:6"><div class="ph" id="t1b"><img src="assets/t1_x.jpg" width="2700"></div><div class="sh"></div>
 <div class="big" id="e1" style="top:1060px;font-size:218px"><span id="eb">Bengal</span><br>tiger?</div><div id="strike"></div><div class="big y" id="e2" style="top:1035px;font-size:240px;line-height:1">M.P.</div>
 <div class="cr">Photos: Bernard Gagnon (CC BY 4.0), Giles Laurent (CC BY-SA 4.0)</div></div>
<audio id="aud" src="assets/mix.wav" data-start="0" data-duration="{D}" data-volume="1"></audio></div>
<script>
const tl=gsap.timeline({{paused:true}}),slam=(q,t,s=1.7)=>tl.fromTo(q,{{scale:s,opacity:0}},{{scale:1,opacity:1,duration:.2,ease:"power4.out"}},t);
tl.fromTo("#t1w",{{x:-430,y:0,scale:1}},{{x:-640,y:-190,scale:1.22,duration:2.8,ease:"power2.out"}},0);
tl.fromTo("#h1",{{scale:1.12}},{{scale:1,duration:.35,ease:"power3.out"}},0);
tl.set("#h2",{{opacity:0}},0);tl.set("#h1",{{opacity:0}},1.35);slam("#h2",1.35,1.35);
tl.fromTo("#mgw",{{x:-700,y:-60}},{{x:-860,y:-60,duration:2.95,ease:"none"}},2.8);slam("#wb",2.85);slam("#n103",4.25,2.6);slam("#wt",4.65);
gsap.set("#cam",{{svgOrigin:"0 0"}});tl.fromTo("#cam",{cam(540,860,1,880)},{{...{cam(kx,ky,3.0)},duration:.8,ease:"power3.inOut"}},5.75);
tl.fromTo("#kt",{{opacity:0}},{{opacity:1,duration:.15}},5.9);tl.fromTo(".dk",{{opacity:0}},{{opacity:1,duration:.06,stagger:.07}},6.35);
tl.fromTo("#nk",{{textContent:0}},{{textContent:563,snap:{{textContent:1}},duration:1.7,ease:"power1.out"}},6.35);
tl.set("#kt",{{opacity:0}},8.6);tl.fromTo("#cam",{cam(kx,ky,3.0)},{{immediateRender:false,...{cam(540,860,1,880)},duration:.75,ease:"power3.inOut"}},8.55);slam("#but",8.75,1.3);tl.fromTo("#but",{{y:0}},{{y:0,duration:.01}},8.7);
tl.set("#but",{{opacity:0}},10.1);tl.set("#but",{{opacity:0}},5.75);
tl.fromTo("#mp",{{opacity:0}},{{opacity:1,duration:.12}},10.12);tl.fromTo("#cam",{cam(540,860,1,880)},{{immediateRender:false,...{cam(mx+4,my-8,2.75)},duration:.6,ease:"power4.out"}},10.1);
tl.fromTo("#mt",{{opacity:0}},{{opacity:1,duration:.12}},10.15);
tl.fromTo("#mpt",{{opacity:1}},{{opacity:.5,duration:.4}},11.35);tl.fromTo(".dm",{{opacity:0}},{{opacity:1,duration:.06,stagger:.055}},11.35);
tl.fromTo("#kg",{{opacity:1}},{{opacity:0,duration:.3}},10.1);tl.set("#nm",{{opacity:0}},5.75);tl.set("#nm",{{opacity:1}},11.35);tl.fromTo("#nm",{{textContent:0}},{{textContent:785,snap:{{textContent:1}},duration:1.45,ease:"power1.out"}},11.3);
tl.fromTo("#t1b",{{x:-640,y:-190,scale:1.22}},{{x:-430,y:0,scale:1,duration:{D-13.4:.2f},ease:"power1.inOut"}},13.4);
tl.fromTo("#strike",{{scaleX:0}},{{scaleX:1,duration:.25,ease:"power2.out"}},14.1);tl.set("#strike",{{opacity:0}},14.6);tl.set("#eb",{{opacity:0}},14.6);slam("#e2",14.6,2);
window.__timelines=window.__timelines||{{}};window.__timelines["root"]=tl;
</script></body></html>'''
open('tiger/index.html','w').write(html)
# ---- sound
sr=48000; N=int(D*sr); t=np.arange(N)/sr; mx_=np.zeros(N); vo=np.zeros(N); rng=np.random.default_rng(1)
def put(b,x,at,g=1):
    s=int(at*sr); e=min(N,s+len(x)); b[s:e]+=x[:e-s]*g
def boom(d=.7,f=46): u=np.arange(int(d*sr))/sr; return np.sin(2*np.pi*(f*u+70*(1-np.exp(-u*22))/22))*np.exp(-u*6)+rng.normal(0,.35,len(u))*np.exp(-u*55)
def whoosh(d=.35):
    n=int(d*sr); x=np.cumsum(rng.normal(0,1,n)); x-=np.convolve(x,np.ones(200)/200,'same'); w=np.sin(np.linspace(0,np.pi,n))**2; return x/np.abs(x).max()*w
def drum(f): u=np.arange(int(.22*sr))/sr; return np.sin(2*np.pi*(f*u+16*(1-np.exp(-u*40))/40))*np.exp(-u*16)
def tick(f): u=np.arange(int(.05*sr))/sr; return np.sin(2*np.pi*f*u)*np.exp(-u*90)
b=60/112
for i in range(int(D/(b/2))):
    q=i%8
    if q in(0,3,6): put(mx_,drum(68),i*b/2,.34)
    if q in(2,5,7): put(mx_,drum(165),i*b/2,.13)
for at,g in((0,.8),(4.25,.9),(10.1,1),(14.6,.9)): put(mx_,boom(),at,g*.75)
for at in(2.62,5.65,8.5,9.95,13.25): put(mx_,whoosh(),at,.4)
for i in range(24): put(mx_,tick(700+i*25),6.35+i*.07,.16)
for i in range(26): put(mx_,tick(700+i*32),11.35+i*.055,.16)
from math import gcd
for i,at in enumerate((.05,2.9,5.85,8.6,10.1,13.5)):
    a,r=sf.read(f'vo{i}.wav'); a=np.interp(np.arange(int(len(a)*sr/r))*r/sr,np.arange(len(a)),a); a*=.14/np.sqrt((a[np.abs(a)>.02]**2).mean()); put(vo,a,at)
env=np.convolve(np.abs(vo),np.ones(4800)/4800,'same'); duck=1-.5*np.clip(env*12,0,1)
m=np.tanh((vo*1.25+mx_*duck*.8)*1.2); m[-2400:]*=np.linspace(1,0,2400); sf.write(A+'mix_raw.wav',m*.9,sr)
subprocess.run(['ffmpeg','-v','error','-y','-i',A+'mix_raw.wav','-af','loudnorm=I=-14:TP=-1.5','-ar','48000',A+'mix.wav'],check=True)
