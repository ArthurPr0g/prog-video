# Edita a música na estrutura do vídeo, abaixa sob os efeitos (ducking) e mixa com a trilha de efeitos.
# Exemplo real (Reels de lançamento de app, 40 s): adapte os quadros e as notas ao seu vídeo.
import sys, os, json, subprocess, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln, warnings
from scipy.signal import butter, sosfilt, sosfilt_zi, resample_poly
from music_lib import analyze, fetch
warnings.filterwarnings("ignore")
R = 48000; DUR = 30.0; CUT = 899 / 30
mid = sys.argv[1]; REL = float(sys.argv[2]) if len(sys.argv) > 2 else -9.0   # música X LU abaixo dos efeitos
OUT = f"out_music/{mid}"; os.makedirs(OUT, exist_ok=True)

a = analyze(mid)
y, _ = librosa.load(fetch(mid), sr=R, mono=False)
if y.ndim == 1: y = np.stack([y, y])
y = y.T.astype(np.float32)                       # (n, 2)
downs, bars = a["downs"], a["bars"]
bar = 4 * 60 / a["bpm"]
hi = np.percentile(bars, 85)
strong = bars >= hi - 3
calm = (bars < hi - 5) & (bars > hi - 22)

def is_strong_run(k, n):  # n compassos fortes seguidos a partir do compasso k
    return k + n <= len(strong) and strong[k:k + n].all()

# drop do clímax: primeiro compasso forte depois de um trecho calmo/médio (uma virada de verdade)
def first_drop(after_k=0):
    for k in range(max(1, after_k), len(bars) - 2):
        if is_strong_run(k, 2) and not strong[k - 1]:
            return k
    return None

k1 = first_drop(1)
if k1 is None or k1 < 2:
    k1 = next(k for k in range(2, len(bars)) if is_strong_run(k, 3))
def nearest_strong(t_src, need):
    ks = [k for k in range(len(bars)) if is_strong_run(k, need)]
    return min(ks, key=lambda k: abs(downs[k] - t_src))
D1 = downs[k1]
D2 = downs[nearest_strong(D1 + (9.5 - 2.933), 3)]
D3 = downs[nearest_strong(D1 + (15.5 - 2.933), 3)]
kd = first_drop(int(np.searchsorted(downs, D3)) + 4)
if kd is None or not is_strong_run(kd, 2):
    kd = nearest_strong(D3 + 16 * bar, 2)
D5 = downs[kd]
cks = [k for k in range(len(bars) - 3) if calm[k:k + 3].all()]
use_filter = not cks
D4 = downs[cks[0]] if cks else downs[nearest_strong(D1 + 8 * bar, 4)]

bed = np.zeros((int(R * DUR), 2), np.float32)
def place(src_anchor, dst_anchor, dst_a, dst_b, fi=0.01, fo=0.01, proc=None):
    s0 = int((src_anchor - (dst_anchor - dst_a)) * R)
    n = int((dst_b - dst_a) * R)
    seg = np.zeros((n, 2), np.float32)
    lo = max(0, s0); hi_ = min(len(y), s0 + n)
    if hi_ > lo: seg[lo - s0:hi_ - s0] = y[lo:hi_]
    if proc: seg = proc(seg)
    k = int(fi * R); seg[:k] *= np.linspace(0, 1, k)[:, None]
    k = int(fo * R); seg[n - k:] *= np.linspace(1, 0, k)[:, None]
    bed[int(dst_a * R):int(dst_a * R) + n] += seg

def sweep(seg, f0=250, f1=18000):   # filtro passa-baixa abrindo (build do início)
    out = np.empty_like(seg); blk = 256; zi = None
    fs = np.geomspace(f0, f1, len(seg) // blk + 1)
    for j, s in enumerate(range(0, len(seg), blk)):
        sos = butter(2, fs[j], fs=R, output="sos")
        if zi is None: zi = np.stack([sosfilt_zi(sos)] * 2, -1) * 0
        out[s:s + blk], zi = sosfilt(sos, seg[s:s + blk], axis=0, zi=zi)
    return out

def tapestop(seg, start=0.0, length=0.35):  # efeito "fita parando" (música desliga)
    a0 = int(start * R); L = int(length * R)
    rate = np.linspace(1, 0, L); pos = a0 + np.cumsum(rate)
    tail = np.stack([np.interp(pos, np.arange(len(seg)), seg[:, c]) for c in (0, 1)], 1)
    out = seg.copy(); out[a0:a0 + L] = tail * np.linspace(1, 0.2, L)[:, None]; out[a0 + L:] = 0
    return out

lp = lambda f: (lambda s: sosfilt(butter(4, f, fs=R, output="sos"), s, axis=0).astype(np.float32))
# 0 → 8,35 s: build filtrado até o impacto (2,933 s), música cheia, "fita para" em 8,0 s
place(D1, 2.933, 0.0, 8.35, fi=0.6, fo=0.005,
      proc=lambda s: np.concatenate([sweep(s[:int(2.933 * R)]), tapestop(s[int(2.933 * R):], 8.0 - 2.933)]))
place(D2, 9.5, 9.5, 14.0, fi=0.005, fo=0.006)                  # cards; corte seco no "congela"
place(D3, 15.5, 15.5, 19.8, fi=0.005, fo=0.3)                  # ARTHUR PROG; some com a tela
place(D4, 20.0, 19.85, 25.95, fi=0.4, fo=0.35,                 # mensagem: trecho calmo
      proc=(lambda s: lp(900)(s) * 0.6) if use_filter else None)
place(D5, 26.367, 26.367, CUT, fi=0.004, fo=0.004)             # clímax até o corte seco

sf.write(f"{OUT}/musica-sem-ducking.wav", bed, R, subtype="PCM_24")
# ---------- ducking: a música abaixa quando um efeito soa ----------
sfx, sr2 = sf.read("out/efeitos-novos.wav", always_2d=True, dtype="float32")
band = sosfilt(butter(4, [150, 8000], btype="band", fs=R, output="sos"), sfx, axis=0)
p = (band ** 2).mean(1); k = int(0.01 * R)
env = 10 * np.log10(np.convolve(p, np.ones(k) / k, "same") + 1e-12)
red = -np.clip((env - (-34)) * 0.35, 0, 7)                     # até -7 dB
g = np.empty_like(red); cur = 0.0
att, rel = np.exp(-1 / (0.005 * R)), np.exp(-1 / (0.25 * R))
for i_, v in enumerate(red):
    cur = att * cur + (1 - att) * v if v < cur else rel * cur + (1 - rel) * v
    g[i_] = cur
bed *= (10 ** (g / 20))[:, None]

# ---------- nível: música REL LU abaixo dos efeitos (medido onde a música toca) ----------
meter = pyln.Meter(R)
playing = np.abs(bed).max(1) > 1e-4
l_m = meter.integrated_loudness(bed[playing]); l_s = meter.integrated_loudness(sfx)
bed *= 10 ** ((l_s + REL - l_m) / 20)
mix = sfx + bed
tp = 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=0)).max() + 1e-9)
if tp > -1.0: mix *= 10 ** ((-1.0 - tp) / 20)
mix[int(CUT * R):] = 0
sf.write(f"{OUT}/musica-editada.wav", bed, R, subtype="PCM_24")
sf.write(f"{OUT}/mix.wav", mix, R, subtype="PCM_24")
info = dict(id=mid, bpm=round(a["bpm"], 1), D=[round(float(d), 2) for d in (D1, D2, D3, D4, D5)],
            calmo_real=not use_filter, lufs_mix=round(meter.integrated_loudness(mix), 1),
            musica_vs_efeitos=REL)
json.dump(info, open(f"{OUT}/info.json", "w"), indent=1)
print(info)
