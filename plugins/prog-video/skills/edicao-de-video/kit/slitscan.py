"""Verificação visual independente do balanço: slit-scan.

Pega a coluna central de cada quadro e põe lado a lado no tempo. Horizonte estável = linha reta;
trepidação = linha ondulada. Gera uma imagem com vários arquivos empilhados para comparar.
Uso: python project/slitscan.py saida.jpg arq1[@ss@dur] arq2 ...
"""
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _fonte(tam, negrito=True):
    """Arial no Windows, Arial/DejaVu no macOS e Linux; sem nenhuma, a fonte padrão do Pillow."""
    nomes = (["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"] if negrito
             else ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf"])
    for nome in nomes:
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            pass
    try:
        return ImageFont.load_default(tam)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def coluna(arg: str) -> np.ndarray:
    partes = arg.split("@")
    cmd = ["ffmpeg", "-v", "error"]
    if len(partes) == 3:
        cmd += ["-ss", partes[1], "-t", partes[2]]
    cmd += ["-i", partes[0], "-vf", "scale=540:960,crop=6:960:267:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    q = np.frombuffer(raw, np.uint8).reshape(-1, 960, 6, 3)
    return np.concatenate([x[:, 2:4] for x in q], axis=1)   # 2 px por quadro


def main() -> None:
    saida, arqs = sys.argv[1], sys.argv[2:]
    imgs = [Image.fromarray(coluna(a)) for a in arqs]
    w = max(i.width for i in imgs)
    g = Image.new("RGB", (w, 960 * len(imgs)), "black")
    f = _fonte(16)
    for k, (im, a) in enumerate(zip(imgs, arqs)):
        g.paste(im, (0, 960 * k))
        ImageDraw.Draw(g).text((4, 960 * k + 4), a.split("\\")[-1].split("@")[0], fill="yellow", font=f)
    g.save(saida, quality=90)


if __name__ == "__main__":
    main()
