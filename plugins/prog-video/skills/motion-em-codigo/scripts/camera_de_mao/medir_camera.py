"""Mede o movimento global de câmera de um vídeo, quadro a quadro (pontos rastreados por fluxo óptico Lucas-Kanade +
transformação de similaridade): giro (roll), escala (aproximação), deslocamento. Serve para estudar a referência
gravada no celular e para o QA de suavidade da câmera em código.

Uso (venv de análise): python -I qa/medir_camera.py <video> [--de s] [--ate s] [--saida nome] [--mascara y0,y1]
Saídas: qa/camera_<nome>.json (resumo + séries) e qa/camera_<nome>.png (gráficos).

Unidades: deslocamento em % da largura do quadro (independe da resolução); giro em graus; escala em % por quadro.
Tremor = desvio-padrão da diferença entre o movimento e o próprio movimento suavizado (média de 0,25 s), em % da
largura por segundo (velocidade) e em graus. Tranco = picos de aceleração do movimento suavizado (o que o olho sente).
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('video')
ap.add_argument('--de', type=float, default=0)
ap.add_argument('--ate', type=float, default=1e9)
ap.add_argument('--saida', default=None)
ap.add_argument('--largura', type=int, default=360, help='redimensiona para medir (px de largura)')
ap.add_argument('--fps', type=float, default=0, help='reamostra para esta cadência antes de medir (compara 60 fps com a referência de 30 fps)')
a = ap.parse_args()

# o ffmpeg aplica a rotação do celular (display matrix) e entrega quadros em pé
fps = float(eval(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout.strip().split('\n')[0].strip(',')))
tmp = Path(tempfile.gettempdir()) / '_cam.raw'
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(a.de), '-i', a.video] + (['-t', str(a.ate - a.de)] if a.ate < 1e8 else []) +
               ['-vf', (f'fps={a.fps},' if a.fps else '') + f'scale={a.largura}:-2,format=gray', '-f', 'rawvideo', str(tmp)], check=True)
if a.fps:
    fps = a.fps
w = a.largura
cru = np.fromfile(tmp, np.uint8)
probe = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a.de), '-i', a.video, '-frames:v', '1', '-vf', f'scale={w}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
h = cv2.imdecode(np.frombuffer(probe, np.uint8), cv2.IMREAD_GRAYSCALE).shape[0]
q = cru.reshape(-1, h, w)
n = len(q)

dth, dsc, dx, dy, nok = [], [], [], [], []
for i in range(1, n):
    p0 = cv2.goodFeaturesToTrack(q[i - 1], maxCorners=400, qualityLevel=0.01, minDistance=7, blockSize=7)
    if p0 is None or len(p0) < 8:
        dth.append(0); dsc.append(0); dx.append(0); dy.append(0); nok.append(0); continue
    p1, st, _ = cv2.calcOpticalFlowPyrLK(q[i - 1], q[i], p0, None, winSize=(21, 21), maxLevel=3)
    ok = st.ravel() == 1
    M, inl = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
    if M is None:
        dth.append(0); dsc.append(0); dx.append(0); dy.append(0); nok.append(0); continue
    s = np.hypot(M[0, 0], M[1, 0])
    dth.append(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
    dsc.append((s - 1) * 100)
    dx.append(M[0, 2] / w * 100)
    dy.append(M[1, 2] / w * 100)
    nok.append(int(inl.sum()) if inl is not None else 0)

dth, dsc, dx, dy = map(np.array, (dth, dsc, dx, dy))
t = (np.arange(1, n) / fps) + a.de


def suave(x, seg=0.25):
    k = max(1, int(round(seg * fps)))
    return np.convolve(x, np.ones(k) / k, 'same')


vel = np.hypot(dx, dy) * fps                     # % da largura por segundo
vel_s = np.hypot(suave(dx), suave(dy)) * fps
tremor_v = np.std(np.hypot(dx - suave(dx), dy - suave(dy)) * fps)
tremor_th = np.std(dth - suave(dth)) * fps         # graus/s
roll = np.cumsum(dth)
zoom = np.cumsum(dsc)
acc = np.diff(np.stack([suave(dx), suave(dy)], 1), axis=0) * fps * fps  # % largura / s²
acc_m = np.hypot(acc[:, 0], acc[:, 1])
res = {
    'video': a.video, 'fps': fps, 'quadros': int(n), 'trecho_s': [a.de, round(float(t[-1]), 3)],
    'giro_total_amplitude_graus': round(float(roll.max() - roll.min()), 1),
    'giro_max_graus_por_s': round(float(np.abs(suave(dth)).max() * fps), 1),
    'velocidade_mediana_pct_largura_s': round(float(np.median(vel_s)), 1),
    'velocidade_p95_pct_largura_s': round(float(np.percentile(vel_s, 95)), 1),
    'aproximacao_total_pct': round(float(zoom[-1]), 1),
    'tremor_velocidade_pct_largura_s': round(float(tremor_v), 2),
    'tremor_giro_graus_s': round(float(tremor_th), 2),
    'aceleracao_p95_pct_largura_s2': round(float(np.percentile(acc_m, 95)), 1),
    'aceleracao_max_pct_largura_s2': round(float(acc_m.max()), 1),
    'trancos_(aceleracao>3x_p95)_s': [round(float(t[i]), 2) for i in np.where(acc_m > 3 * np.percentile(acc_m, 95))[0]][:30],
    # jitter quadro a quadro: aceleração SEM suavizar (diferença da velocidade entre quadros vizinhos). Curva lisa = baixo.
    'jitter_acel_linear_p95_pct_largura_s2': round(float(np.percentile(np.hypot(np.diff(dx), np.diff(dy)) * fps * fps, 95)), 1),
    'jitter_acel_angular_p95_graus_s2': round(float(np.percentile(np.abs(np.diff(dth)) * fps * fps, 95)), 1),
    'pontos_medianos': int(np.median(nok)),
}
nome = a.saida or Path(a.video).stem
pasta = Path(__file__).resolve().parent
(pasta / f'camera_{nome}.json').write_text(json.dumps({**res, 'serie': {'t': t.round(3).tolist(), 'roll': roll.round(2).tolist(), 'zoom': zoom.round(2).tolist(),
                                                                        'vel': vel_s.round(2).tolist(), 'dth': dth.round(3).tolist()}}, ensure_ascii=False), encoding='utf-8')
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    f, ax = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    ax[0].plot(t, roll); ax[0].set_ylabel('giro acumulado (°)')
    ax[1].plot(t, vel, alpha=.35, label='bruto'); ax[1].plot(t, vel_s, label='suave'); ax[1].set_ylabel('vel. (% larg/s)'); ax[1].legend()
    ax[2].plot(t, zoom); ax[2].set_ylabel('aproximação (%)')
    ax[3].plot(t[1:], acc_m); ax[3].set_ylabel('aceleração (% larg/s²)'); ax[3].set_xlabel('s')
    f.suptitle(nome); f.tight_layout(); f.savefig(pasta / f'camera_{nome}.png', dpi=90)
except Exception as e:  # noqa: BLE001
    res['grafico'] = f'sem gráfico: {e}'
print(json.dumps(res, ensure_ascii=False, indent=1))
