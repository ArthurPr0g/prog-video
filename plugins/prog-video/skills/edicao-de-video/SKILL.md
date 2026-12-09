---
name: edicao-de-video
description: Transforma material bruto (vídeos e fotos de celular, áudios, prints) em um vídeo editado profissional — Reels/Shorts/TikTok 9:16 ou horizontal — com narrativa, cortes no ritmo da música, cor, estabilização, textos animados, legendas, mixagem e QA. Use sempre que o pedido for "edita esse vídeo", "monta um Reels da viagem/evento", "transforma essas filmagens num vídeo", "faz um vídeo com essas fotos", "melhora a edição", "corta essa parte", "alonga esse take", "troca a música", "faz uma versão sem música", ou quando a pessoa mandar uma pasta de mídias e quiser um vídeo pronto — mesmo sem dizer "edição". Traz um kit de scripts (FFmpeg + Remotion + Python) reproduzível que vira o projeto do vídeo.
---

# Edição de vídeo (do material bruto ao Reels pronto)

Fluxo construído e validado num projeto real (Reels de viagem, 77 s, 8 versões com QA).
Ele funciona porque **cada decisão vira dado** (roteiro em JSON, scripts que geram tudo),
então qualquer ajuste pedido depois — "alonga esse take", "tira esse áudio", "troca o print"
— é editar uma linha e rodar a exportação de novo, sem perder o resto.

Skills irmãs neste plugin (carregue quando a etapa chegar):
- `transcricao-de-audio` — falas dos vídeos e áudios longos (Whisper na GPU).
- `estabilizacao-de-video` — tremor, janela de carro, aceleração de take.
- `audio-para-video` — música, ducking, efeitos, loudness.
- `qa-de-video` — loop de melhoria com métricas antes de entregar.
- `motion-em-codigo` — vinheta, cartão final, texto animado e explicador desenhados em código,
  com a biblioteca de 703 referências (awesome-opus5-5-videos).

## Princípios (aprendidos com o dono do projeto)

- **Nunca invente fala, fato ou número.** Rótulos na tela vêm dos metadados (hora, GPS
  convertido em cidade pelo OpenStreetMap). Quilometragem, nomes de pessoas, cargos: só
  com confirmação. Texto novo na tela "em primeira pessoa" → peça aprovação.
- **Pergunte antes de usar áudio de conversa entre pessoas.** Conversa particular gravada
  sem querer não vai para o vídeo. Liste as falas que pretende usar e deixe a pessoa vetar.
- **História, não compilação.** Gancho real nos primeiros 2 s, promessa e recompensa
  (algo citado no começo que se paga depois), clímax nos últimos 25%, fecho que retoma o
  gancho. Respiros com fala real quebram a montagem rápida.
- **Não interrompa por detalhe**; pergunte só o que muda o resultado (pessoas, permissões,
  gosto). Dê recomendação junto da pergunta.
- **Facilite os passos manuais**: abra o vídeo no player, abra a pasta no Explorer com o
  arquivo selecionado, copie a versão final para a pasta que a pessoa usa (OneDrive, Google Drive...).

## Fases

1. **Inventário** — liste tudo (inclusive dentro de ZIPs) sem alterar originais; copie para
   `media/originals/`. Rode `kit/inventario.py` (duração, resolução, fps, HDR, data local,
   GPS) e `kit/folhas_contato.py` (grade de quadros com tempo, para *assistir* ao material).
   Converta GPS em lugar com Nominatim (1 req/s, User-Agent próprio). Prints de conversa,
   Live Photos (MOV curto + JPG) e fotos de fotógrafo (EXIF de câmera) são pistas fortes.
2. **Análise** — transcrição (skill `transcricao-de-audio`), `kit/proxies.py` (540×960) e
   `kit/medir_takes.py` (brilho, nitidez, tremor, direção do movimento, LUFS por trecho).
   Monte `analysis/catalogo-takes.csv`: trecho útil, função (gancho/transição/clímax),
   qualidade 1–5, decisão (usar/reserva/descartar) e motivo.
3. **Ferramentas** — confira o que existe (ffmpeg com vidstab/xfade/loudnorm, NVENC,
   Node, Python) antes de instalar; venv isolado em `%LOCALAPPDATA%\venvs\whisper`.
   No Windows, `scripts/preparar-ambiente.ps1` (na raiz do plugin) confere e instala tudo
   isso de uma vez (`-SoConferir` só mostra o que falta); fale com a pessoa sem jargão.
   Remotion: fixe uma versão com ≥ 2 semanas (licença grátis p/ pessoa física e empresa até 3).
4. **Direção criativa** — compare no máximo 3 formatos e recomende 1. O que funcionou:
   "diário de bordo" (rótulo discreto `15:20 · BR-455 · Planura, MG` em cada cena).
5. **Roteiro técnico** — `planning/edl.json` (plano, arquivo, trecho, cor, rótulo, legenda,
   função) + `kit/animatic.py` (prévia 540×960 sem cor/música) + storyboard. Valide a
   ordem com a pessoa antes de tratar imagem.
6. **Montagem** — `kit/tratar_planos.py` trata cada plano a partir do original (corte com
   folga de 0,5 s, estabilização, ruído, cor por capítulo, 1080×1920@30); o
   `montar_timeline.py` do projeto alinha cortes à música e gera `planning/montagem.json`;
   o Remotion (`kit/remotion`) desenha textos, prints animados, fotos com Ken Burns. Para
   abertura, cartão final ou trecho explicativo, siga `motion-em-codigo` (consultar a
   biblioteca, escrever o briefing e aplicar as regras de movimento).
7. **Acabamento** — `kit/mixar.py` (skill `audio-para-video`), cor fina, legendas.
8. **Revisão** — skill `qa-de-video`: métricas + folha de cortes + correção + nova versão.
9. **Entrega** — MP4 H.264 High, BT.709 limitado, AAC 256k, −14 LUFS; versão **sem trilha**
   sempre junto; versões numeradas (v1, v2…) sem apagar as anteriores; legenda do post.

O `kit/edl.exemplo.json` mostra o formato do EDL com âncoras de corte, J-cut, rampa de
velocidade, grade de batidas, foto deitada e print de conversa animado; o
`montar_timeline.py` e o `remotion/src/Reels.tsx` leem esse formato sem precisar de ajuste.

## Como começar um projeto novo

```powershell
$kit = "<pasta desta skill>\kit"          # Claude Code: a "Base directory" mostrada ao carregar a skill; Codex: ~/.agents/skills/edicao-de-video
New-Item -ItemType Directory -Force media\originals, media\working, analysis, planning, project, exports | Out-Null
Copy-Item "$kit\*" project\ -Recurse
'{"nome": "Nome do Video - Reels"}' | Set-Content planning\projeto.json -Encoding utf8
```
Depois leia `kit/README.md` (instalação do venv, do Remotion e a função de cada script).
Guarde o projeto numa pasta com backup e fora do git se for pesado.

## Montagem: o que separa amador de profissional

- **Corte na batida.** Grade regular ancorada no ponto forte da música (o detector de
  batidas falha em introduções esparsas; com andamento fixo, gere a grade). Plano que
  entrega a frase-tema termina **exatamente** no drop, e o corte seguinte cai nele.
- **Âncoras de corte** por plano: `ini` (começa num quadro), `fim` (termina num quadro exato
  — wipe de caminhão cobrindo a tela), `fala_fim` (corta na última palavra), centro da fala.
- **Wipe natural**: ache quadro a quadro o instante em que um objeto cobre a tela e corte ali.
- **J-cut**: a fala entra 0,5–0,8 s antes da imagem quando o começo do take é ruim.
- **Match cut** por movimento (pés andando → pés subindo escada).
- **Fotos**: movimento lento variado (aproximar / afastar / subir pela torre); foto
  horizontal num 9:16 → fundo da própria foto desfocado + foto inteira (ninguém cortado).
- **Tela nunca parada**: print e cartão final com deriva lenta (freezedetect acusa).
- **Rótulo não briga com texto do cenário** — mova-o para o momento certo do plano.
- **Primeiro quadro é imagem pronta** (vira a prévia no feed), nunca texto no meio da entrada.
- **Elemento gráfico que atravessa o corte** (rótulo, moldura de print, ponto de destaque)
  cai nos mesmos pixels dos dois lados; animação começa ~0,05 s antes da batida para pousar nela.
- **Nada linear**: entra devagar o bastante para ler e sai rápido. Um movimento principal por
  vez, com os secundários sobrepostos (detalhes em `motion-em-codigo`).

## Textos, legendas e áreas seguras (Reels 1080×1920)

Nada importante nos 270 px de cima, ~450 px de baixo e 120 px da direita. Legenda com
tarja escura translúcida, ≤ 17 caracteres/s, ≥ 0,83 s, nunca sobrepor duas partes. Uma
fonte (Inter via `@remotion/google-fonts`), números tabulares nos rótulos.

## Armadilhas técnicas (já custaram horas)

Leia `references/licoes-tecnicas.md` antes de exportar. As principais: Remotion entrega
`yuvj420p` em BT.601 (converter para BT.709 limitado); arquivo aberto num player trava o
rename do render (use nome com versão); `minterpolate` cria fantasmas em cercas e árvores;
limitador da JUCE/pedalboard aplica ganho de compensação; `np.convolve` com janela grande
trava a mixagem; `$pid` é variável reservada no PowerShell.

## Entregando

Comece pelo resultado (duração, onde está, o que mudou), depois decisões e pendências.
Caminho completo do arquivo + abrir no player + Explorer com o arquivo selecionado.
Diga os números (LUFS, true peak, aprovados no QA) e o que foi aceito por decisão editorial.
