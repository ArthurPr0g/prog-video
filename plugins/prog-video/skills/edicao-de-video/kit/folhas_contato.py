"""Fase 1/2 - folhas de contato para assistir ao material rapidamente.

- Vídeos: grade de quadros com o tempo (s) gravado em cada um.
- Fotos e Live Photos: grade única com o nome do arquivo.
Saída: analysis/contact-sheets/. Não altera os originais.
Uso: python -I project/folhas_contato.py
"""
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def _fonte_ffmpeg():
    """Arquivo de fonte para o drawtext do FFmpeg (vazio = fonte padrão do fontconfig)."""
    for p in ("C:/Windows/Fonts/arialbd.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
        if Path(p).exists():
            return "fontfile='" + p.replace(":", "\\:") + "':"
    return ""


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

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "media" / "originals"
OUT = ROOT / "analysis" / "contact-sheets"
FONT = _fonte_ffmpeg()


def sheet_video(item: dict) -> None:
    src = ORIG / item["arquivo"]
    dur = float(item["duracao_s"])
    n = max(6, min(24, round(dur / 1.0)))  # ~1 quadro/s, entre 6 e 24
    cols = 6
    rows = math.ceil(n / cols)
    w = 240 if item["orientacao"] == "vertical" else 320
    vf = (
        f"fps={n / dur:.5f},scale={w}:-2,"
        f"drawtext={FONT}text='%{{pts\\:hms}}':x=6:y=6:fontsize=18:"
        f"fontcolor=yellow:box=1:boxcolor=black@0.6,"
        f"tile={cols}x{rows}:padding=4:color=black"
    )
    dst = OUT / (Path(item["arquivo"]).stem + "_" + Path(item["arquivo"]).suffix[1:].lower() + ".jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-frames:v", "1",
                    "-q:v", "4", str(dst)], check=True)


def grid_fotos(items: list[dict], nome: str) -> None:
    thumbs = []
    font = _fonte(20)
    for it in items:
        im = ImageOps.exif_transpose(Image.open(ORIG / it["arquivo"])).convert("RGB")
        im.thumbnail((300, 300))
        cell = Image.new("RGB", (300, 330), "black")
        cell.paste(im, ((300 - im.width) // 2, 30 + (300 - im.height) // 2))
        ImageDraw.Draw(cell).text((6, 4), f"{Path(it['arquivo']).name}  {it.get('data_local', '')[11:16]}",
                                  fill="yellow", font=font)
        thumbs.append(cell)
    cols = 6
    rows = math.ceil(len(thumbs) / cols)
    g = Image.new("RGB", (cols * 304, rows * 334), "black")
    for i, t in enumerate(thumbs):
        g.paste(t, ((i % cols) * 304, (i // cols) * 334))
    g.save(OUT / nome, quality=85)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = json.loads((ROOT / "analysis" / "inventario.json").read_text(encoding="utf-8"))
    for it in inv:
        if it["tipo"] == "video":
            sheet_video(it)
            print("ok", it["arquivo"])
    fotos = [it for it in inv if it["tipo"] == "foto" and it["arquivo"].startswith("iphone/")]
    grid_fotos(fotos, "_fotos.jpg")
    print("ok fotos", len(fotos))


if __name__ == "__main__":
    main()
