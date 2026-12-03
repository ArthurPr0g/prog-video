"""Fase 2 - métricas por trecho de 0,5 s de cada vídeo (usa os proxies).

Para cada janela: brilho, nitidez (variância do Laplaciano), tremor/movimento da câmera
(deslocamento estimado por correlação de fase entre quadros) e direção do movimento.
Também mede o volume (LUFS) do áudio original.
Saída: analysis/metricas/<clipe>.csv e analysis/metricas/_resumo.csv
Uso: python project/medir_takes.py   (no venv de análise)
"""
import csv
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
import pyloudnorm as pyln

ROOT = Path(__file__).resolve().parent.parent
PROX = ROOT / "media" / "working" / "proxies"
ORIG = ROOT / "media" / "originals" / "iphone"
OUT = ROOT / "analysis" / "metricas"
JANELA = 0.5


def direcao(dx: float, dy: float) -> str:
    if math.hypot(dx, dy) < 1.0:
        return "parado"
    ang = math.degrees(math.atan2(dy, dx)) % 360
    nomes = ["→", "↘", "↓", "↙", "←", "↖", "↑", "↗"]  # movimento do conteúdo na tela
    return nomes[int(((ang + 22.5) % 360) // 45)]


def lufs(arq: Path) -> float:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-vn", "-ac", "2", "-ar", "48000",
                        "-f", "f32le", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2)
    if len(a) < 48000 * 0.5:
        return float("nan")
    return round(pyln.Meter(48000, block_size=0.4).integrated_loudness(a), 1)


def medir(proxy: Path) -> dict:
    cap = cv2.VideoCapture(str(proxy))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    prev = None
    linhas, buf = [], []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        g32 = np.float32(cv2.resize(g, (270, 480) if g.shape[0] > g.shape[1] else (480, 270)))
        nit = cv2.Laplacian(g, cv2.CV_64F).var()
        dx = dy = 0.0
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, g32)
        prev = g32
        buf.append((g.mean(), nit, dx, dy))
        i += 1
        if i % max(1, round(fps * JANELA)) == 0:
            b = np.array(buf)
            mdx, mdy = b[:, 2].mean() * 2, b[:, 3].mean() * 2  # escala p/ 540 px
            jit = float(np.hypot(np.diff(b[:, 2]), np.diff(b[:, 3])).mean() * 2) if len(b) > 1 else 0
            linhas.append({"t": round((i / fps) - JANELA, 2), "brilho": round(b[:, 0].mean(), 1),
                           "nitidez": round(b[:, 1].mean(), 1), "mov_px_q": round(math.hypot(mdx, mdy), 2),
                           "tremor": round(jit, 2), "direcao": direcao(mdx, mdy)})
            buf = []
    cap.release()
    return {"fps": fps, "linhas": linhas}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    resumo = []
    for p in sorted(PROX.glob("*.mp4")):
        m = medir(p)
        ls = m["linhas"]
        if not ls:
            continue
        with open(OUT / f"{p.stem}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(ls[0].keys()))
            w.writeheader()
            w.writerows(ls)
        nome_orig = p.stem.rsplit("_", 1)[0]
        orig = next(iter(ORIG.glob(nome_orig + ".*")), None)
        nit = np.array([x["nitidez"] for x in ls])
        tre = np.array([x["tremor"] for x in ls])
        resumo.append({
            "clipe": p.stem, "dur_s": round(len(ls) * JANELA, 1),
            "brilho_med": round(np.mean([x["brilho"] for x in ls]), 1),
            "nitidez_med": round(float(np.median(nit)), 1),
            "tremor_med": round(float(np.median(tre)), 2),
            "pct_tremido": round(float((tre > 4).mean() * 100)),
            "lufs": lufs(orig) if orig else "",
        })
        print("ok", p.stem, flush=True)
    with open(OUT / "_resumo.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(resumo[0].keys()))
        w.writeheader()
        w.writerows(resumo)


if __name__ == "__main__":
    main()
