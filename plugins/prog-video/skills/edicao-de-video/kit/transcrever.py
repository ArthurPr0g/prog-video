"""Fase 2 - transcrição com marcação de tempo (faster-whisper na GPU).

Ambiente: %LOCALAPPDATA%\\venvs\\whisper (ver project/requirements-analise.txt).
Uso:
  python project/transcrever.py clipes      -> vídeos + Live Photos (sem VAD, com palavras)
  python project/transcrever.py palestras   -> 8 gravações do treinamento (com VAD, em lote)
  python project/transcrever.py <arquivo>   -> um arquivo qualquer
Saída: analysis/transcricoes/<nome>.json e .txt
"""
import json
import os
import site
import subprocess
import sys
import time
from pathlib import Path

# DLLs do CUDA (cuBLAS/cuDNN) instaladas via pip no Windows
for sp in site.getsitepackages():
    for sub in ("nvidia/cublas/bin", "nvidia/cudnn/bin", "nvidia/cuda_nvrtc/bin"):
        d = Path(sp) / sub
        if d.is_dir() and hasattr(os, "add_dll_directory"):  # só existe no Windows
            os.add_dll_directory(str(d))
            os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]

import numpy as np  # noqa: E402
from faster_whisper import BatchedInferencePipeline, WhisperModel  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "media" / "originals"
OUT = ROOT / "analysis" / "transcricoes"
MODELO = "large-v3"


def fmt(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m):02d}:{s:05.2f}"


def carregar_audio(arq: Path, limpar: bool = False) -> np.ndarray:
    """Decodifica com o ffmpeg do sistema para 16 kHz mono float32 (evita depender do PyAV).
    limpar=True: corta vento/motor (passa-alta), tira ruído de fundo e normaliza a voz."""
    filtro = ["-af", "highpass=f=150,lowpass=f=7500,afftdn=nf=-25,dynaudnorm=p=0.9"] if limpar else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-vn", *filtro, "-ac", "1", "-ar", "16000",
                        "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def transcrever(model, arq: Path, palestra: bool) -> None:
    t0 = time.time()
    audio = carregar_audio(arq, limpar=not palestra)
    if palestra:
        pipe = BatchedInferencePipeline(model=model)
        segs, info = pipe.transcribe(audio, language="pt", batch_size=16, vad_filter=True,
                                     word_timestamps=False)
    else:
        segs, info = model.transcribe(audio, language="pt", vad_filter=False, word_timestamps=True,
                                      beam_size=5, condition_on_previous_text=False,
                                      # não descarta nada: a coluna "fala?" no .txt diz o quanto confiar
                                      no_speech_threshold=None)
    dados = []
    for s in segs:
        item = {"ini": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(),
                "no_speech": round(s.no_speech_prob, 2), "logprob": round(s.avg_logprob, 2)}
        if s.words:
            item["palavras"] = [{"p": w.word, "i": round(w.start, 2), "f": round(w.end, 2),
                                 "conf": round(w.probability, 2)} for w in s.words]
        dados.append(item)
    OUT.mkdir(parents=True, exist_ok=True)
    nome = arq.stem + "_" + arq.suffix[1:].lower()
    (OUT / f"{nome}.json").write_text(json.dumps({"arquivo": str(arq.relative_to(ORIG)), "modelo": MODELO,
                                                  "duracao": info.duration, "segmentos": dados},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = [f"[{fmt(d['ini'])}-{fmt(d['fim'])}] {d['texto']}"
              + (f"  (fala? {1 - d['no_speech']:.0%})" if not palestra else "") for d in dados]
    (OUT / f"{nome}.txt").write_text("\n".join(linhas) or "(sem fala detectada)", encoding="utf-8")
    print(f"ok {arq.name}: {len(dados)} segmentos, {info.duration:.0f}s em {time.time() - t0:.0f}s", flush=True)


def main() -> None:
    alvo = sys.argv[1] if len(sys.argv) > 1 else "clipes"
    try:
        model = WhisperModel(MODELO, device="cuda", compute_type="float16")
    except Exception as erro:  # sem GPU NVIDIA (ou sem CUDA): roda na CPU, bem mais devagar
        print(f"GPU indisponível ({erro}); usando a CPU (int8).", flush=True)
        model = WhisperModel(MODELO, device="cpu", compute_type="int8")
    if alvo == "clipes":
        inv = json.loads((ROOT / "analysis" / "inventario.json").read_text(encoding="utf-8"))
        for it in inv:
            if it["tipo"] in ("video", "live_photo"):
                transcrever(model, ORIG / it["arquivo"], palestra=False)
    elif alvo == "palestras":
        for arq in sorted((ORIG / "audios-treinamento").glob("*.m4a")):
            transcrever(model, arq, palestra=True)
    else:
        p = Path(alvo)
        transcrever(model, p if p.is_absolute() else ORIG / p, palestra=False)


if __name__ == "__main__":
    main()
