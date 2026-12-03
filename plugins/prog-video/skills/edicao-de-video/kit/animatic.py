"""Animatic (prévia de baixa resolução) a partir de planning/edl_vN.json.

Só serve para validar ordem e duração: usa os proxies, áudio original sem mixagem,
rótulos e legendas simples. Gera também um storyboard (1 quadro por plano).
Uso: python -I project/animatic.py planning/edl_v0.json
Saída: exports/previas/animatic_<versao>.mp4 e analysis/storyboard_<versao>.jpg
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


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
PROX = ROOT / "media" / "working" / "proxies"
ORIG = ROOT / "media" / "originals" / "iphone"
W, H, FPS = 540, 960, 30
FONTE = _fonte_ffmpeg()
COMUM = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k"]


def txt(tmp: Path, nome: str, conteudo: str) -> str:
    p = tmp / nome
    p.write_text(conteudo, encoding="utf-8")
    return str(p).replace("\\", "/").replace(":", "\\:")


def textos(p: dict, tmp: Path) -> str:
    f = [f"drawtext={FONTE}textfile='{txt(tmp, f'n{p['id']}.txt', f'#{p['id']}  {p['ato']}')}'"
         ":x=12:y=12:fontsize=18:fontcolor=white@0.8:box=1:boxcolor=black@0.5"]
    if p.get("rotulo"):
        f.append(f"drawtext={FONTE}textfile='{txt(tmp, f'r{p['id']}.txt', p['rotulo'])}'"
                 ":x=(w-tw)/2:y=300:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8")
    if p.get("legenda"):
        f.append(f"drawtext={FONTE}textfile='{txt(tmp, f'l{p['id']}.txt', p['legenda'])}'"
                 ":x=(w-tw)/2:y=h-330:fontsize=17:fontcolor=yellow:box=1:boxcolor=black@0.6:boxborderw=6")
    return ",".join(f)


def segmento(p: dict, tmp: Path, dst: Path) -> None:
    base = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"
    if p["tipo"] == "video":
        src = PROX / f"{p['arq']}.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(p["ini"]), "-t", f"{p['fim'] - p['ini']:.3f}",
               "-i", str(src), "-vf", f"{base},{textos(p, tmp)}", "-af", "aresample=48000", *COMUM, str(dst)]
    elif p["tipo"] == "foto":
        src = ORIG / p["arq"]
        vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"boxblur=20[bg];[b]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},"
              f"{textos(p, tmp)}[v]")
        cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(p["dur"]), "-i", str(src),
               "-f", "lavfi", "-t", str(p["dur"]), "-i", "anullsrc=r=48000:cl=stereo",
               "-filter_complex", vf, "-map", "[v]", "-map", "1:a", *COMUM, str(dst)]
    else:  # cartao
        vf = (f"drawtext={FONTE}textfile='{txt(tmp, f'c{p['id']}.txt', p['texto'])}'"
              f":x=(w-tw)/2:y=(h-th)/2:fontsize=24:fontcolor=white:line_spacing=10,{textos(p, tmp)}")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", str(p["dur"]),
               "-i", f"color=c=0x101418:s={W}x{H}:r={FPS}", "-f", "lavfi", "-t", str(p["dur"]),
               "-i", "anullsrc=r=48000:cl=stereo", "-vf", vf, "-map", "0:v", "-map", "1:a", *COMUM, str(dst)]
    subprocess.run(cmd, check=True)


def storyboard(segs: list[Path], planos: list[dict], dst: Path) -> None:
    font = _fonte(15)
    thumbs = []
    for s, p in zip(segs, planos):
        dur = p.get("dur") or (p["fim"] - p["ini"])
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur / 2:.2f}", "-i", str(s), "-frames:v", "1",
                            "-vf", "scale=180:320", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True, check=True)
        im = Image.open(__import__("io").BytesIO(r.stdout)).convert("RGB")
        cell = Image.new("RGB", (180, 372), "black")
        cell.paste(im, (0, 0))
        d = ImageDraw.Draw(cell)
        d.text((4, 324), f"#{p['id']}  {dur:.1f}s", fill="yellow", font=font)
        d.text((4, 344), p["funcao"][:24], fill="white", font=font)
        thumbs.append(cell)
    cols = 10
    rows = math.ceil(len(thumbs) / cols)
    g = Image.new("RGB", (cols * 184, rows * 376), "black")
    for i, t in enumerate(thumbs):
        g.paste(t, ((i % cols) * 184, (i // cols) * 376))
    g.save(dst, quality=85)


def main() -> None:
    edl_path = ROOT / sys.argv[1]
    edl = json.loads(edl_path.read_text(encoding="utf-8"))
    versao = edl_path.stem.replace("edl_", "")
    out = ROOT / "exports" / "previas"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        segs = []
        for p in edl["planos"]:
            s = tmp / f"s{p['id']:03d}.mp4"
            segmento(p, tmp, s)
            segs.append(s)
        lista = tmp / "lista.txt"
        lista.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs), encoding="utf-8")
        dst = out / f"animatic_{versao}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                        "-c", "copy", "-movflags", "+faststart", str(dst)], check=True)
        storyboard(segs, edl["planos"], ROOT / "analysis" / f"storyboard_{versao}.jpg")
    dur = sum(p.get("dur") or (p["fim"] - p["ini"]) for p in edl["planos"])
    print(f"ok {dst.name}: {len(edl['planos'])} planos, {dur:.1f}s")


if __name__ == "__main__":
    main()
