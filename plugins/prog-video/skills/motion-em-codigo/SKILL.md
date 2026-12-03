---
name: motion-em-codigo
description: Cria peças animadas desenhadas em código (Remotion, HTML/Canvas/SVG/GSAP, Three.js) com nível de motion designer — vinheta de abertura, cartão final, textos animados (kinetic type), explicador, anúncio/lançamento de produto, transições e sobreposições para Reels — partindo de uma biblioteca de 703 vídeos reais feitos com Claude Opus 5.5 e os prompts dos criadores. Use quando pedirem "faz uma vinheta", "anima esse texto", "cria uma abertura/encerramento", "faz um vídeo de lançamento do produto", "um explicador animado", "motion graphics", "quero algo no estilo daqueles vídeos feitos pelo Claude", "melhora as animações do Reels", ou quando uma edição precisar de trechos animados que não vêm de filmagem.
---

# Motion em código (peças animadas com padrão de estúdio)

O material de referência é a biblioteca **awesome-opus5-5-videos** (yihui-dev, MIT): 703 vídeos
feitos pedindo ao Claude Opus 5.5 para escrever a animação em código, cada um com o prompt do
criador (369 motion, 117 3D, 116 explicadores, 101 interativos). As regras abaixo são os padrões
que se repetem nos prompts mais detalhados dela, reescritos e adaptados ao nosso fluxo.

Skills irmãs: `edicao-de-video` (onde a peça entra na montagem e o kit Remotion),
`audio-para-video` (trilha e efeitos sincronizados), `qa-de-video` (loop de revisão).
**Regra de marca manda mais que estilo de referência**: se o projeto tem guia de marca
(curva de animação, cores, o que é proibido), ele vence qualquer coisa daqui.

## 1. Consultar a biblioteca antes de criar

```powershell
python -I "<pasta desta skill>\scripts\buscar_referencias.py" "product launch" --categoria motion -n 8
python -I "<pasta desta skill>\scripts\buscar_referencias.py" --slug <slug>   # prompt inteiro
python -I "<pasta desta skill>\scripts\buscar_referencias.py" --atualizar     # git pull
```
Os termos são em inglês (os prompts são quase todos em inglês). Filtros: `--categoria`
(motion, 3d, explainer, interactive) e `--tag` (canvas, svg, threejs, shader, gsap, css, audio).
O script acha a biblioteca pela variável `AWESOME_OPUS_VIDEOS` ou na pasta de cache do usuário
e, se não existir, clona sozinho do GitHub.

Leia 2 ou 3 prompts completos parecidos com o pedido e **assista** ao vídeo (link
`skillry.dev` no resultado) antes de decidir o estilo. `references/referencias-curadas.md`
lista quais ensinam o quê. Use os prompts como **estudo**: não copie marca, logo, layout
nem música de terceiros (Spotify, Apple, Pokémon etc.) para trabalho de cliente.

**Reels de lançamento de app ou software** (ex.: anúncio de um app): siga a estrutura de
`references/reel-lancamento-de-app.md` — gancho sem texto, uma função por cena (3–4 s) rodando
na interface real com título + gesto, produto sempre no mesmo lugar da tela e cartão final com CTA.
Para mostrar a interface **real** sem gravar a tela (60 fps exatos, dados de exemplo, sem mexer no app), use
`references/interface-real-quadro-a-quadro.md` + `scripts/interface_real/motor.mjs` (Chrome com relógio virtual).

## 2. Escrever o briefing antes de animar

Todos os prompts que geraram vídeos fortes têm a mesma anatomia. Preencha
`references/modelo-de-briefing.md` (já adaptado para Reels 9:16) e mostre à pessoa só o que
muda o resultado (texto na tela, música, duração):

1. **Entradas**: o que pedir à pessoa e o padrão se ela não mandar (nome, frase, fotos,
   música com drop, logo). Uma **fonte de verdade** para todo número, nome e promessa na tela.
2. **Direção**: conceito em uma frase, paleta com hex, 1 a 2 fontes com pesos, a curva de
   movimento, e uma lista do que é **proibido**.
3. **Estrutura**: BPM, número de batidas, e uma linha do tempo com segundos exatos, o que
   aparece, o texto exato na tela e como cada cena sai.
4. **Construção**: as regras técnicas da seção 4.
5. **Verificação**: o que conferir antes de entregar (seção 6).

Números que funcionam: 12 a 15 composições a cada 30 s, cada uma de 1,4 a 3,5 s; nada parado
mais de 1 s (os mais radicais usam 0,5 s), exceto o quadro final, que fica o tempo de ler.

## 3. Regras de movimento (o que separa estúdio de template)

1. **A cena seguinte nasce da anterior.** Forma, texto ou cor viram o próximo elemento
   (um ponto vira botão, que vira tela, que vira cartão). Troca de cena por uma forma que
   **inunda o quadro** e se contrai na próxima, ou por uma linha de máscara, em vez de fade.
2. **Um objeto carrega a história** de ponta a ponta e mantém a identidade. Ao trocar de cena,
   ele cai **nos mesmos pixels** dos dois lados do corte.
3. **Um movimento principal comanda**, com movimentos menores sobrepostos. Nunca tudo começa
   e para junto.
4. **A velocidade sempre muda**: entra devagar o bastante para ler, sai rápido, e o próximo
   desacelera ao chegar. Nada linear.
5. **Corte seco só quando tamanho, direção e assunto batem** dos dois lados (match cut).
6. **Toda ação tem resultado visível**: um clique gera um novo estado e uma busca gera um achado.
7. **Texto também é movimento**: sobe por uma linha de máscara, letra por letra, e nunca fica
   sobre imagem carregada sem algo atrás que garanta leitura.
8. **Conteúdo entra depois que o recipiente começa a se transformar e sai antes da próxima
   transformação**, para o texto nunca se sobrepor.
9. **Varie a escala** (perto, aberto, de cima, texto de tela cheia). Não repita o layout.
10. **O primeiro quadro já é uma imagem pronta**, nunca uma palavra no meio do voo (é ele que
   aparece no feed).
11. **Funciona sem som** (a maioria assiste mudo) e, se for loop, o último quadro é igual ao primeiro.

O que os melhores prompts proíbem por padrão: fade cruzado entre cenas, desfoque de entrada,
explosão de partículas, brilhos e lens flare, gradiente genérico, easing "de desenho animado"
com muito rebote, câmera que treme, separação RGB, painel ou depoimento falso, e cara de
template. Use isso como ponto de partida e ajuste à marca.

## 4. Construção técnica

- **Tudo é função do tempo.** No Remotion isso já é natural (`useCurrentFrame()`). Em HTML,
  uma função `seek(t)` desenha qualquer instante. Proibido: transição CSS, `setInterval`,
  estado guardado entre quadros e aleatório sem semente. Qualquer quadro tem que sair igual
  sempre (é isso que permite renderizar em paralelo e revisar quadro a quadro).
- **Mola sem passar do alvo** (amortecimento crítico), para movimento caro e sem rebote:
  ```ts
  // w entre 12 (lento) e 40 (seco); t em segundos desde o início do movimento
  export const mola = (t: number, w = 20) =>
    t <= 0 ? 0 : 1 - (1 + w * t) * Math.exp(-w * t);
  // const p = mola((frame - inicio) / fps, 24); const y = interpolate(p, [0, 1], [80, 0]);
  ```
  Se um valor muda de alvo várias vezes, **some uma mola por mudança** (continua determinístico).
  Para um indicador "esticar", ponha cada borda numa mola diferente.
  Saídas, wipes e cliques usam aceleração exponencial. Se a marca tem curva própria, use a da marca.
- **Grade de batidas**: `quadro(n) = round((t0 + n * 60 / BPM) * fps)`, com `t0` no tempo
  forte da música (ver `edicao-de-video`). O movimento **começa ~0,05 s antes** da batida para
  **pousar** nela. Escalonamento de letras = 1/16 de compasso (125 ms a 120 BPM). Nas 16
  primeiras batidas acontece algo em todas; depois, pode ser a cada duas.
- **Desfoque de movimento**: renderize subquadros (ex.: 4 por quadro) e misture
  (`tmix` no ffmpeg ou `@remotion/motion-blur`). Só nos movimentos rápidos.
- **Câmera**: um movimento suave por cena, sem inverter direção em seguida. Empurrão lento
  contínuo (escala 1,03 a 1,08) mantém a tela viva.
- **3D só quando explica algo físico** (camadas, peças, encaixe, escala). Ilumine como
  foto de produto (luz principal de lado + contraluz), câmera entre 35° e 55°. Rótulos
  são HTML posicionados sobre o 3D, nunca texto dentro da cena.
- **Mídia real dentro do design** (clipes tocando dentro de molduras, fotos reais), em vez
  de banco de imagens genérico. Imagem gerada por IA só em apoio e marcada como conceito.
- **Fontes e tamanhos fixos**: Inter ou Geist, números tabulares e no máximo 2 famílias.
  Áreas seguras do Reels conforme `edicao-de-video`.

### Onde renderizar

| Caso | Caminho |
|---|---|
| Peça que entra num Reels editado | Remotion do kit (`edicao-de-video/kit/remotion`): vira mais uma composição, já em 1080×1920@30 |
| Prompt de referência em HTML/GSAP | Plugin `hyperframes`, se estiver instalado, ou adaptar para Remotion |
| HTML/Canvas próprio | Playwright avança `seek(t)` quadro a quadro, tira prints e o ffmpeg monta (nunca gravar a tela em tempo real) |
| Interface real de um app HTML (Electron, pywebview, site) | `scripts/interface_real/motor.mjs`: `page.clock.install` **+ `pauseAt`**, animações CSS/WAAPI pausadas e posicionadas no tempo virtual, `Math.random` com semente, PNG transparente por quadro (ver `references/interface-real-quadro-a-quadro.md`) |

## 5. Som

A trilha e os efeitos seguem `audio-para-video`. Regras específicas de motion: um *whoosh*
curto e suave **por troca de cena de verdade**, cliques e pops **só em ações que aparecem na
tela**, e a troca de cena cai na batida. Quando o som pode nascer dos mesmos dados da
animação (cada batida vira um clique), a sincronia fica perfeita por construção. Entregue
sempre uma versão só com a música.

## 6. Verificar antes de entregar

1. **Teste de 5 s** renderizado antes de construir o filme inteiro (confirma fontes, cor e codec).
2. **Um still por batida forte** (`npx remotion still --frame N`) antes do render completo:
   procure texto cortado, palavra órfã, baixo contraste e área segura invadida.
3. Depois do render: **folha de contato a cada 0,2 s** + folha densa (16 a 20 quadros/s) em
   volta de cada transição. Confira se o objeto que carrega a cena cai nos mesmos pixels.
4. **Revisão como crítico**: compare o render com o briefing como se não tivesse construído,
   puxando os próprios quadros. Não confie no que você *acha* que corrigiu.
5. Rode o `qa-de-video` (loudness, quadros congelados, BT.709) quando a peça for final.

### Lições de um Reels de lançamento de app (60 fps)
- **Uma tabela de tempos só** (`eventos.mjs` -> JSON) lida pelo vídeo, pela captura da interface e pelo som: mudou um
  tempo, tudo continua sincronizado. Funcionou muito bem; repetir.
- **A câmera nunca para**: um empurrão linear de ~2 % por trecho (multiplicado sobre os movimentos grandes). Câmera
  parada sobre tela parada deu quadros congelados (freezedetect) e quadros idênticos no começo do gancho.
- **Onda de troca centrada na batida**: o anel começa 14 quadros antes e cobre o quadro 16 depois; a maior mudança cai
  no quadro da batida (medido: 0 quadro de desvio). Começando 3 quadros antes, o pico de mudança ficou 8 quadros atrasado.
- **Máscara de saída**: cenas com fundo transparente precisam sumir FORA do anel quando a próxima entra
  (`mask-image: radial-gradient(circle at x y, transparent r, #000 r+1)`); sem isso a cena velha aparece por baixo.
- **Área segura de verdade**: título centrado com no máximo 840 px de largura (60 a 960 em x, com centro em 540, nunca
  passa de ~980); balão e botões entre x 60 e 960. Medir com a máscara da área segura nos stills.
- **Corte seco precisa ser a maior mudança**: um zoom rápido (whip) logo antes do corte virou o pico de mudança 6 quadros
  antes da batida. Faça o salto de escala NO corte, não antes.
- Câmera em `k` (px de vídeo por px da interface) com origem na âncora do produto: o produto fica nos mesmos pixels
  em todos os cortes e o `k` de cada cena se escolhe pela largura do cartão aberto (cartão de 540 px -> k <= 2).

### Câmera "de mão" em código (v9, 18/11/2026): leia `references/camera-de-mao-em-codigo.md`
- **Padrão: suave e profissional vale mais que realismo do tremor.** Copiar o tremor de um celular foi
  reprovado ("muito tremido"). Use deriva só de 0,2 a 0,6 Hz (≤ 0,3 % do quadro, ≤ 0,25° de giro), gestos
  longos de **jerk mínimo** e inclinação de 4 a 10°. O giro rápido é pontual, com entrada e saída lisas.
- **Meça antes de mostrar** (`scripts/camera_de_mao/medir_camera.py --fps 30`): giro máximo, tremor,
  aceleração e jitter quadro a quadro, contra a referência e contra a versão anterior. Ponha os números
  no relatório.
- Plano 3D com `perspective-origin` na âncora do produto. Foco em faixa no **vertical** da câmera
  (`roll + 180`) e borrão de movimento por média de instantes.
- No filme, o fundo grafite ganhou do escritório claro: os títulos ficam acima da barrinha.
- **Catálogo antes de escolher animações do app**: grave 1 quadro a cada 0,25 s de cada animação do
  registro (opção `passo` do motor) e escolha pela folha de contato. Cada animação vira um clipe que
  começa `lead` segundos antes do seu tempo, para o trecho mais bonito cair na batida.
- Capturas em paralelo precisam de porta própria no servidor local (`CAPTURA_PORTA`): com porta fixa, três
  dos quatro processos morreram com EADDRINUSE e o catálogo saiu incompleto sem erro aparente.

## Entregando

Diga a duração, o formato, onde está o MP4 e o projeto editável, quais referências da
biblioteca inspiraram a peça (slug e link) e qualquer texto na tela que precise de aprovação.
