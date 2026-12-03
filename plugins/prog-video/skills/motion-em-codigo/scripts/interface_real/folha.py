"""Folha de contato de um clipe capturado (PNG com transparência sobre fundo escuro, com o número do quadro).
Uso: python -I captura/folha.py <clipe> <q1,q2,...> [colunas] [escala]"""
import sys
from pathlib import Path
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

clipe, lista = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
esc = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
pasta = Path(__file__).parent.parent / 'publico' / 'quadros' / clipe
ims = []
for q in lista:
    im = Image.open(pasta / f'{q:04d}.png').convert('RGBA')
    im = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
    fundo = Image.new('RGBA', im.size, (34, 37, 44, 255))
    fundo.alpha_composite(im)
    d = ImageDraw.Draw(fundo)
    d.text((6, im.height - 18), f'q{q}  {q/60:.2f}s', fill=(255, 220, 120, 255), font=_fonte(13, negrito=False))
    ims.append(fundo)
w, h = ims[0].size
linhas = (len(ims) + cols - 1) // cols
folha = Image.new('RGBA', (w * cols, h * linhas), (0, 0, 0, 255))
for i, im in enumerate(ims):
    folha.paste(im, ((i % cols) * w, (i // cols) * h))
saida = Path(__file__).parent / f'folha-{clipe}.png'
folha.convert('RGB').save(saida)
print(saida)
