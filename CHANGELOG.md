# Changelog

Todas as mudanças importantes deste plugin ficam aqui. O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o [SemVer](https://semver.org/lang/pt-BR/).

## [1.2.0] - 2026-12-09

### Incluído
- README (português e inglês): como instalar as 6 skills no Codex (ChatGPT), em `~/.agents/skills`, com a seção "Para o Codex" que a IA segue sozinha.
- README: seção "Para a IA: qual caminho seguir". Com um prompt só, a IA descobre onde está rodando (Claude Code, Codex, outra IA no computador ou chat comum) e segue o caminho certo; no chat comum, avisa que não consegue em vez de fingir.

### Mudado
- Skill `edicao-de-video`: a dica de onde fica a pasta da skill vale também para o Codex (`~/.agents/skills/edicao-de-video`).

## [1.1.0] - 2026-12-03

### Incluído
- `scripts/preparar-ambiente.ps1`: confere e instala sozinho, pelo `winget`, o que o plugin precisa no Windows (FFmpeg completo, Node.js 20+, Python 3.12 e o venv com as bibliotecas de análise, transcrição e áudio; com placa NVIDIA, também as da transcrição rápida). Pula o que já existe e termina com um resumo. `-SoConferir` só mostra o que falta; `-ComSom` instala também o earshot.
- Prévia do README feita com o próprio plugin (`docs/previa.webp`), com o código em `docs/previa-projeto/`.

### Mudado
- Instalar pelo chat ("Instale esse plugin: ...") agora deixa o computador pronto: a seção "Para o Claude" do README pede à IA que rode o script, explique cada passo sem jargão e resolva sozinha os casos comuns (PATH novo, falta do winget). macOS e Linux têm o passo a passo manual na mesma seção.

### Corrigido
- `kit/remotion/package.json` tinha BOM e o Remotion CLI se recusava a renderizar.
- Mensagens com acento do `instalar-ferramentas-de-som.ps1` saíam embaralhadas no PowerShell 5.1.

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
