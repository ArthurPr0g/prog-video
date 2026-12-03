# Lições técnicas (cada uma custou tempo num projeto real)

## Cor e exportação
- **Remotion entrega `yuvj420p`, faixa completa, matriz BT.601 (`bt470bg`).** Converter:
  `scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p`
  + `-x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv`. Conferir com
  ffprobe (`color_range=tv`, `color_space=bt709`) e comparar a média RGB antes/depois (< 0,5).
- **Pretos chapados** em cena noturna/palco: curva com ponto preto levantado
  (`curves=all='0/0.03 ...'`). Altas luzes de telão/janela: rolagem (`0.8/0.77 1/0.92`).
- Correção por capítulo (estrada quente, noite fria, palco mantendo a cor do evento), sem LUT
  pesada; pele natural. Ruído: reduzir **depois** de escalar para 1080 (nlmeans em 4K é lento).
- Foto escura em CSS: `brightness(1.12) contrast(0.9)` levanta sombra sem estourar.

## Render
- **EBUSY no rename**: se o MP4 anterior estiver aberto num player, o Remotion falha ao
  renomear e o `.remotion-in-progress` fica corrompido. Renderize sempre com o nome da versão.
- `npx remotion still ... --frame=N --scale=0.4` para conferir layout antes do render inteiro.
- Rampa de velocidade com `playbackRate` no Remotion pula quadros → treme. "Asse" a rampa no
  intermediário (trim + `setpts` por trecho + `concat` + `framerate=fps=30`, que mistura quadros)
  e estabilize **depois** da aceleração. Acima de ~1,6× a subida a pé volta a tremer.
- Câmera lenta: abaixo de ~0,85× a partir de 30 fps trava; fonte 60 fps desacelera com
  quadros reais (`setpts`); interpolação (`minterpolate`) cria fantasmas em cerca/grade/árvore
  — evite em tomada com primeiro plano rápido.

## Áudio
- **Limiter do pedalboard (JUCE) aplica ganho de compensação** (o pico vai a 0 dBFS e o LUFS
  sobe). Alterne normalizar (−14 LUFS) e limitar até o pico ficar ≤ −1,5 dBFS.
- Suavização do ducking com `np.convolve` de 12 mil amostras sobre 3 milhões = dezenas de
  minutos. Use média móvel por soma acumulada (O(N)).
- Áudio de vídeo com música tocando no carro: não use (direitos + legenda impossível).

## Ferramentas e ambiente (Windows)
- `$pid` é variável somente leitura no PowerShell — use outro nome em `foreach`.
- `Select-Object -First N` num pipeline encerra o processo da esquerda (scripts morrem no meio).
- Script Python inline com aspas e `f"{...}"` quebra no PowerShell: salve como arquivo.
- PyAV novo quebrou o `faster-whisper` (`metadata_errors`): decodifique o áudio com ffmpeg.
- Instalação de pacotes num venv isolado; registre `pip freeze` em `requirements-analise.txt`.
- npm novo bloqueia scripts de instalação (esbuild) — o Remotion funcionou sem liberar.

## Edição
- Cortes por âncora exata (caminhão cobrindo a tela) exigem olhar quadro a quadro: o tempo
  aproximado da folha de contato errou 0,5 s e o wipe "não acontecia".
- Mudar o início da música desloca a grade e pode empurrar um plano com rampa para uma
  velocidade ruim — o montador deve escolher a combinação (batidas × compasso) que mantém as
  velocidades nos limites, não só o compasso mais próximo.
- Ao alongar um take "porque a pessoa gostou", confira o limite de duração do QA e registre
  como aceito por pedido — não encurte de volta por causa da métrica.
