# Changelog

Todas as mudanças importantes deste plugin ficam aqui. O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o [SemVer](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2026-12-03

Primeira versão pública, a partir da 1.5.0 que eu uso no dia a dia.

### Incluído
- 6 skills: `edicao-de-video`, `estabilizacao-de-video`, `transcricao-de-audio`, `audio-para-video`, `qa-de-video` e `motion-em-codigo`.
- Kit de scripts da edição (FFmpeg + Python + Remotion) que vira o projeto de cada vídeo, com `edl.exemplo.json` para começar.
- `montar_timeline.py` e `Reels.tsx` genéricos: tudo vem do roteiro (`planning/edl.json`), sem nada fixo de um vídeo específico.

### Mudado em relação à versão interna
- Sem caminhos, nomes e marcas pessoais; o exemplo real de viagem saiu (tinha dados de terceiros).
- Fontes com recaída: Arial no Windows/macOS, DejaVu Sans no Linux, ou a fonte padrão do Pillow e do FFmpeg.
- Transcrição cai sozinha para a CPU quando não há GPU NVIDIA.
- Captura de interface (`motor.mjs`) configurada por variáveis (`CAPTURA_UI`, `CAPTURA_PORTA`, `CHROME_PATH`).
- OCR do QA com a lista de termos proibidos como parâmetro (`-Termos`).
