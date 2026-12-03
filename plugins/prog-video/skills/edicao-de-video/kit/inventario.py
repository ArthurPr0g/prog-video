"""Fase 1 - inventário técnico das mídias originais.

Lê media/originals (sem alterar nada) e gera analysis/inventario.csv e .json.
Uso: python -I project/inventario.py
"""
import csv
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from PIL import ExifTags, Image

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "media" / "originals"
OUT = ROOT / "analysis"
VIDEO = {".mov", ".mp4", ".m4v"}
AUDIO = {".m4a", ".wav", ".mp3", ".aac"}
FOTO = {".jpg", ".jpeg", ".png", ".heic"}


def probe(p: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
        capture_output=True, text=True, encoding="utf-8",
    )
    return json.loads(r.stdout or "{}")


def local_time(iso: str | None) -> str:
    """creation_time do ffprobe vem em UTC; São Paulo = UTC-3."""
    if not iso:
        return ""
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (t - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return iso


def info_video(p: Path) -> dict:
    d = probe(p)
    fmt = d.get("format", {})
    tags = {k.lower(): v for k, v in fmt.get("tags", {}).items()}
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    w, h = v.get("width", 0), v.get("height", 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    num, den = (v.get("avg_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = round(float(num) / float(den), 2) if float(den) else 0
    dovi = any("dovi" in json.dumps(sd).lower() for sd in v.get("side_data_list", []) or [])
    dur = float(fmt.get("duration", 0))
    # Live Photo: MOV curto (< 4 s) com JPG do mesmo nome
    live = p.suffix.lower() == ".mov" and dur < 4.0 and any(
        (p.with_suffix(s)).exists() for s in (".JPG", ".JPEG", ".jpg", ".jpeg"))
    return {
        "tipo": "live_photo" if live else "video",
        "duracao_s": round(dur, 2),
        "largura": w, "altura": h,
        "orientacao": "vertical" if h > w else ("horizontal" if w > h else "quadrado"),
        "fps": fps,
        "codec": v.get("codec_name", ""),
        "hdr": (v.get("color_transfer") or "") + (" +DolbyVision" if dovi else ""),
        "audio": f"{a.get('codec_name')} {a.get('channels')}ch" if a else "sem áudio",
        "data_local": local_time(tags.get("creation_time")),
        "data_apple": tags.get("com.apple.quicktime.creationdate", ""),
        "aparelho": tags.get("com.apple.quicktime.model", ""),
        "gps": tags.get("com.apple.quicktime.location.iso6709", ""),
    }


def info_audio(p: Path) -> dict:
    d = probe(p)
    fmt = d.get("format", {})
    tags = {k.lower(): v for k, v in fmt.get("tags", {}).items()}
    return {"tipo": "audio", "duracao_s": round(float(fmt.get("duration", 0)), 2),
            "data_local": local_time(tags.get("creation_time")), "aparelho": tags.get("encoder", "")}


def info_foto(p: Path) -> dict:
    out = {"tipo": "foto"}
    try:
        im = Image.open(p)
        exif = im.getexif()
        base = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
        sub = {ExifTags.TAGS.get(k, k): v for k, v in exif.get_ifd(0x8769).items()}
        w, h = im.size
        if base.get("Orientation") in (6, 8):
            w, h = h, w
        out.update({
            "largura": w, "altura": h,
            "orientacao": "vertical" if h > w else ("horizontal" if w > h else "quadrado"),
            "data_local": str(sub.get("DateTimeOriginal", base.get("DateTime", ""))).replace(":", "-", 2),
            "aparelho": f"{base.get('Make', '')} {base.get('Model', '')}".strip(),
            "gps": "sim" if exif.get_ifd(0x8825) else "",
        })
    except Exception as e:  # noqa: BLE001
        out["obs"] = f"erro EXIF: {e}"
    return out


def main() -> None:
    rows = []
    for p in sorted(ORIG.rglob("*")):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext in VIDEO:
            i = info_video(p)
        elif ext in AUDIO:
            i = info_audio(p)
        elif ext in FOTO:
            i = info_foto(p)
        else:
            i = {"tipo": "outro"}
        i["arquivo"] = str(p.relative_to(ORIG)).replace("\\", "/")
        i["tamanho_mb"] = round(p.stat().st_size / 2**20, 1)
        rows.append(i)
    rows.sort(key=lambda r: (r.get("data_apple") or r.get("data_local") or "9999", r["arquivo"]))
    cols = ["arquivo", "tipo", "data_local", "data_apple", "duracao_s", "largura", "altura", "orientacao",
            "fps", "codec", "hdr", "audio", "aparelho", "gps", "tamanho_mb", "obs"]
    OUT.mkdir(exist_ok=True)
    with open(OUT / "inventario.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    (OUT / "inventario.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)} itens -> analysis/inventario.csv")


if __name__ == "__main__":
    main()
