"""Bateria de QA de um Reels em 60 fps (vídeo + áudio), com números. Uso:
  python -I qa/qa_video.py <video.mp4> [mestre.mov]  -> imprime JSON e grava qa/qa_<nome>.json
Mede: formato (ffprobe), 60 fps constantes, quadros duplicados exatos (md5 de cada quadro decodificado) e quase
iguais (mpdecimate), telas congeladas (freezedetect), quadros pretos (blackdetect), trocas de cena na batida (pico de
diferença entre quadros x trocas de eventos.json), continuidade da ilha nos cortes, loudness/true peak do MP4."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
EV = json.loads((RAIZ / 'remotion' / 'src' / 'eventos.json').read_text(encoding='utf-8'))
FPS = EV['fps']
video = Path(sys.argv[1])
mestre = Path(sys.argv[2]) if len(sys.argv) > 2 else None
res = {'arquivo': str(video)}


def roda(args):
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='ignore')


# 1. formato
p = json.loads(roda(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)]).stdout)
v = next(s for s in p['streams'] if s['codec_type'] == 'video')
a = next((s for s in p['streams'] if s['codec_type'] == 'audio'), {})
res['formato'] = {k: v.get(k) for k in ('codec_name', 'profile', 'width', 'height', 'pix_fmt', 'r_frame_rate', 'avg_frame_rate', 'nb_frames', 'color_space', 'color_transfer', 'color_primaries', 'color_range')}
res['formato']['duracao_s'] = float(p['format']['duration'])
res['formato']['bitrate_mbps'] = round(int(p['format']['bit_rate']) / 1e6, 2)
res['audio'] = {k: a.get(k) for k in ('codec_name', 'profile', 'sample_rate', 'channels', 'bit_rate')}
mf = roda(['ffprobe', '-v', 'error', '-show_entries', 'format_tags=major_brand', '-show_entries', 'format=start_time', '-of', 'json', str(video)])
# faststart: o átomo moov vem antes do mdat
cab = video.read_bytes()[:4096]
res['faststart'] = cab.find(b'moov') != -1 and (cab.find(b'mdat') == -1 or cab.find(b'moov') < cab.find(b'mdat'))

# 2. intervalos entre quadros (CFR): pts de todos os quadros
pts = roda(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'frame=pts_time', '-of', 'csv=p=0', str(video)]).stdout.split()
pts = np.array([float(x.strip(',')) for x in pts if x.strip(',').strip()])
dt = np.diff(pts)
res['cfr'] = {'quadros': int(len(pts)), 'dt_min_ms': round(dt.min() * 1000, 3), 'dt_max_ms': round(dt.max() * 1000, 3), 'fora_de_1_60': int((np.abs(dt - 1 / 60) > 0.0005).sum())}


def faixas(qs):
    qs = sorted(qs)
    out, ini, ant = [], None, None
    for x in qs:
        if ini is None: ini = ant = x; continue
        if x == ant + 1: ant = x; continue
        out.append((ini, ant)); ini = ant = x
    if ini is not None: out.append((ini, ant))
    return out


# 3. duplicados exatos (md5 do quadro decodificado do mestre, que é intra e sem perdas visuais)
fonte = mestre or video
md5 = roda(['ffmpeg', '-v', 'error', '-i', str(fonte), '-map', '0:v:0', '-f', 'framemd5', '-']).stdout.splitlines()
hs = [l.split(',')[-1].strip() for l in md5 if l and not l.startswith('#')]
dups = [i for i in range(1, len(hs)) if hs[i] == hs[i - 1]]
permitido = lambda q: (q >= int(37.5 * FPS)) or (int(7.75 * FPS) <= q <= int(8.0 * FPS))
res['duplicados_exatos'] = {'fonte': fonte.name, 'total': len(dups), 'fora_dos_trechos_permitidos': [list(f) for f in faixas([q for q in dups if not permitido(q)])],
                            'nos_trechos_permitidos': len([q for q in dups if permitido(q)])}

# 4. mpdecimate (quase iguais), freezedetect, blackdetect
r = roda(['ffmpeg', '-v', 'info', '-i', str(video), '-vf', 'mpdecimate=hi=64*4:lo=64*2:frac=0.33,showinfo', '-f', 'null', '-']).stderr
mantidos = len(re.findall(r'Parsed_showinfo.*?n:\s*\d+', r))
res['mpdecimate'] = {'mantidos': mantidos, 'quase_iguais_descartados': len(pts) - mantidos}
r = roda(['ffmpeg', '-v', 'info', '-i', str(video), '-vf', 'freezedetect=n=-60dB:d=0.5', '-map', '0:v:0', '-f', 'null', '-']).stderr
cong = re.findall(r'freeze_start: ([\d.]+).*?freeze_end: ([\d.]+)', r.replace('\n', ' '))
res['congelados_>0,5s'] = [(round(float(a), 2), round(float(b), 2)) for a, b in cong]
r = roda(['ffmpeg', '-v', 'info', '-i', str(video), '-vf', 'blackdetect=d=0.05:pic_th=0.995:pix_th=0.06', '-an', '-f', 'null', '-']).stderr
res['pretos'] = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r)

# 5. trocas de cena na batida: diferença média entre quadros consecutivos (360x640, cinza)
cru = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-vf', 'scale=180:320,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
qd = np.frombuffer(cru, np.uint8).reshape(-1, 320, 180).astype(np.int16)
dif = np.abs(np.diff(qd, axis=0)).mean(axis=(1, 2))
trocas = []
for t in EV['trocas']:
    f0 = t['f']
    jan = dif[max(0, f0 - 8):f0 + 8]
    pico = int(np.argmax(jan)) + max(0, f0 - 8) + 1
    trocas.append({'quadro': f0, 'tipo': t['tipo'], 'maior_mudanca_em': pico, 'desvio_q': pico - f0, 'intensidade': round(float(jan.max()), 1)})
res['trocas'] = trocas
# 6. continuidade da ilha (região da âncora: x 440-640, y 660-720) um quadro antes e depois de cada corte seco
cont = []
for t in EV['trocas']:
    if t['tipo'] in ('corte', 'drop'):
        f0 = t['f']
        a1 = qd[f0 - 1, int(660 / 6):int(720 / 6), int(440 / 6):int(640 / 6)]
        a2 = qd[f0, int(660 / 6):int(720 / 6), int(440 / 6):int(640 / 6)]
        cont.append({'quadro': f0, 'diferenca_media_na_ancora': round(float(np.abs(a1 - a2).mean()), 2)})
res['continuidade_ilha'] = cont
res['movimento_medio_por_cena'] = {c['id']: round(float(dif[c['ini']:c['fim'] - 1].mean()), 2) for c in EV['cenas']}

# 7. loudness e true peak no MP4 (o AAC muda um pouco o pico)
r = roda(['ffmpeg', '-nostats', '-i', str(video), '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
resumo = r[r.rfind('Summary:'):]
I = re.search(r'I:\s+(-?[\d.]+) LUFS', resumo); lra = re.search(r'LRA:\s+([\d.]+) LU', resumo); tp = re.search(r'Peak:\s+(-?[\d.]+) dBFS', resumo)
res['loudness'] = {'integrado_lufs': float(I.group(1)) if I else None, 'lra_lu': float(lra.group(1)) if lra else None, 'true_peak_dbtp': float(tp.group(1)) if tp else None}

saida = RAIZ / 'qa' / f'qa_{video.stem}.json'
saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(res, ensure_ascii=False, indent=1))
