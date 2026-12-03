"""Gera proxies leves (540x960, H.264, mesmo fps e áudio) em media/working/proxies.

Servem para análise e prévias rápidas; a exportação final usa sempre os originais.
Uso: python -I project/proxies.py
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "media" / "originals"
OUT = ROOT / "media" / "working" / "proxies"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = json.loads((ROOT / "analysis" / "inventario.json").read_text(encoding="utf-8"))
    for it in inv:
        if it["tipo"] not in ("video", "live_photo"):
            continue
        src = ORIG / it["arquivo"]
        dst = OUT / (src.stem + "_" + src.suffix[1:].lower() + ".mp4")
        if dst.exists():
            continue
        esc = "540:960" if it["orientacao"] == "vertical" else "960:540"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale={esc}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k",
                        str(dst)], check=True)
        print("ok", dst.name, flush=True)


if __name__ == "__main__":
    main()
