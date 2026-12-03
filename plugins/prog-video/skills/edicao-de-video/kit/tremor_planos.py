"""Mede o tremor (variação do deslocamento quadro a quadro) dos intermediários tratados.

Tremor = média de |Δ(deslocamento)| em px/quadro na escala 540x960. Abaixo de ~1,5 parece gimbal;
acima de 4 incomoda no celular. Uso: python project/tremor_planos.py p07 p26 ...
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for pid in sys.argv[1:]:
    cap = cv2.VideoCapture(str(ROOT / "media" / "working" / "planos" / f"{pid}.mp4"))
    prev, desl = None, []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = np.float32(cv2.cvtColor(cv2.resize(fr, (270, 480)), cv2.COLOR_BGR2GRAY))
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, g)
            desl.append((dx * 2, dy * 2))
        prev = g
    d = np.array(desl)
    jit = float(np.mean(np.hypot(np.diff(d[:, 0]), np.diff(d[:, 1])))) if len(d) > 2 else 0
    vert = float(np.mean(np.abs(np.diff(d[:, 1])))) if len(d) > 2 else 0
    print(f"{pid}: tremor {jit:.2f} px/q (vertical {vert:.2f}), {len(desl) + 1} quadros")
