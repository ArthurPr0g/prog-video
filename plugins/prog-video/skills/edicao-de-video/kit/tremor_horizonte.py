"""Tremor do HORIZONTE: rastreia só a faixa do céu/paisagem distante (sem paralaxe do primeiro plano).

Trepidação de carro = variação vertical e de rotação dessa faixa. Compara um arquivo tratado
com o mesmo trecho do original sem estabilização.
Uso: python project/tremor_horizonte.py <arquivo.mp4> <faixa_ini 0-1> <faixa_fim 0-1> [ss] [dur]
"""
import subprocess
import sys

import cv2
import numpy as np


def quadros(arq: str, ss: float | None, dur: float | None):
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None:
        cmd += ["-ss", str(ss)]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-i", arq, "-vf", "scale=540:960,format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 960, 540)


def main() -> None:
    arq, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    ss = float(sys.argv[4]) if len(sys.argv) > 4 else None
    dur = float(sys.argv[5]) if len(sys.argv) > 5 else None
    qs = quadros(arq, ss, dur)
    y0, y1 = int(960 * a), int(960 * b)
    dys = []
    for g0, g1 in zip(qs, qs[1:]):
        f0, f1 = np.float32(g0[y0:y1]), np.float32(g1[y0:y1])
        (dx, dy), _ = cv2.phaseCorrelate(f0, f1)
        dys.append(dy)
    dys = np.array(dys)
    # balanço = sobe-e-desce do horizonte em relação a uma trajetória bem suave (o que o olho percebe)
    traj = np.cumsum(dys)
    r = 45
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / 15) ** 2)
    k /= k.sum()
    suave = np.convolve(np.pad(traj, r, mode="reflect"), k, mode="valid")
    balanco = float(np.std(traj - suave))
    print(f"{arq.split(chr(92))[-1]}: tremor {np.mean(np.abs(dys)):.2f} px/q (p95 {np.percentile(np.abs(dys), 95):.2f}),"
          f" balanço {balanco:.2f} px, {len(qs)} quadros")


if __name__ == "__main__":
    main()
