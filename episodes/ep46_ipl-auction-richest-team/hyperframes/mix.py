import numpy as np,soundfile as sf,subprocess
sr=48000;D=17.6;N=int(D*sr);B=np.zeros(N);V=np.zeros(N);rng=np.random.default_rng(3)
def put(b,x,at,g=1):
    s=int(at*sr);e=min(N,s+len(x));b[s:e]+=x[:e-s]*g
U=lambda d:np.arange(int(d*sr))/sr
def knock():u=U(.35);return np.sin(2*np.pi*(150*u+60*(1-np.exp(-u*60))/60))*np.exp(-u*20)+.6*np.sin(2*np.pi*430*u)*np.exp(-u*45)+rng.normal(0,.5,len(u))*np.exp(-u*130)
def boom():u=U(.8);return np.sin(2*np.pi*(44*u+70*(1-np.exp(-u*20))/20))*np.exp(-u*5.5)
def coin(f):u=U(.16);return (np.sin(2*np.pi*f*u)+.6*np.sin(2*np.pi*f*1.48*u)+.35*np.sin(2*np.pi*f*2.3*u))*np.exp(-u*32)
def drum(f,d=16):u=U(.25);return np.sin(2*np.pi*(f*u+18*(1-np.exp(-u*40))/40))*np.exp(-u*d)
def whoosh(d=.4):n=int(d*sr);x=np.cumsum(rng.normal(0,1,n));x-=np.convolve(x,np.ones(200)/200,'same');return x/np.abs(x).max()*np.sin(np.linspace(0,np.pi,n))**2
b=60/124
for i in range(int((D-1.6)/(b/2))):   # dhol-like pattern
    q=i%8;at=1.6+i*b/2
    if 12.55<at<13.3: continue
    if q in(0,3,4,6):put(B,drum(72),at,.36)
    if q in(1,2,5,7):put(B,drum(210,26),at,.15)
for k in range(14):put(B,drum(190,22),12.6+k*.055,.06+.017*k)   # roll
put(B,knock(),.24,1.0);put(B,boom(),.24,.6);put(B,knock(),.62,.28)
for k in range(16):put(B,coin(2300+rng.random()*1700),.3+k*.06+rng.random()*.03,.09)
T=[(9.05,1.75,.75),(14.15,3.65,.75),(24.6,6.15,.6),(27.05,6.72,.6),(28.05,7.28,.6),(30.25,7.85,.6),(39.5,9.8,.6),(40.15,10.25,.6),(41.65,10.85,.6),(50.85,13.35,1.35)]
for v,at,g in T:
    n=min(16,int(v)) if v<45 else 26
    for k in range(n):put(B,coin(2000+90*k),at+.15+g*k/n,.075)
for at in(1.55,6.0,9.6,13.0,15.15):put(B,whoosh(),at,.35)
put(B,boom(),13.4,.8);put(B,boom(),15.8,.6);put(B,knock(),15.8,.7)
for i,at in enumerate((.1,1.75,6.2,9.85,12.6,15.2)):
    a,r=sf.read(f'vo{i}.wav');a=np.interp(np.arange(int(len(a)*sr/r))*r/sr,np.arange(len(a)),a);a*=.14/np.sqrt((a[np.abs(a)>.02]**2).mean());put(V,a,at)
env=np.convolve(np.abs(V),np.ones(4800)/4800,'same');m=np.tanh((V*1.3+B*(1-.5*np.clip(env*12,0,1))*.8)*1.2);m[-2400:]*=np.linspace(1,0,2400)
sf.write('raw.wav',m*.9,sr);subprocess.run('ffmpeg -v error -y -i raw.wav -af loudnorm=I=-14:TP=-1.5 -ar 48000 assets/mix.wav',shell=True,check=True)
