#!/usr/bin/env python3
import os, json, csv, math, hashlib, subprocess, random
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, resample_poly
ROOT=Path(__file__).resolve().parents[1]; SR=48000; rng=np.random.default_rng(42)
def load(p):
    # decode any via ffmpeg to wav temp in memory file
    tmp=ROOT/'03-Processed-Sources'/('_tmp.wav')
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(p),'-ac','1','-ar',str(SR),str(tmp)],check=True)
    sr,x=wavfile.read(tmp); x=x.astype(np.float64)
    if x.max()>1.5: x/=32768
    return x
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    x=np.clip(x,-0.98,0.98); wavfile.write(p,SR,(x*8388607).astype(np.int32)[:,:,None][:,:,0] if False else (x*2147483647).astype(np.int32))
    # rewrite 24-bit via ffmpeg
    tmp=str(p)+'.tmp.wav'; os.rename(p,tmp)
    subprocess.run(['ffmpeg','-y','-v','error','-i',tmp,'-ac','1','-ar',str(SR),'-c:a','pcm_s24le',str(p)],check=True); os.remove(tmp)
def pitch(x,semitones):
    if abs(semitones)<0.01: return x.copy()
    # resample playback rate then duration restore via linear interp (formant-ish shift)
    f=2**(semitones/12); idx=np.arange(0,len(x),f); y=np.interp(idx,np.arange(len(x)),x)
    # stretch back partially 70%
    target=int(len(x)*(0.3+0.7/f)); idx=np.linspace(0,len(y)-1,target); return np.interp(idx,np.arange(len(y)),y)
def trim(x,dur,start_frac=0):
    n=int(dur*SR); s=int(start_frac*max(0,len(x)-n)); y=x[s:s+n]
    if len(y)<n: y=np.pad(y,(0,n-len(y)),mode='reflect')
    return y
def env(x,attack=.08,release=.25):
    n=len(x); e=np.ones(n); a=int(attack*SR); r=int(release*SR)
    e[:a]=np.linspace(0,1,a)**1.5; e[-r:]=np.linspace(1,0,r)**1.5; return x*e
def flutter(x,rate=11,depth=.12):
    t=np.arange(len(x))/SR; return x*(1-depth/2+depth*(0.5+0.5*np.sin(2*np.pi*rate*t+np.sin(2*np.pi*1.7*t))))
def filt(x,lo=70,hi=6500):
    sos=butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'); return sosfilt(sos,x)
def crossfade(a,b,at=.55,fade=.35):
    n=max(len(a),len(b)); a=np.pad(a,(0,n-len(a))); b=np.pad(b,(0,n-len(b)))
    c=int(at*n); f=int(fade*SR); w=np.zeros(n); w[c+f//2:]=1; w[c-f//2:c+f//2]=np.linspace(0,1,f)
    w=0.5-0.5*np.cos(np.pi*w); return a*(1-w)+b*w
def norm(x,peak=.88):
    m=np.max(np.abs(x)) or 1; return x/m*peak
# sources
v1=ROOT/'00-Existing-V1/Wookiee-Sounds'
src={}
for p in (v1/'Sources').glob('*.wav'): src[p.stem]=load(p)
for p in (ROOT/'02-Raw-Animals').glob('*.ogg'): src[p.stem]=load(p)
calls={p.stem:load(p) for p in (v1/'Calls').glob('*.wav')}
refs={p.stem:load(p) for p in (v1/'Reference-Takes').glob('*.wav')}
# processed sources
for k,x in src.items(): save(ROOT/f'03-Processed-Sources/{k}.wav',norm(env(filt(x),.03,.08),.9))
EMOTIONS={
'Affectionate':(['Bear-cub','Seal','Walrus-groan'],-2,2.6,.65),'Content':(['Walrus-groan','Bear-cub','Bear'],-3,2.4,.55),
'Greeting':(['Bear','Sea-lion','Bear-cub'],0,1.6,.8),'Questioning':(['Bear','Sea-lion','Seal'],2,2.0,.85),
'Conversational':(['Bear','Seal','Sea-lion'],-1,3.4,.7),'Agreeing':(['Walrus-groan','Bear','Seal'],-2,1.8,.6),
'Disagreeing':(['Bear','Badger-snarl','Walrus-groan'],1,1.9,.75),'Confused':(['Seal','Sea-lion','Bear-cub'],3,2.0,.8),
'Amused':(['Badger-chatter','Sea-lion','Bear-cub'],2,1.7,.9),'Laughing':(['Badger-chatter','Sea-lion','Seal'],1,2.2,1.0),
'Excited':(['Badger-chatter','Sea-lion','Bear-cub'],3,2.2,1.0),'Surprised':(['Sea-lion','Badger-chatter','Seal'],4,1.2,1.0),
'Annoyed':(['Bear','Badger-snarl','Tiger'],0,2.0,.85),'Frustrated':(['Badger-snarl','Bear','Lion'],1,2.4,.95),
'Warning':(['Bear','Tiger','Lion'],-1,2.2,1.0),'Angry':(['Tiger','Lion','Bear'],0,2.8,1.0),
'Battle-cry':(['Lion','Tiger','Bear'],1,3.2,1.0),'Triumphant':(['Lion','Sea-lion','Tiger'],2,3.0,1.0),
'Hurt':(['Badger-snarl','Seal','Walrus-keen'],2,1.6,.8),'Sad':(['Walrus-keen','Walrus-groan','Seal'],-3,2.8,.6),
'Grieving':(['Walrus-groan','Walrus-keen','Bear-cub'],-4,4.0,.65),'Scared':(['Seal','Badger-chatter','Sea-lion'],4,1.5,.9),
'Exhausted':(['Walrus-groan','Bear','Seal'],-4,2.6,.5)}
rows=[]
for emo,(names,base_pitch,dur,amp) in EMOTIONS.items():
 for v in range(1,4):
    d=dur*[0.72,1.0,1.35][v-1]; p=base_pitch+[-1.2,0,1.0][v-1]
    a=trim(pitch(src[names[0]],p),d,0.05*v); b=trim(pitch(src[names[1]],p+1),d,0.1*v); c=trim(pitch(src[names[2]],p-1),d,0.03*v)
    x=crossfade(a,b,at=.45+.08*v,fade=.45); x=0.82*x+0.35*c  # continuous foundation
    # conversational longer: add second phrase
    if v==3 and emo in ('Conversational','Greeting','Questioning','Agreeing'):
        y=trim(pitch(src[names[1]],p+2),d*.55,.2); x=np.concatenate([x,np.zeros(int(.18*SR)),env(y,.05,.2)])
    x=flutter(filt(x,65,7000),rate=9+v*2,depth=.10+.03*v); x=norm(env(x,.06,.3),.72+.18*amp)
    out=ROOT/f'04-Final-Vocalizations/{emo}/{emo}-{v:02d}.wav'; save(out,x)
    rows.append({'emotion':emo,'variation':v,'file':str(out.relative_to(ROOT)),'duration':round(len(x)/SR,2),'sources':'+'.join(names),'pitch_semitones':p,'peak_dbfs':round(20*math.log10(np.max(np.abs(x))),1),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()[:16]})
# preview montage one per emotion + samples
prev=[]; labels=[]
for emo in EMOTIONS:
    x=load(ROOT/f'04-Final-Vocalizations/{emo}/{emo}-02.wav'); prev += [x,np.zeros(int(.45*SR))]; labels.append(emo)
save(ROOT/'05-Previews/all-emotions-preview.wav',np.concatenate(prev))
subprocess.run(['ffmpeg','-y','-v','error','-i',str(ROOT/'05-Previews/all-emotions-preview.wav'),'-codec:a','libmp3lame','-q:a','2',str(ROOT/'05-Previews/all-emotions-preview.mp3')],check=True)
with open(ROOT/'07-Metadata/catalog.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
(ROOT/'07-Metadata/catalog.json').write_text(json.dumps(rows,indent=2))
print(len(rows),'finals')
