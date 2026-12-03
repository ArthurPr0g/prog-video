"""Fase 8 - confere o equilíbrio da mixagem: voz acima da música em cada fala, efeitos não exagerados.

Critério: fala pelo menos 8 LU acima da música na janela da legenda; efeitos até ~6 LU acima da música.
Uso: python project/verificar_mix.py
"""
import json
from pathlib import Path

import pyloudnorm as pyln
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
ST = ROOT / "exports" / "render" / "stems"
SR = 48000
M = pyln.Meter(SR, block_size=0.4)


def L(x) -> float:
    try:
        return M.integrated_loudness(x) if len(x) >= SR * 0.4 else float("nan")
    except ValueError:
        return float("nan")


def main() -> None:
    m = json.loads((ROOT / "planning" / "montagem.json").read_text(encoding="utf-8"))
    mu, _ = sf.read(ST / "musica.wav")
    fa, _ = sf.read(ST / "falas.wav")
    ef, _ = sf.read(ST / "efeitos.wav")
    fps = m["fps"]
    for c in m["clips"]:
        for l in c.get("legendas", []):
            a, b = int((c["from"] + l["from"]) / fps * SR), int((c["from"] + l["to"]) / fps * SR)
            lf, lm = L(fa[a:b]), L(mu[a:b])
            ok = "OK" if lf - lm >= 8 else "BAIXA"
            print(f"{c['id']:4} fala {lf:6.1f}  música {lm:6.1f}  diferença {lf - lm:5.1f} LU  {ok}  '{l['t'][:34]}'")
    for e in m["sfx"]:
        a, b = int((e["t"] - 0.2) * SR), int((e["t"] + 0.4) * SR)
        print(f"{e['tipo']:6} {e['t']:6.2f}s  efeito {L(ef[a:b]):6.1f}  música {L(mu[a:b]):6.1f}")


if __name__ == "__main__":
    main()
