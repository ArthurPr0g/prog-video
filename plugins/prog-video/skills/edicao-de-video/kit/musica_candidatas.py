"""Busca trilhas no Mixkit (licença Stock Music Free: permite vídeo em mídias sociais),
baixa e mede BPM, duração e curva de energia para achar músicas que crescem até um ápice.

Uso: python project/musica_candidatas.py   (venv de análise; precisa de librosa)
Saída: media/working/musica/candidatas/*.mp3 e analysis/musica_candidatas.csv
"""
import csv
import html
import re
import urllib.request
from pathlib import Path

import librosa
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "media" / "working" / "musica" / "candidatas"
TAGS = ["cinematic", "corporate", "travel", "inspirational", "motivational", "epic"]
UA = {"User-Agent": "Mozilla/5.0"}


def get(url: str) -> str:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "ignore")


def listar() -> dict[str, dict]:
    faixas: dict[str, dict] = {}
    for tag in TAGS:
        try:
            h = get(f"https://mixkit.co/free-stock-music/tag/{tag}/")
        except Exception:  # noqa: BLE001
            continue
        # cada card: título ... preview mp3
        for m in re.finditer(r'item-grid-card__title[^>]*>(.*?)</', h, re.S):
            titulo = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
            prox = re.search(r'assets\.mixkit\.co/music/(\d+)/\1\.mp3', h[m.end():m.end() + 4000])
            if prox and prox.group(1) not in faixas:
                faixas[prox.group(1)] = {"id": prox.group(1), "titulo": titulo, "tag": tag}
    return faixas


def analisar(arq: Path) -> dict:
    y, sr = librosa.load(str(arq), sr=22050, mono=True)
    dur = len(y) / sr
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    rms = librosa.feature.rms(y=y, hop_length=2205)[0]  # 0,1 s
    db = librosa.amplitude_to_db(rms + 1e-9)
    janela = int(len(db) * 0.25) or 1
    ini, fim = db[:janela].mean(), db[-janela:].mean()
    pico_t = float(np.argmax(np.convolve(db, np.ones(30) / 30, "same")) * 0.1)
    return {"dur_s": round(dur, 1), "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
            "faixa_dinamica_db": round(float(np.percentile(db, 95) - np.percentile(db, 20)), 1),
            "inicio_db": round(float(db[: int(10 / 0.1)].mean()), 1),
            "pico_s": round(pico_t, 1), "cresce_db": round(float(db[int(len(db) * .5):].mean() - db[: int(len(db) * .25)].mean()), 1),
            "fim_vs_ini": round(float(fim - ini), 1)}


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    faixas = listar()
    print(len(faixas), "faixas listadas")
    linhas = []
    for f in faixas.values():
        dst = DEST / f"{f['id']}.mp3"
        if not dst.exists():
            try:
                dst.write_bytes(urllib.request.urlopen(urllib.request.Request(
                    f"https://assets.mixkit.co/music/{f['id']}/{f['id']}.mp3", headers=UA), timeout=60).read())
            except Exception as e:  # noqa: BLE001
                print("falhou", f["id"], e)
                continue
        f.update(analisar(dst))
        linhas.append(f)
        print(f["id"], f["titulo"], f["bpm"], f["dur_s"], flush=True)
    with open(ROOT / "analysis" / "musica_candidatas.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main()
