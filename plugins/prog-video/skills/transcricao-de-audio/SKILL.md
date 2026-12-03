---
name: transcricao-de-audio
description: Transcreve com marcação de tempo (por palavra) as falas de vídeos e gravações longas — palestras, reuniões, vlogs — usando Whisper large-v3 local na GPU NVIDIA, filtra alucinações e confirma falas duvidosas. Use quando pedirem "transcreve esse áudio", "o que ele fala nesse vídeo", "acha uma frase boa da palestra", "preciso das legendas", "quero cortar na palavra X", ou quando uma edição de vídeo precisar saber o que é dito em cada clipe. Use também quando um arquivo de "Transcrições" vier vazio ou quando houver horas de áudio para garimpar citações.
---

# Transcrição de áudio (Whisper local na GPU)

## Instalação (Windows + NVIDIA, inclusive série 50 / Blackwell)

```powershell
python -m venv "$env:LOCALAPPDATA\venvs\whisper"
& "$env:LOCALAPPDATA\venvs\whisper\Scripts\python.exe" -m pip install faster-whisper nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"
```
RTX 50 exige CUDA 12.8+ e CTranslate2 ≥ 4.5 (funcionou com 4.8.3). As DLLs do cuBLAS/cuDNN
vêm do pip: adicione `site-packages/nvidia/*/bin` com `os.add_dll_directory` e no `PATH`
(o `kit/transcrever.py` do plugin `edicao-de-video` já faz). O modelo large-v3 (~3 GB) baixa
na primeira vez; 5 h de áudio levaram ~7 min numa RTX 5080.

**Sem GPU NVIDIA** (ou em macOS/Linux sem CUDA): instale só `faster-whisper`; o `kit/transcrever.py`
cai sozinho para a CPU (`int8`). Funciona, mas é bem mais lento: avise a pessoa antes de transcrever
horas de áudio e, para clipes curtos, considere o modelo `medium`.

**Decodifique o áudio com o ffmpeg** (16 kHz mono float32 por pipe) e passe o array ao
Whisper: a versão nova do PyAV quebrou o decodificador interno (`metadata_errors`).

## Dois modos

- **Clipes curtos** (vídeos de celular): sem VAD, `word_timestamps=True`, `beam_size=5`,
  `condition_on_previous_text=False`, `no_speech_threshold=None` (não descartar nada) e
  limpeza antes (`highpass=150, lowpass=7500, afftdn, dynaudnorm`) — vento e motor escondem a voz.
- **Gravações longas** (palestras): `BatchedInferencePipeline`, `vad_filter=True`, lote 16.

## Separar fala real de alucinação

O Whisper em português "inventa" texto em silêncio, música ou ruído. Sinais:
- frases-fantasma conhecidas: "A CIDADE NO BRASIL", "Transcrição e Legendas Pedro…", "Olá!",
  "O que é isso?" repetido, "Música";
- probabilidade de fala (1 − no_speech_prob) abaixo de ~60%; mesma frase repetida em blocos.

**Confirme falas duvidosas transcrevendo duas vezes** (áudio cru e áudio limpo). Se os dois
textos batem, a fala é real — foi assim que uma frase com 39% de confiança virou
fala confirmada. Se divergem, trate como ininteligível e diga isso; não "adivinhe".

Espectrograma (`ffmpeg -lavfi showspectrumpic`) ajuda a ver se há voz (harmônicos 200–3000 Hz)
ou só vento (energia abaixo de 400 Hz).

## Garimpar citações de horas de áudio

Busque por tema (liderança, time, sozinho, energia…) com Grep nos `.txt`, depois leia o
trecho em volta. Prefira frase que esteja **num vídeo com imagem** do palestrante (sincroniza
fala e imagem) a frase só em áudio. Use os tempos por palavra para cortar exatamente no fim
da palavra-chave.

## Cuidados

- Conversa entre pessoas captada sem querer pode ser particular: **liste as falas e pergunte**
  antes de usá-las num vídeo público.
- Conteúdo de palestra é do palestrante/evento: trecho curto, sem atribuir nome sem confirmar.
- Entregue `.json` (segmentos + palavras) e `.txt` legível com `[mm:ss-mm:ss]` por segmento.
