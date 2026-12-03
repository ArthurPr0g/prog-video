"""Fase 6/7 - mixagem a partir de planning/montagem.json.

Barramentos: música (editada no compasso + ducking sob as falas), falas (limpas e niveladas),
ambiente (som real dos planos, baixo), efeitos (pop e whoosh do Mixkit).
Master: −14 LUFS integrado, limitador com teto −1,2 dBFS (true peak conferido depois com ffmpeg).
Saída: exports/render/mix_com_musica.wav, mix_sem_musica.wav e stems/*.wav
Uso: python project/mixar.py   (venv de análise: numpy, soundfile, pyloudnorm, pedalboard)
"""
import json
import subprocess
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from pedalboard import Compressor, HighpassFilter, Limiter, LowShelfFilter, Pedalboard, PeakFilter

ROOT = Path(__file__).resolve().parent.parent
W = ROOT / "media" / "working"
OUT = ROOT / "exports" / "render"
SR = 48000
MED = pyln.Meter(SR)

# Volumes-alvo (LUFS) de cada camada, medidos isoladamente
ALVO_FALA, ALVO_AMB, ALVO_MUSICA = -17.0, -31.0, -16.0
DUCK_DB = -12.0   # v6: a música começa do início e cai mais cheia sob a fala da chegada
SFX = {"pop": (W / "sfx" / "2356.wav", 0.04, -9.0), "pop_forte": (W / "sfx" / "2356.wav", 0.04, -5.0),
       "whoosh": (W / "sfx" / "1492.wav", 1.08, -7.0)}


def ler(arq: Path, filtro: str | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(arq)]
    if filtro:
        cmd += ["-af", filtro]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).copy()


def lufs(x: np.ndarray) -> float:
    return MED.integrated_loudness(x) if len(x) > SR * 0.45 else -70.0


def ganho_para(x: np.ndarray, alvo: float) -> np.ndarray:
    l = lufs(x)
    return x if l < -60 else x * 10 ** ((alvo - l) / 20)


def fades(x: np.ndarray, ini: float, fim: float) -> np.ndarray:
    n0, n1 = int(ini * SR), int(fim * SR)
    if n0:
        x[:n0] *= np.linspace(0, 1, n0)[:, None]
    if n1:
        x[-n1:] *= np.linspace(1, 0, n1)[:, None]
    return x


def colocar(bus: np.ndarray, x: np.ndarray, t: float) -> None:
    a = int(round(t * SR))
    if a < 0:
        x, a = x[-a:], 0
    b = min(len(bus), a + len(x))
    bus[a:b] += x[: b - a]


def main() -> None:
    m = json.loads((ROOT / "planning" / "montagem.json").read_text(encoding="utf-8"))
    fps = m["fps"]
    T = m["durFrames"] / fps
    N = int(round(T * SR))
    musica, fala, amb, efx = (np.zeros((N, 2), np.float32) for _ in range(4))
    janelas_fala = []

    # ---------- falas e ambiente (som real dos planos) ----------
    voz = Pedalboard([HighpassFilter(110), LowShelfFilter(250, -2.5), PeakFilter(3200, 2.5, 0.9),
                      Compressor(threshold_db=-24, ratio=3, attack_ms=8, release_ms=120)])
    for c in m["clips"]:
        if c["tipo"] != "video" or c.get("audio") == "mudo" or abs(c.get("rate", 1) - 1) > 0.01:
            continue
        t0, dur = c["from"] / fps, c["dur"] / fps
        if c["audio"] == "dialogo":
            x = ler(W / c["wav"], "afftdn=nf=-28:tn=1")
        else:
            x = ler(W / c["wav"])
        lead = c.get("audioLead", 0.0)   # J-cut: o som do plano começa antes da imagem
        a = int(max(0.0, c["srcIn"] - lead) * SR)
        x = x[a: a + int((dur + lead) * SR)]
        t0 -= lead
        if c["audio"] == "dialogo":
            x = voz(x.T, SR).T.astype(np.float32)
            x = fades(ganho_para(x, ALVO_FALA), 0.06, 0.08)
            colocar(fala, x, t0)
            for l in c["legendas"]:
                janelas_fala.append((t0 + l["from"] / fps - 0.25, t0 + l["to"] / fps + 0.1))
        else:
            x = HighpassFilter(90)(x.T, SR).T.astype(np.float32)
            colocar(amb, fades(ganho_para(x, ALVO_AMB), 0.08, 0.1), t0)

    # ---------- música: segmentos editados no compasso + crossfade curto ----------
    fonte = ler(W / m["musica"]["arquivo"])
    xf = int(0.03 * SR)
    for s in m["musica"]["segmentos"]:
        a, b = int(s["tl_ini"] * SR), min(N, int(s["tl_fim"] * SR))
        src = fonte[int(s["src_ini"] * SR): int(s["src_ini"] * SR) + (b - a) + xf].copy()
        if a > 0:  # entrada do segmento com crossfade de potência constante
            src[:xf] *= np.sin(np.linspace(0, np.pi / 2, xf))[:, None]
            musica[a - xf: a] *= np.cos(np.linspace(0, np.pi / 2, xf))[:, None]
            colocar(musica, src[:xf], (a - xf) / SR)
            colocar(musica, src[xf: xf + (b - a)], a / SR)
        else:
            colocar(musica, src[: b - a], 0)
    musica = ganho_para(musica, ALVO_MUSICA)
    musica = fades(musica, 0.0, m["musica"]["fade_out"])
    # ducking sob as falas (rampas de 0,25 s)
    env = np.zeros(N, np.float32)
    for a, b in janelas_fala:
        env[max(0, int(a * SR)): min(N, int(b * SR))] = 1
    k = int(0.25 * SR)
    cs = np.concatenate([[0.0], np.cumsum(env, dtype=np.float64)])   # média móvel O(N)
    idx = np.arange(N)
    lo, hi = np.clip(idx - k // 2, 0, N), np.clip(idx + k // 2, 0, N)
    env = ((cs[hi] - cs[lo]) / np.maximum(1, hi - lo)).astype(np.float32)
    musica *= (10 ** (DUCK_DB * env / 20))[:, None]

    # ---------- efeitos ----------
    for e in m["sfx"]:
        arq, pico, ganho = SFX[e["tipo"]]
        x = ler(arq)
        x *= 10 ** (ganho / 20) / (np.abs(x).max() + 1e-9)
        colocar(efx, x, e["t"] - pico)

    # ---------- master ----------
    stems = OUT / "stems"
    stems.mkdir(parents=True, exist_ok=True)
    for nome, bus in (("musica", musica), ("falas", fala), ("ambiente", amb), ("efeitos", efx)):
        sf.write(stems / f"{nome}.wav", bus, SR, subtype="PCM_24")
    final = Pedalboard([Compressor(threshold_db=-14, ratio=1.8, attack_ms=20, release_ms=200)])
    lim = Limiter(threshold_db=-1.5, release_ms=80)
    for nome, mix in (("mix_com_musica", musica + fala + amb + efx), ("mix_sem_musica", fala + amb * 1.6 + efx)):
        y = final(mix.T, SR).T
        # o Limiter da JUCE aplica ganho de compensação: alterna normalizar e limitar até convergir
        for _ in range(6):
            y = ganho_para(y, -14.0)
            pico = 20 * np.log10(np.abs(y).max() + 1e-9)
            if pico <= -1.5:
                break
            lim.reset()
            y = lim(y.T.astype(np.float32), SR).T * 10 ** (-1.6 / 20)
        sf.write(OUT / f"{nome}.wav", y, SR, subtype="PCM_24")
        print(f"{nome}: {lufs(y):.1f} LUFS, pico {20 * np.log10(np.abs(y).max() + 1e-9):.1f} dBFS")


if __name__ == "__main__":
    main()
