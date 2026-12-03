"""Mede batidas, compassos e mudanças de seção de uma trilha (para alinhar cortes à música).

Uso: python project/musica_marcas.py <id_mixkit>
Saída: media/working/musica/<id>_marcas.json  {bpm, batidas[], compassos[], secoes[{t, delta_db}]}
"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "media" / "working" / "musica"


def main() -> None:
    mid = sys.argv[1]
    y, sr = librosa.load(str(DIR / "candidatas" / f"{mid}.mp3"), sr=44100, mono=True)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=512, units="time", tightness=120)
    bpm = float(np.atleast_1d(tempo)[0])
    # fase do compasso: a batida com mais grave (bumbo) marca o "1"
    S = np.abs(librosa.stft(y, hop_length=512))
    grave = S[: int(150 / (sr / 2048))].mean(0)
    fr = librosa.time_to_frames(beats, sr=sr, hop_length=512)
    forca = [grave[max(0, f - 2): f + 3].mean() for f in fr]
    fase = int(np.argmax([np.mean(forca[k::4]) for k in range(4)]))
    compassos = [float(b) for b in beats[fase::4]]
    # mudanças de seção: saltos de volume (janela de 1 compasso) entre compassos
    rms = librosa.feature.rms(y=y, hop_length=512)[0]
    db = librosa.amplitude_to_db(rms + 1e-9)
    def media(t0, t1):
        a, b = librosa.time_to_frames([t0, t1], sr=sr, hop_length=512)
        return float(db[a:max(a + 1, b)].mean())
    secoes = []
    for i in range(1, len(compassos) - 1):
        antes = media(compassos[i - 1], compassos[i])
        depois = media(compassos[i], compassos[i + 1])
        if abs(depois - antes) >= 3:
            secoes.append({"t": round(compassos[i], 3), "delta_db": round(depois - antes, 1)})
    out = {"id": mid, "bpm": round(bpm, 2), "dur": round(len(y) / sr, 3),
           "batidas": [round(float(b), 3) for b in beats], "compassos": [round(c, 3) for c in compassos],
           "secoes": secoes}
    (DIR / f"{mid}_marcas.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"bpm {bpm:.1f}, compasso {60 / bpm * 4:.3f}s, seções:", secoes)


if __name__ == "__main__":
    main()
