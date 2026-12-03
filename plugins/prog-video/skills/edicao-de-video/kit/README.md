# Kit de edição de vídeo

Copie esta pasta para `project/` do vídeo novo. Estrutura esperada na pasta do projeto:

```
media/originals/   originais (nunca alterar)      planning/   edl.json, montagem.json, projeto.json
media/working/     proxies, planos, stills, música, sfx       analysis/   inventário, transcrições, QA
project/           este kit                                     exports/    MP4 finais, prévias, checagem
```

## Instalação (uma vez por PC)

```powershell
# venv de análise (Whisper na GPU, OpenCV, áudio)
python -m venv "$env:LOCALAPPDATA\venvs\whisper"
& "$env:LOCALAPPDATA\venvs\whisper\Scripts\python.exe" -m pip install faster-whisper nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10" scenedetect opencv-python-headless pyloudnorm soundfile pedalboard librosa pillow
# Remotion (por projeto)
cd project\remotion; npm install
```
Requisitos: FFmpeg "full build" no PATH (vidstab, nlmeans, ebur128), Node 20+, Python 3.12.
GPU NVIDIA série 50 (Blackwell) precisa de CUDA 12.8+ e CTranslate2 ≥ 4.5 (as rodas atuais do pip servem).

## Scripts (Python do sistema `python -I` = sem dependências pesadas; os demais no venv)

| Fase | Script | O que faz |
|---|---|---|
| 1 | `inventario.py` | CSV/JSON com duração, resolução, fps, HDR, data local, GPS de cada mídia |
| 1 | `folhas_contato.py` | grade de quadros com o tempo de cada vídeo + grade das fotos |
| 2 | `proxies.py` | proxies 540×960 para análise e prévia |
| 2 | `transcrever.py` (venv) | `clipes` / `palestras` / arquivo: Whisper large-v3 com tempo por palavra |
| 2 | `medir_takes.py` (venv) | brilho, nitidez, tremor, direção do movimento e LUFS por trecho |
| 5 | `animatic.py` | prévia de baixa resolução + storyboard a partir de um EDL |
| 6 | `tratar_planos.py` (venv) | intermediários 1080×1920@30: corte com folga, estabilização (vidstab ou trava de horizonte), rampa assada, ruído, cor (campo `grade` do plano: `neutro`, `estrada`, `noite`, `teatro`, `teatro_escuro`, `interior_quente`, `volta`) |
| 6 | `horizonte.py` | trava de horizonte (janela de carro) — usado pelo tratar_planos |
| 6 | `musica_candidatas.py` (venv) | baixa trilhas Mixkit por tag e mede BPM/energia |
| 6 | `musica_marcas.py` (venv) | batidas, compassos e mudanças de seção de uma trilha |
| 6 | `montar_timeline.py` | lê `planning/edl.json` (formato no cabeçalho do script; modelo em `edl.exemplo.json`) e grava `planning/montagem.json` com os cortes na batida |
| 7 | `mixar.py` (venv) | música editada no compasso + ducking + falas + ambiente + efeitos, master −14 LUFS |
| 8 | `verificar_mix.py`, `qa.py` (venv) | equilíbrio voz × música; QA completo do MP4 + folha de cortes |
| 8 | `tremor_planos.py`, `tremor_horizonte.py`, `slitscan.py` (venv) | medir/ver estabilidade |
| 9 | `exportar.ps1` | timeline → Remotion → mixagem → MP4 com e sem trilha → verificação |

`remotion/` traz `package.json`, configuração, `Root.tsx` e o `Reels.tsx` com os componentes
prontos (rótulo, legenda, plano, foto com Ken Burns, print de conversa animado mensagem a
mensagem, fecho). Tudo vem do `montagem.json`: ajuste só cores e posições ao estilo do vídeo.

Fontes: os scripts procuram Arial (Windows/macOS) ou DejaVu Sans (Linux) e, se não acharem, usam a fonte padrão do Pillow e do FFmpeg.
