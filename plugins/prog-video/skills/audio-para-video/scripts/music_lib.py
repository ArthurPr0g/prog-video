import os, json, requests, numpy as np, librosa, warnings
warnings.filterwarnings("ignore")
SR = 44100

def fetch(i):
    p = f"music/{i}.mp3"
    if not os.path.exists(p):
        r = requests.get(f"https://assets.mixkit.co/music/{i}/{i}.mp3", timeout=120)
        r.raise_for_status(); open(p, "wb").write(r.content)
    return p

def analyze(i):
    y, _ = librosa.load(fetch(i), sr=SR, mono=False)
    if y.ndim == 1: y = np.stack([y, y])
    mono = y.mean(0)
    _, beats = librosa.beat.beat_track(y=mono, sr=SR, hop_length=256, start_bpm=120, units="time")
    ibi = np.diff(beats); bpm = 60 / np.median(ibi)
    # fase do compasso: a batida 1 costuma ter mais grave (bumbo/baixo/prato)
    # fase do compasso: o maior salto de energia da faixa (o drop) sempre cai no "1" do compasso
    rms = librosa.feature.rms(y=mono, hop_length=512)[0]
    rt = librosa.frames_to_time(np.arange(len(rms)), sr=SR, hop_length=512)
    be = np.array([rms[(rt >= a) & (rt < b)].mean() if ((rt >= a) & (rt < b)).any() else 0
                   for a, b in zip(beats[:-1], beats[1:])])
    bdb = 20 * np.log10(be + 1e-9)
    jump = np.array([bdb[k:k + 4].mean() - bdb[max(0, k - 4):k].mean() if k >= 4 else -99
                     for k in range(len(bdb) - 4)])
    phase = int(np.argmax(jump)) % 4
    downs = beats[phase::4]
    bars = []
    for a, b in zip(downs[:-1], downs[1:]):
        m = (rt >= a) & (rt < b)
        bars.append(20 * np.log10(rms[m].mean() + 1e-9) if m.any() else -99)
    return dict(id=i, y=y, bpm=float(bpm), beats=beats, downs=downs, bars=np.array(bars),
                stab=float(np.std(ibi) / np.mean(ibi)))
