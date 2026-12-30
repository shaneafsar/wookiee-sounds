#!/usr/bin/env python3
import subprocess, hashlib, csv, json, math
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
ROOT=Path(__file__).resolve().parents[1]; SR=48000
SAMPLES=ROOT.parent/'sounds'
def load(p):
    tmp='/tmp/_growl.wav'; subprocess.run(['ffmpeg','-y','-v','error','-i',str(p),'-ac','1','-ar',str(SR),tmp],check=True)
    sr,x=wavfile.read(tmp); x=x.astype(np.float64)
    if x.max()>1.5: x/=32768
    return x
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True); x=np.clip(x,-.98,.98)
    tmp=str(p)+'.tmp.wav'; wavfile.write(tmp,SR,(x*2147483647).astype(np.int32))
    subprocess.run(['ffmpeg','-y','-v','error','-i',tmp,'-ac','1','-ar',str(SR),'-c:a','pcm_s24le',str(p)],check=True); Path(tmp).unlink()
def pitch(x,st):
    f=2**(st/12); idx=np.arange(0,len(x),f); y=np.interp(idx,np.arange(len(x)),x)
    idx=np.linspace(0,len(y)-1,len(x)); return np.interp(idx,np.arange(len(y)),y)
def fit(x,n,off=0):
    if len(x)>=n:
        s=int(off*(len(x)-n)); return x[s:s+n]
    return np.pad(x,(0,n-len(x)),mode='reflect')
def band(x,lo,hi):
    return sosfilt(butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x)
def growlify(x,seed=0,amount=1.0):
    n=len(x); t=np.arange(n)/SR
    # envelope of original so emotion contour preserved
    env=np.abs(x); k=int(.03*SR); env=np.convolve(env,np.ones(k)/k,mode='same'); env/= (env.max() or 1)
    bear=fit(pitch(load(ROOT/'03-Processed-Sources/Bear.wav'),-5-seed),n,.1*seed)
    tiger=fit(pitch(load(ROOT/'03-Processed-Sources/Tiger.wav'),-4),n,.2)
    snarl=fit(pitch(load(ROOT/'03-Processed-Sources/Badger-snarl.wav'),-3),n,.15)
    bed=band(.65*bear+.45*tiger+.3*snarl,55,900)
    # throat flutter 24-32Hz irregular + subharmonic roughness
    flutter=.55+.45*np.sin(2*np.pi*(26+seed*2)*t+1.8*np.sin(2*np.pi*2.3*t))
    bed=bed*flutter*env
    # soft saturation on original for grit
    grit=np.tanh(2.2*pitch(x,-2))/np.tanh(2.2)
    y=.78*x+amount*.85*bed+.28*grit*env
    y=band(y,50,6800)
    # fade
    a=int(.05*SR); r=int(.25*SR); y[:a]*=np.linspace(0,1,a); y[-r:]*=np.linspace(1,0,r)
    return y/(np.max(np.abs(y)) or 1)*.89
# emotions lacking growl (no tiger/lion/snarl-dominant recipe); keep force emotions as-is
LACKING=['Affectionate','Content','Greeting','Questioning','Conversational','Agreeing','Confused','Amused','Laughing','Excited','Surprised','Triumphant','Hurt','Sad','Grieving','Scared','Exhausted']
rows=[]
for i,emo in enumerate(LACKING):
    for v in (1,2):
        src=ROOT/f'04-Final-Vocalizations/{emo}/{emo}-0{v+1}.wav'  # -02,-03 bases
        x=load(src); y=growlify(x,seed=v,amount=.85 if v==1 else 1.15)
        out=ROOT/f'04-Final-Vocalizations/{emo}/{emo}-Growly-{v:02d}.wav'; save(out,y)
        rows.append({'emotion':emo,'variation':f'Growly-{v:02d}','file':str(out.relative_to(ROOT)),'duration':round(len(y)/SR,2),'sources':'orig+Bear(-5)+Tiger(-4)+Badger-snarl(-3) throat-flutter','pitch_semitones':-2,'peak_dbfs':round(20*math.log10(np.max(np.abs(y))),1),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()[:16]})
# dedicated Growl category from V1 growl ref take + bear/tiger
for v in range(1,4):
    base=load(ROOT/'00-Existing-V1/Wookiee-Sounds/Reference-Takes/06_Growl.wav')
    if v>1: base=pitch(base,-2*(v-1))
    y=growlify(base,seed=v,amount=1.2)
    out=ROOT/f'04-Final-Vocalizations/Growl/Growl-{v:02d}.wav'; save(out,y)
    rows.append({'emotion':'Growl','variation':v,'file':str(out.relative_to(ROOT)),'duration':round(len(y)/SR,2),'sources':'V1-06_Growl+Bear+Tiger+Badger-snarl','pitch_semitones':-2*(v-1),'peak_dbfs':round(20*math.log10(np.max(np.abs(y))),1),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()[:16]})
# samples + preview
SAMPLES.mkdir(parents=True,exist_ok=True)
for emo in ['Affectionate','Questioning','Conversational','Laughing','Sad','Excited']:
    x=load(ROOT/f'04-Final-Vocalizations/{emo}/{emo}-Growly-02.wav'); save(SAMPLES/f'growly-{emo.lower()}.wav',x)
save(SAMPLES/'growly-growl.wav',load(ROOT/'04-Final-Vocalizations/Growl/Growl-02.wav'))
prev=[]
for emo in LACKING+['Growl']:
    f=ROOT/f'04-Final-Vocalizations/{emo}/{emo}-Growly-02.wav' if emo!='Growl' else ROOT/'04-Final-Vocalizations/Growl/Growl-02.wav'
    prev+=[load(f),np.zeros(int(.4*SR))]
save(ROOT/'05-Previews/growly-preview.wav',np.concatenate(prev))
subprocess.run(['ffmpeg','-y','-v','error','-i',str(ROOT/'05-Previews/growly-preview.wav'),'-codec:a','libmp3lame','-q:a','2',str(SAMPLES/'growly-preview.mp3')],check=True)
# catalog append dedupe
cat=ROOT/'07-Metadata/catalog.csv'; existing=list(csv.DictReader(open(cat)))
existing=[r for r in existing if 'Growly' not in str(r['variation']) and r['emotion']!='Growl']
allrows=existing+rows
with open(cat,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=allrows[0].keys()); w.writeheader(); w.writerows(allrows)
(ROOT/'07-Metadata/catalog.json').write_text(json.dumps(allrows,indent=2))
# soundboard append section once
html=(ROOT/'index.html').read_text()
if 'Growly variants' not in html:
    sec='<h2>Growly variants</h2>'+''.join(f"<section><b>{r['emotion']} {r['variation']}</b><audio controls preload='none' src='{r['file']}'></audio><a href='{r['file']}' download>Download WAV</a></section>" for r in rows)
    html=html.replace('</body>',sec+'</body>') if '</body>' in html else html+sec
    (ROOT/'index.html').write_text(html)
print(len(rows),'growly finals, catalog',len(allrows))
