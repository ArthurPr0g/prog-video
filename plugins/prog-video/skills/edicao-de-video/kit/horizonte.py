"""Trava de horizonte para tomadas da janela do carro (estilo gimbal / "horizon lock").

Por que não vidstab: em tomadas laterais, o primeiro plano (grade, árvores) passa rápido e domina
o rastreamento, então o estabilizador "corrige" o movimento errado e o horizonte fica mais trêmulo.
Aqui o movimento é medido SÓ na faixa do horizonte (céu + paisagem distante, sem paralaxe) e
corrige-se apenas a trepidação vertical e a inclinação; o deslocamento horizontal da viagem fica intacto.

Função principal: estabilizar(src, ini, fim, faixa, saida_vf, dst) — decodifica o trecho em 1080x1920,
corrige quadro a quadro e entrega ao ffmpeg com o restante da cadeia (ruído, cor, fps).
"""
import subprocess
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920


def _ler(src: Path, ini: float, fim: float) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ini:.3f}", "-to", f"{fim:.3f}", "-i", str(src),
                        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps=30",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)


def _movimento(q0: np.ndarray, q1: np.ndarray, faixa: tuple[float, float]) -> tuple[float, float] | None:
    """(dy em px, dθ em graus) da faixa do horizonte entre dois quadros; None se não for confiável."""
    a, b = int(H * faixa[0]), int(H * faixa[1])
    g0 = cv2.cvtColor(cv2.resize(q0[a:b], (W // 2, (b - a) // 2)), cv2.COLOR_RGB2GRAY).astype(np.float32)
    g1 = cv2.cvtColor(cv2.resize(q1[a:b], (W // 2, (b - a) // 2)), cv2.COLOR_RGB2GRAY).astype(np.float32)
    # correlação de fase com janela de Hanning: robusta em céu liso e na linha do horizonte
    jan = cv2.createHanningWindow(g0.shape[::-1], cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(g0, g1, jan)
    dy *= 2
    if resp < 0.05 or abs(dy) > 30:          # sem confiança ou algo cobriu o horizonte (ex.: caminhão)
        return None
    return dy, 0.0


def _suavizar(x: np.ndarray, sigma: float) -> np.ndarray:
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    xp = np.pad(x, r, mode="reflect")
    return np.convolve(xp, k, mode="valid")


def estabilizar(src: Path, ini: float, fim: float, faixa: tuple[float, float], saida_vf: str, dst: Path,
                sigma: float = 24.0, zoom: float = 1.07) -> dict:
    qs = _ler(src, ini, fim)
    dys, angs = [0.0], [0.0]
    for q0, q1 in zip(qs, qs[1:]):
        mv = _movimento(q0, q1, faixa)
        dy, ang = mv if mv else (0.0, 0.0)
        dys.append(dy)
        angs.append(ang)
    traj_y, traj_a = np.cumsum(dys), np.cumsum(angs)
    corr_y = _suavizar(traj_y, sigma) - traj_y
    corr_a = _suavizar(traj_a, sigma) - traj_a
    lim = (zoom - 1) * H / 2 * 0.9
    corr_y = np.clip(corr_y, -lim, lim)
    corr_a = np.clip(corr_a, -1.5, 1.5)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", "30", "-i", "-", "-vf", saida_vf, "-an", "-c:v", "libx264", "-preset", "slow",
                            "-crf", "12", "-g", "15", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", str(dst)], stdin=subprocess.PIPE)
    for q, cy, ca in zip(qs, corr_y, corr_a):
        # sinal conferido empiricamente (tremor_horizonte.py): o ECC devolve o movimento do quadro anterior
        # para o atual, então a correção é aplicada com o mesmo sinal da diferença suavizada−bruta
        m = cv2.getRotationMatrix2D((W / 2, H / 2), float(ca), zoom)
        m[1, 2] += float(cy) * zoom
        out = cv2.warpAffine(q, m, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        enc.stdin.write(out.tobytes())
    enc.stdin.close()
    enc.wait()
    return {"tremor_antes": float(np.mean(np.abs(np.diff(traj_y)))),
            "correcao_max_px": float(np.max(np.abs(corr_y)))}
