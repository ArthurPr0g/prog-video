---
name: audio-para-video
description: Trilha, efeitos sonoros e mixagem de vídeos para redes sociais com padrão de entrega profissional — escolhe música licenciada pela estrutura (energia, BPM, drop), edita a música no compasso para casar com os cortes, faz ducking sob as falas, sincroniza efeitos com eventos da imagem quadro a quadro e entrega em −14 LUFS / −1 dBTP, com versão sem trilha. Use quando pedirem "coloca uma música", "que trilha uso", "a voz some embaixo da música", "o áudio está baixo/estourado", "põe efeito sonoro nas transições", "sincroniza os sons com a animação", "faz uma versão sem música", ou em qualquer vídeo editado que vá ser publicado.
---

# Áudio para vídeo

## Alvos de entrega

| Parâmetro | Alvo | Por quê |
|---|---|---|
| Loudness integrado | −14 LUFS | Instagram/TikTok/YouTube normalizam perto disso; mais alto vira compressão |
| True peak | ≤ −1 dBTP | a conversão para AAC cria picos que não existiam |
| Fala acima da música | ≥ 8 LU na janela da fala (ideal 9–12) | abaixo disso a trilha engole a voz no celular |
| Versão sem trilha | sempre | para usar música da biblioteca do Instagram no app |

## Música

1. **Licença primeiro.** Mixkit "Stock Music Free License": permite vídeo em mídias sociais,
   comercial ou não, sem crédito obrigatório; proíbe CD/DVD, TV/rádio e jogos (conferido no
   site oficial). A biblioteca do Instagram é licenciada para conta pessoal, mas não sincroniza
   com os cortes. Música tocando no carro gravada junto com o vídeo: não use.
2. **Escolha pela estrutura, não só pelo nome.** `musica_candidatas.py` baixa e mede BPM e
   energia; gere a curva de energia (volume, grave, agudo, ataques) e procure: introdução
   contida, uma pausa curta e uma entrada forte (drop), e uma parte calma para o fecho.
   Você não consegue ouvir — diga isso e entregue 3 prévias de 30 s para a pessoa ouvir.
3. **Edite a música no compasso** (`musica_marcas.py` + grade regular ancorada no drop):
   segmento A (início → ponto de salto) e segmento B (parte calma), crossfade de potência
   constante de ~30 ms exatamente num início de compasso; fade final ~1,4 s.
4. A frase-tema termina no drop; o corte mais importante cai nele.

## Falas e ambiente

- Fala: `afftdn` + passa-alta 110 Hz + leve corte em 250 Hz + presença em 3,2 kHz +
  compressão 3:1; normalize cada fala a ~−17 LUFS; fades de 60–80 ms.
- **J-cut**: o som do plano começa antes da imagem (`audioLead`) quando a imagem do começo é ruim.
- Ambiente real dos planos a ~−31 LUFS com fades — dá vida sem competir.
- Plano com rampa de velocidade: sem som próprio (passos não acompanhariam).
- **Ducking**: −10 a −12 dB nas janelas das legendas (0,25 s antes, 0,1 s depois), rampa
  suave por média móvel com soma acumulada (convolução grande trava a mixagem).

## Efeitos sonoros

- Mixkit SFX (licença gratuita própria). Baixe candidatos e escolha **por medida**: duração,
  ataque e posição do pico (pop curto ~0,3 s com ataque imediato; whoosh que cresce até o pico).
- **Alinhe o pico do efeito ao evento** (o instante em que o caminhão cobre a tela, a bolha
  da mensagem aparecendo), não o início do arquivo.
- Contido: sem efeito repetido sem motivo; a resposta "importante" pode ganhar pop mais forte.
- Em motion graphics: **um whoosh curto e suave por troca de cena de verdade**, cliques e pops
  **só em ações que aparecem na tela**, e cada efeito um pouco acima da música, na sua própria
  faixa de frequência. Quando a animação vem de dados (colisões, contagens), gerar o som pelos
  mesmos dados deixa a sincronia exata por construção (ver `motion-em-codigo`).
- Para trilhas inteiras de efeitos sincronizadas com motion graphics (vídeo sem áudio
  original), veja `scripts/`: `build.py` (lista de cues por quadro), `loop.py`
  (monta → mede → ajusta), `verify.py` (sincronia e hierarquia), `render_music.py`
  (música editada na estrutura do vídeo, ancorada no maior drop). Lições desse fluxo:
  alinhar batidas pelo ataque na faixa 200 Hz–10 kHz (não pelo pico); respiro de ~50 ms antes
  de impactos grandes; sub em canal próprio sem saturação; saturação paralela para o grave
  aparecer no celular; caudas de impacto ≤ 1,5 s; critério de sincronia ATSC IS-191
  (−15/+45 ms); nunca normalizar LUFS dentro do loop — ganho do master fixo.

## Ouvido e juiz: earshot (desde 10/11/2026)

Claude não escuta. O **earshot** (servidor MCP `earshot`, github.com/Leonxlnx/earshot, MIT,
modelos CLAP + AST locais, sem nuvem) é o ouvido do fluxo: use-o **antes de dizer como algo soa**.

| Momento | Ferramenta | Uso |
|---|---|---|
| Escolher entre candidatos | `rank` → `find` → `describe` | ordena por descrição ("a short fast air whoosh"); `z ≥ 3` = forte |
| Conferir se é gravação real | `realness` | `p_real` ≥ 0,77; flagra beep/oscilador feito em código |
| Revisar a mixagem pronta | `critique` (sem `fast` antes de entregar) | nota contra 7 filmes de lançamento profissionais + o que corrigir com minutagem |
| Antes × depois de um ajuste | `ab` | confirma que a mudança fez o que você queria |
| Números exatos | `measure` | LUFS, true peak, piso de ruído, cliques |
| Som que não existe em banco | `sfx_list` / `sfx_render` | 252 sons prontos com duração e pico ajustáveis ao quadro |

**Instalar o earshot (Windows):** o programa, os modelos e o registro do MCP vêm com
`scripts/instalar-ferramentas-de-som.ps1`.

**Fontes de som novas:** `openverse` (skill; 5 mi+ de áudios abertos, busca e baixa com `.json`
de autor e licença; prefira `--license cc0`; nunca NC em vídeo de empresa). Mixkit continua
sendo a fonte padrão.

**Teste comparativo (10/11/2026, vídeo "Dia do Profissional de TI", mesmas 76 marcações):**
- Nosso fluxo (`scripts/`, loop com métricas): `critique` = **launch-grade**, 20/21 métricas.
- Skill `sound-effects` sozinha (kit CC0 genérico, um som por marcação): **close**, 16/21 —
  volume oscilando 18 LU, médios ásperos, grave fraco, quase mono.
- Conclusão: **nosso fluxo continua sendo o principal**; o `sound-effects` serve para rascunho
  rápido de motion simples. O ganho real é o `critique` como juiz no fim de todo loop.
- O `critique` também pegou um erro nosso: a prévia saiu em −16,5 LUFS (alvo −14). Rode-o
  sempre no MP4 final.

**Defeitos no Windows (skill `sound-effects`):** rode com `PYTHONUTF8=1` (abre arquivos sem
UTF-8 e quebra com acento); passe a música **original inteira** (com a música já editada do
tamanho do vídeo o `sound_pass.py` quebra em `best[1]`). `real-sfx` precisa de uma biblioteca
de sons configurada (`setup.py init --library ...`); sem ela, só os 78 sons de interface.

## Lições de um Reels de lançamento de app (18/11/2026)

- **Efeitos 100 % sintetizados** (`scripts/sintese_efeitos.py`: gota de Minnaert, vidro FM, whoosh por filtro que
  varre, impacto, sucção invertida, pops afinados na escala da trilha, ambiência e cama tonal): licença própria, nada a
  comprovar, sincronia por construção (pico do som no quadro do evento). A versão sem trilha precisa de uma cama tonal
  muito baixa (~-33 dB) para não ter buracos de -50 LUFS entre os eventos.
- **Trilha pelo BPM exato**: `librosa.beat.beat_track` + reta pelas batidas (BPM = 60/inclinação) e o drop no ataque
  200 Hz-10 kHz perto da maior subida de energia. A estrutura que casou: intro do vídeo = 8 s antes do drop da faixa,
  drop no drop, trecho mais forte da faixa no degrau de 30 s e os 2 últimos compassos + cauda no fim.
- **Mixkit**: o texto da licença de música abre em `https://mixkit.co/license/modal/musicFree/` (a página principal só
  carrega o modal por JS); os dados da faixa (autor, licença) estão no JSON-LD das listagens. A licença **proíbe
  distribuir a música sozinha (music-only track)**: não entregue versão `só trilha`. Reivindicação: team@mixkit.co.
- **Limitador próprio** (pico estimado em 4x, antecipação de 4 ms, soltura de 90 ms) e ganho de entrada ajustado em laço
  até -14 LUFS: o `Limiter` do pedalboard sobe o volume sozinho e o laço normaliza/limita nunca fechava (saía -8,9 LUFS
  com pico 0 dBFS). Resultado medido no MP4: -14,0 LUFS, -1,5/-1,6 dBTP.
- **Corte curto (15 s) com trilha:** não recorte a música junto com a imagem (ela pula no meio da frase). Recorte só os
  efeitos e **reedite a música para o corte**: intro curta, drop no drop, emendas em tempo forte, último tempo forte da
  faixa ~1 s antes do fim (cauda até o fim). Conferir: batidas mapeadas x grade do vídeo (desvio médio 1,9 ms no caso real).
- **Trocar de trilha depois do QA** é barato quando a edição da música é um mapa por faixa (lista de `(t_vídeo, t_faixa, duração)`):
  medir BPM e drop, achar a seção cheia e o fim natural da faixa e escrever o mapa; o resto do pipeline não muda.

## Master

Compressão suave (1,8:1) → normalizar a −14 LUFS → limitar. **O limitador da JUCE
(pedalboard `Limiter`) aplica ganho de compensação** e sobe o LUFS: alterne normalizar e
limitar (com `reset()`) até pico ≤ −1,5 dBFS. Meça o MP4 final com `ffmpeg -af ebur128=peak=true`
(o AAC muda um pouco) e rode `verificar_mix.py` (fala × música por legenda, efeitos × música).

Depois rode o `critique` do earshot no MP4 final e corrija os itens "major" antes de entregar.
Ao entregar, diga os números medidos: LUFS integrado, true peak e a diferença fala×música de
cada fala. Se algum alvo não foi atingido, diga qual e por quê.
