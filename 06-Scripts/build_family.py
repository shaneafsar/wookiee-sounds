#!/usr/bin/env python3
"""Wife/kids variants: Kala (wife, higher/softer), Tikka (teen), Nib (kid, higher/shorter).
Derived from existing finals incl. Growly takes, via Rubber Band pitch/formant + EQ/dynamics.
Idempotent: regenerates character files, catalog rows, soundboard section."""
import subprocess, hashlib, csv, json, math, shutil
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
SR = 48000
SAMPLES = ROOT.parent / 'sounds'
EMOTIONS = ['Affectionate','Content','Greeting','Questioning','Conversational','Agreeing',
 'Disagreeing','Confused','Amused','Laughing','Excited','Surprised','Annoyed','Frustrated',
 'Warning','Angry','Battle-cry','Triumphant','Hurt','Sad','Grieving','Scared','Exhausted','Growl']
# pitch semitones, tempo factor (>1 shorter), formant, highpass, lowpass, peak target, softness
CHARS = {
 'Kala':  dict(pitch=4.0, tempo=0.97, formant='preserved', hp=65,  lp=5200, peak=0.80, soft=0.35,
               desc='wife higher/softer +4st formant-preserved lowpass5.2k soft-sat'),
 'Tikka': dict(pitch=6.0, tempo=1.06, formant='preserved', hp=95,  lp=7600, peak=0.86, soft=0.12,
               desc='teen +6st brighter tempo1.06'),
 'Nib':   dict(pitch=8.0, tempo=1.20, formant='shifted',   hp=145, lp=7200, peak=0.84, soft=0.08,
               desc='kid +8st formant-shifted tempo1.20 shorter'),
}

def load(p):
    tmp = '/tmp/_family.wav'
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(p),'-ac','1','-ar',str(SR),tmp],check=True)
    sr, x = wavfile.read(tmp); x = x.astype(np.float64)
    if x.max() > 1.5: x /= 2147483648.0
    return x

def save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True); x = np.clip(x, -.98, .98)
    tmp = str(p) + '.tmp.wav'; wavfile.write(tmp, SR, (x*2147483647).astype(np.int32))
    subprocess.run(['ffmpeg','-y','-v','error','-i',tmp,'-ac','1','-ar',str(SR),'-c:a','pcm_s24le',str(p)],check=True)
    Path(tmp).unlink()

def rubber(src, pitch_st, tempo, formant):
    """Pitch shift + tempo via ffmpeg rubberband, return float array."""
    tmp = '/tmp/_family_rb.wav'
    ratio = 2 ** (pitch_st / 12)
    filt = f'rubberband=tempo={tempo}:pitch={ratio:.6f}:formant={formant}:pitchq=quality'
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(src),'-af',filt,'-ac','1','-ar',str(SR),tmp],check=True)
    sr, x = wavfile.read(tmp); x = x.astype(np.float64)
    if x.max() > 1.5: x /= 2147483648.0
    return x

def shape(x, cfg, growly=False):
    # EQ: highpass rumble cut, lowpass softness (growly keeps a bit more top for grit)
    lp = cfg['lp'] + (900 if growly else 0)
    x = sosfilt(butter(2, cfg['hp'], btype='highpass', fs=SR, output='sos'), x)
    x = sosfilt(butter(2, lp, btype='lowpass', fs=SR, output='sos'), x)
    # gentle soft saturation -> softer/rounder dynamics, more for Kala
    s = cfg['soft'] * (0.5 if growly else 1.0)
    if s > 0:
        x = (1-s)*x + s*np.tanh(1.8*x)/np.tanh(1.8)
    # trim leading/trailing near-silence, keep 60ms pad
    env = np.abs(x); thr = max(env.max()*0.02, 1e-4)
    idx = np.where(env > thr)[0]
    if len(idx):
        a = max(0, idx[0]-int(.06*SR)); b = min(len(x), idx[-1]+int(.12*SR)); x = x[a:b]
    # fades + peak normalize to character target (softer = lower peak for Kala)
    a = int(.03*SR); r = int(.18*SR)
    if len(x) > a+r:
        x[:a] *= np.linspace(0,1,a); x[-r:] *= np.linspace(1,0,r)
    peak = cfg['peak'] * (1.04 if growly else 1.0)
    return x/(np.max(np.abs(x)) or 1)*peak

def src_for(emo, kind):
    base = ROOT/'04-Final-Vocalizations'/emo
    if kind == 'growly':
        g = base/f'{emo}-Growly-01.wav'
        return g if g.exists() else base/f'{emo}-02.wav'  # force emotions/Growl already growly
    return base/f'{emo}-0{kind}.wav'

rows = []
for char, cfg in CHARS.items():
    outdir = ROOT/'04-Final-Vocalizations'/char
    if outdir.exists(): shutil.rmtree(outdir)
    for emo in EMOTIONS:
        takes = [(1, 'Kala' and 1, False), (2, 2, False), ('growly', 'growly', True)]
        for take, kind, growly in takes:
            # take2: slightly different pitch/tempo so it reads as a distinct performance
            dp = 0.7 if take == 2 else (-0.8 if growly else 0.0)  # growly a touch lower = more grit
            dt = 1.03 if take == 2 else 1.0
            src = src_for(emo, kind)
            x = rubber(src, cfg['pitch']+dp, cfg['tempo']*dt, cfg['formant'])
            y = shape(x, cfg, growly)
            label = f'{char}-Growly-01' if growly else f'{char}-{take:02d}'
            out = outdir/emo/f'{emo}-{label}.wav'
            save(out, y)
            rows.append({'emotion': emo, 'variation': label,
                'file': str(out.relative_to(ROOT)), 'duration': round(len(y)/SR, 2),
                'sources': f"{src.name} rubberband {cfg['desc']}" + (' growly-source' if growly else ''),
                'pitch_semitones': round(cfg['pitch']+dp, 1),
                'peak_dbfs': round(20*math.log10(np.max(np.abs(y))), 1),
                'sha256': hashlib.sha256(out.read_bytes()).hexdigest()[:16]})

# samples: wife-* and kids-* (tikka/nib distinguished), same emotions for comparison
SAMPLES.mkdir(parents=True, exist_ok=True)
SAMPLE_EMOS = ['Affectionate','Questioning','Conversational','Laughing','Annoyed','Sad']
def final(char, emo, growly=False):
    label = f'{char}-Growly-01' if growly else f'{char}-01'
    return ROOT/f'04-Final-Vocalizations/{char}/{emo}/{emo}-{label}.wav'
for emo in SAMPLE_EMOS:
    save(SAMPLES/f'wife-{emo.lower()}.wav', load(final('Kala', emo)))
    save(SAMPLES/f'kids-tikka-{emo.lower()}.wav', load(final('Tikka', emo)))
    save(SAMPLES/f'kids-nib-{emo.lower()}.wav', load(final('Nib', emo)))
save(SAMPLES/'wife-growly-conversational.wav', load(final('Kala','Conversational',True)))
save(SAMPLES/'kids-tikka-growly-conversational.wav', load(final('Tikka','Conversational',True)))
save(SAMPLES/'kids-nib-growly-excited.wav', load(final('Nib','Excited',True)))

# preview: same emotion back-to-back Kala -> Tikka -> Nib, then growly trio
prev = []
for emo in SAMPLE_EMOS:
    for char in CHARS:
        prev += [load(final(char, emo)), np.zeros(int(.35*SR))]
for char in CHARS:
    prev += [load(final(char, 'Conversational', True)), np.zeros(int(.35*SR))]
save(ROOT/'05-Previews/wife-kids-preview.wav', np.concatenate(prev))
for dst in [ROOT/'05-Previews/wife-kids-preview.mp3', SAMPLES/'wife-kids-preview.mp3']:
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(ROOT/'05-Previews/wife-kids-preview.wav'),
                    '-codec:a','libmp3lame','-q:a','2',str(dst)],check=True)

# catalog: drop old character rows, append
cat = ROOT/'07-Metadata/catalog.csv'
existing = [r for r in csv.DictReader(open(cat))
            if not any(str(r['variation']).startswith(c+'-') for c in CHARS)]
allrows = existing + rows
with open(cat,'w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(allrows[0].keys())); w.writeheader(); w.writerows(allrows)
(ROOT/'07-Metadata/catalog.json').write_text(json.dumps(allrows, indent=2))

# soundboard section between markers (replace on rerun)
html = (ROOT/'index.html').read_text()
sec = '<!-- family-start --><h2>Wife &amp; kids variants (Kala / Tikka / Nib)</h2>'
for char in CHARS:
    sec += f'<h3>{char}</h3>' + ''.join(
        f"<section><b>{r['emotion']} {r['variation']}</b>"
        f"<audio controls preload='none' src='{r['file']}'></audio>"
        f"<a href='{r['file']}' download>Download WAV</a></section>"
        for r in rows if r['variation'].startswith(char+'-'))
sec += '<!-- family-end -->'
if '<!-- family-start -->' in html:
    a = html.index('<!-- family-start -->'); b = html.index('<!-- family-end -->') + len('<!-- family-end -->')
    html = html[:a] + sec + html[b:]
else:
    html = html.replace('</body>', sec+'</body>') if '</body>' in html else html + sec
(ROOT/'index.html').write_text(html)
print(len(rows), 'family finals, catalog', len(allrows))
