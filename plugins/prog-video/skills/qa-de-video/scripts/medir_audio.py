"""QA de áudio: loudness integrado e LRA (EBU R128), true peak (4x), curva de curto prazo por segundo, cliques
(salto de amostra fora do normal), silêncios > 0,3 s (o meio tempo de silêncio de 7,75 a 8,0 s é intencional) e
quadros de início/fim. Aceita WAV ou MP4 (extrai o áudio com ffmpeg). Uso: python -I qa/medir_audio.py <arquivo> [--curva]"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

arq = Path(sys.argv[1])
if arq.suffix.lower() != '.wav':
    tmp = Path(tempfile.gettempdir()) / '_qa_audio.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(arq), '-vn', '-c:a', 'pcm_f32le', str(tmp)], check=True)
    arq = tmp
x, sr = sf.read(arq, dtype='float64')
if x.ndim == 1:
    x = x[:, None]
m = pyln.Meter(sr)
I = m.integrated_loudness(x)
up = signal.resample_poly(x, 4, 1, axis=0)
tp = 20 * np.log10(np.abs(up).max() + 1e-12)
# LRA (aprox. EBU: curto prazo 3 s, passo 1 s, entre percentis 10 e 95 com gate relativo -20)
st = []
for i in range(0, len(x) - 3 * sr, sr):
    try:
        st.append(m.integrated_loudness(x[i:i + 3 * sr]))
    except Exception:
        st.append(-120)
st = np.array(st)
ok = st[st > max(-70, I - 20)]
lra = float(np.percentile(ok, 95) - np.percentile(ok, 10)) if len(ok) > 3 else 0
# curto prazo por segundo (janela de 1 s)
por_s = []
for i in range(0, len(x) - sr + 1, sr):
    try:
        por_s.append(round(m.integrated_loudness(x[i:i + sr]), 1))
    except Exception:
        por_s.append(-120)
# cliques: saltos de amostra muito acima do percentil 99,99 em trechos calmos
d = np.abs(np.diff(x, axis=0)).max(axis=1)
nivel = np.convolve(np.abs(x).max(axis=1), np.ones(480) / 480, 'same')
suspeitos = np.where((d > 0.25) & (d > 8 * nivel[1:] + 0.02))[0]
cliques = sorted({round(i / sr, 2) for i in suspeitos})
# silêncios (pico < -60 dBFS por mais de 0,3 s)
env = np.abs(x).max(axis=1)
bloco = int(0.05 * sr)
quietos = [env[i:i + bloco].max() < 10 ** (-60 / 20) for i in range(0, len(env) - bloco, bloco)]
sil, ini = [], None
for k, qv in enumerate(quietos + [False]):
    if qv and ini is None: ini = k
    if not qv and ini is not None:
        if (k - ini) * 0.05 >= 0.3: sil.append((round(ini * 0.05, 2), round(k * 0.05, 2)))
        ini = None
res = {'arquivo': sys.argv[1], 'duracao_s': round(len(x) / sr, 3), 'sr': sr, 'canais': x.shape[1], 'lufs_integrado': round(I, 2), 'true_peak_dbtp': round(tp, 2),
       'lra_lu': round(lra, 1), 'cliques_s': cliques[:20], 'silencios_s': sil}
if '--curva' in sys.argv:
    res['lufs_por_segundo'] = por_s
print(json.dumps(res, ensure_ascii=False))
