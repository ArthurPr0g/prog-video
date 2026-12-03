# Reels de lançamento de app (estrutura de referência)

Origem: reel de lançamento do "Nusa 1.1" (app de notch para Windows), analisado
quadro a quadro (1 quadro/s, 37 s, 1080x1920). Serve de **estrutura**, não de estilo para copiar: nada de mascote,
cores, frases ou marca de terceiros na nossa peça.

## O que faz esse formato funcionar

1. **Uma ideia por cena, e a cena é o produto de verdade.** Cada função aparece rodando na interface real, num fundo
   limpo (papel de parede claro em degradê), com o cursor mostrando o gesto ("passe o mouse no alto-falante e
   deslize"). Nada de tela cheia de recursos ao mesmo tempo.
2. **Título + subtítulo fixos no alto, produto embaixo.** Título curto e concreto (3 a 6 palavras: "Volume no
   entalhe"), subtítulo com o gesto ou o benefício ("Passe o mouse e deslize"). O texto entra antes do movimento da
   interface e sai antes do próximo título (cerca de 0,3 s de folga), para o olho ler e depois ver.
3. **Ritmo regular.** Cenas de 3 a 4 s, mais longas (5 s) só onde há interação em etapas (arrastar arquivo, abrir
   configuração). O vídeo inteiro fica entre 30 e 40 s.
4. **Gancho sem texto nos 4 primeiros segundos.** Abre no escuro com o símbolo da marca "acordando" (brilho
   crescendo, olhos abrindo) e transição circular para o produto. Só depois vem a frase de apresentação com o nome
   e a versão.
5. **Continuidade entre cenas.** O produto fica no mesmo lugar da tela o tempo todo (no caso, o entalhe no topo);
   muda só o que ele mostra. Isso faz as cenas parecerem um único plano.
6. **Detalhe de personalidade perto do fim** (o mascote "dá oi" saindo do entalhe) antes do cartão final.
7. **Cartão final:** ícone + nome + versão + uma linha de oferta ("Grátis para Windows") + botão de CTA. Fundo
   escuro com brilho na cor da marca, igual ao gancho (fecha o ciclo).

## Linha do tempo medida (aproximada, ±1 s)

| Tempo | Cena | Texto na tela |
|---|---|---|
| 0–4 s | Símbolo da marca acende no escuro; transição circular | nenhum |
| 5–7 s | Apresentação com o produto parado | "Olá de novo, este é o <Nome> <versão>" (palavra a palavra) |
| 8–12 s | Função 1 (volume) com cursor | título + subtítulo do gesto |
| 12–15 s | Função 2 (letra nas cores da capa) | idem |
| 15–18 s | Função 3 (letra dinâmica no entalhe recolhido) | idem |
| 18–20 s | Função 4 (páginas por pontinhos) | idem |
| 20–25 s | Função 5 (estante: arrastar arquivo) | idem |
| 25–30 s | Configurações (tamanho, versão mínima, mascote) | idem |
| 31–33 s | Mascote dá oi | frase curta |
| 34–37 s | Cartão final | nome, oferta, botão |

## Captura da interface: Recordly

Segunda referência (17/11/2026, post no Instagram): **Recordly**
(https://recordly.dev, github.com/webadderallorg/Recordly; conferido no GitHub em 17/11: v1.4.0, 37 mil estrelas,
Windows/Mac/Linux, grátis). Grava a tela e já sai com o acabamento que o motion faria à mão:
- **zoom automático** onde o cursor clica (sugere os trechos; 1,5x é o padrão), com movimento de câmera suave;
- **moldura** com cantos arredondados, sombra, margem e fundo (imagem, cor ou degradê);
- linha do tempo com os trechos de zoom editáveis, anotações e extensões da comunidade.

Como usar aqui: grave cada função do produto no Recordly (uma cena por gravação), exporte em 9:16 ou 16:9 e monte no
Remotion com títulos, gancho e cartão final. O teste do próprio post vale: refaça um vídeo de tela que você editou à
mão e cronometre; se não cair pela metade, o gargalo é o roteiro, não o acabamento.

**Licença AGPL-3.0:** usar no PC e entregar o vídeo pronto a cliente é livre. Oferecer o próprio programa como serviço
na internet obriga a abrir o código derivado, e o nome e a identidade visual do Recordly não podem ser usados.
Instalar só com o ok da pessoa (instalador do GitHub oficial, conferir o sha256 da página do release).

## Como aplicar no nosso fluxo

- Grave cada função **de verdade** no Recordly (acima). Use o Remotion só para títulos, transições, gancho e cartão
  final. Se não houver Recordly, use captura de tela em 60 fps, recortada em 9:16 com o produto no terço superior.
- Briefing (`modelo-de-briefing.md`): liste as funções em ordem de "uau" decrescente, uma por cena; corte o que não
  cabe em 3–4 s.
- Títulos em português, curtos; subtítulo sempre com o gesto. Legenda não é necessária se não houver fala.
- Trilha: a trilha padrão da marca, se houver, com corte nos tempos fortes em cada troca de cena (skill
  `audio-para-video`); conferir a licença antes de publicar.
- Antes de entregar: `qa-de-video` (velocidade de leitura dos títulos, quadros pretos, loudness).

## Caso real: Reels de lançamento de um app (17-18/11/2026), o que repetir e o que evitar

40 s, 120 BPM, 60 fps, 12 cenas, Remotion + interface real capturada quadro a quadro.

Repetir:
- **Interface real em vez de redesenho** (`interface-real-quadro-a-quadro.md`): a água aprovada, o soninho, os avisos,
  a estante e o cursor de luz vieram do próprio app, com dados de exemplo; o motion só enquadra e liga as cenas.
- **Gancho com o rosto acordando** (estado real "soninho" + "mouse perto" acorda num pulo) e **cartão final com a
  mesma água**: a última gota real que se solta é seguida por uma gota desenhada com a mesma física
  (y = y0 + 450 t² px CSS) até virar o botão.
- **Chamada e ícone como propriedades** (`--props`), com o padrão no `Root.tsx` e o texto do botão separado da linha de
  apoio por " · ".
- **Câmera por cena escolhida pela largura do cartão real** e "zoom de leitura" curto quando o texto da interface fica
  pequeno (timer, gravação).

Evitar:
- Afirmar na tela o que o código não faz (conferir cada subtítulo no código: "conversa privada desfocada" não valia).
- Cena de transição de tempo (reunião) curta demais: a captura real mostra ~0,7 s de cada estado; planeje 1 compasso.
- Mapa mental inteiro numa janela pequena: ilegível no celular. Mostre o centro com zoom (botão + real) e deixe as
  pontas cortadas.
- Capturar a interface sem confirmar o **tema/visual que o dono usa**: o vídeo saiu no lilás de fábrica e foi refeito
  no grafite (cor pérola) que o dono usa. Pergunte o tema antes e deixe o tema dos clipes e a cor de acento do motion numa
  constante só (`CFG` da captura + `COR.acento`), para trocar em uma rodada (~15 min de recaptura e render).
- Nome de música/artista "inventado" sem pesquisar: "Lumen Vale" existe (Bandcamp). Só não apareceu porque a tela
  mostra apenas a linha da letra.
