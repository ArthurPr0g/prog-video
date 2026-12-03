# Câmera "de mão" em código (tela real num plano 3D)

Aprendido num Reels de lançamento de app (versão 9, 18/11/2026). Código pronto em `scripts/camera_de_mao/`:
`camera3d.tsx` (Remotion) e `medir_camera.py` (mede o movimento de qualquer vídeo).

## A regra que manda: suave e profissional > realismo do tremor

O primeiro teste copiou o tremor de um vídeo de celular (ruído de 0,5 a 6 Hz, giro de até 15°) e o
cliente achou **muito tremido**. O que ele queria era "parece filmado", não "parece celular solto".
Padrão desde então (gimbal/steadicam):

- **Deriva de mão só em frequência baixa** (0,2 a 0,6 Hz), amplitude mínima: translação até ~0,3 % do
  quadro (3 px em 1080) e giro até ~0,25°. **Nenhuma** componente de alta frequência quadro a quadro.
- **Gestos longos com curva de jerk mínimo** (quíntica `t³(6t² − 15t + 10)`): velocidade e aceleração
  começam e terminam em zero. Evite:
  - Catmull-Rom (passa pelas chaves, mas a aceleração salta em cada chave);
  - easeInOutCubic (a aceleração salta de +12 para −12 no meio do gesto).
- **Gestos que se sobrepõem** (duração ~1,3 × o intervalo entre chaves): a câmera nunca "estaciona" entre
  chaves e a soma de curvas lisas continua lisa.
- **Inclinação de 4 a 10°**; 15° ou mais só num gesto pontual. O giro rápido com borrão pode existir, mas
  com entrada e saída lisas (pico de ~20°/s).

## Medir antes de mostrar (`medir_camera.py`)

Fluxo óptico Lucas-Kanade + transformação de similaridade, quadro a quadro. Compare **na mesma cadência**:
`--fps 30` reamostra o render de 60 fps para comparar com um celular de 30 fps. O jitter cresce com
fps², então medir 60 contra 30 engana.

| Medida (30 fps) | Celular de referência | 1º teste (cópia do celular) | v2 (gimbal) |
|---|---|---|---|
| giro máximo (°/s) | 20,3 | 18,2 | 10,5 |
| tremor de translação (% da largura/s) | 12,55 | 2,03 | 1,03 |
| tremor de giro (°/s) | 3,02 | 1,70 | 0,33 |
| aceleração p95 / máx (% largura/s²) | 389 / 710 | 116 / 167 | 64 / 86 |
| jitter linear p95 (% largura/s²) | 1202 | 256 | 165 |
| jitter angular p95 (°/s²) | 175,5 | 93,6 | 30,7 |
| trancos (aceleração > 3 × p95) | nenhum | nenhum | nenhum |

O jitter linear que sobra no v2 é ruído da própria medida: a interface tem animação (água, gotas),
que o fluxo óptico também conta.

**No filme, meça na fonte** (scripts/camera_de_mao/curva_camera.ts: a pose de cada quadro, compilada com
esbuild). No vídeo final, títulos subindo, água e animações contaminam o fluxo óptico: no gancho ele acusou um
"giro" de 183°, que era o título entrando. Na fonte, as cenas do filme deram giro máximo de 4,6 a 20°/s e
aceleração angular máxima de 15 a 75°/s², contra 175°/s² (p95) do celular.

## Como montar o plano 3D (CSS 3D no Remotion)

- `perspective` no contêiner com `perspective-origin` **na âncora do produto** (a barrinha). Assim ela
  fica exatamente em (ax, ay) qualquer que seja o giro, e textos, gotas e anéis em 2D acertam o alvo.
- Notebook desenhado em código: tampa preta fosca, aresta de alumínio que pega a luz, webcam com reflexo.
  O vidro leva um reflexo bem fraco que anda ao contrário da câmera.
- **Profundidade de campo**: uma cópia desfocada por cima, com máscara em gradiente linear **no vertical
  da câmera** (ângulo `roll + 180`). A faixa nítida fica em volta da barrinha e respira devagar (0,2 Hz).
  - Erro que cometemos: `roll + 90` fez uma faixa vertical (texto nítido de um lado e borrado do outro).
  - Cena com texto para ler (cartões de aviso) precisa de faixa larga e deslocada para baixo
    (`focoMeia`, `focoY`) e de menos desfoque.
- **Borrão de movimento de verdade**: vários instantes por quadro (obturador de 180°), empilhados com
  opacidade `1/(i+1)`, ou seja, uma média exata. O número de instantes cresce com a velocidade (até 10).
- Grão em 4 texturas que se alternam, vinheta leve e brilho (halação) em `screen`.

## Fundo: escritório claro x grafite

O fundo de escritório pintado em código (luz HDR, bokeh de disco, curva ACES) passou como "filmado" no
teste isolado. No filme, porém, os títulos ficam **acima** da barrinha, justamente onde aparece o fundo:
- texto branco sobre parede clara não se lê;
- uma sala clara no meio de um filme grafite parece outra peça.

Por isso, no filme, use o fundo grafite com duas luzes de marca bem desfocadas e com paralaxe. Guarde o
teste do escritório para mostrar a opção.

## Integração com cenas 2D

- **Corte seco** entre a cena 3D e a 2D funciona sem esforço: corte na batida.
- **Onda/anel de troca**: deixe a pose com a âncora no centro do anel (540, 676) nos quadros da troca,
  ou desenhe o anel na âncora da pose daquele quadro.
- **Cartão final**: não ponha o cartão dentro da câmera, porque o texto inclinado perde leitura e a física
  da gota se desencontra. Faça um "pouso": o quadro inteiro entra levemente inclinado no corte e endireita
  em 1,5 s com jerk mínimo.
