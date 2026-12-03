---
name: estabilizacao-de-video
description: Diagnostica e corrige vídeo tremido de forma profissional — escolhe entre vidstab, trava de horizonte (tomadas pela janela do carro), rampa de velocidade "assada" e estabilização leve, e MEDE antes/depois em vez de confiar no olho. Use quando a pessoa disser "está tremido", "a estabilização ficou ruim", "o vídeo do carro balança", "acelerei e ficou tremendo", "quero com cara de gimbal", "deixa mais suave", ou ao tratar tomadas de celular na mão, de dentro de carro, caminhando ou aceleradas. Use também antes de aplicar vidstab em qualquer plano com primeiro plano em movimento rápido.
---

# Estabilização de vídeo

Lição central de um projeto real: **o estabilizador padrão piorou as tomadas da janela do
carro** (balanço do horizonte 4,09 → 6,24 px). Ele rastreia o que mais se mexe — a grade da
ponte, as árvores passando — e "corrige" o movimento errado. Estabilizar é diagnosticar
primeiro, medir sempre.

## Diagnóstico → ferramenta

| Situação | Ferramenta | Por quê |
|---|---|---|
| Janela de carro, horizonte lateral, paisagem | **Trava de horizonte** (`kit/horizonte.py`) | Mede só a faixa céu/paisagem distante (sem paralaxe) e corrige sobe-e-desce; mantém o deslocamento horizontal da viagem |
| Câmera na mão parada, pequena trepidação | vidstab leve (`smoothing` 10–20) | Bom quando o cenário é estático |
| Caminhada (POV, seguindo alguém) | vidstab leve ou nenhum | O balanço do passo é natural; forte dá zoom e corta o assunto |
| Giro intencional (da sombra para o carro) | nenhum | É movimento de câmera, não tremor; registre como aceito |
| Trecho acelerado | **Rampa assada + vidstab depois** | Aceleração amplia a tremida; estabilize o resultado acelerado |
| Câmera lenta em tomada com cerca/árvore perto | evitar interpolação | `minterpolate` gera fantasmas (colunas duplicadas) |

Estabilização forte (`smoothing` 35+) aplica zoom de compensação: confira se o assunto
(rosto, objeto) continua no quadro — numa versão, cortou o amigo rindo que era o motivo do plano.

## Trava de horizonte

`kit/horizonte.py` (chamado pelo `tratar_planos.py` quando o plano tem `"horizonte": [a, b]`,
a faixa vertical 0–1 onde ficam céu e paisagem distante):
1. Correlação de fase **com janela de Hanning** na faixa (ECC falhou em céu liso).
2. Descarta quadros sem confiança (resposta < 0,05 ou salto > 30 px — caminhão cobrindo).
3. Trajetória vertical acumulada, suavizada com Gaussiana σ≈24 quadros.
4. Corrige só o vertical (e inclinação, se medida), zoom 1,07 para esconder bordas.
O **sinal** da correção foi conferido empiricamente — se uma mudança de estimador piorar a
medida, teste o sinal invertido antes de qualquer outra coisa.

Resultado medido: ponte −47%, serra −47%, monumento −77% de balanço.

## Rampa de velocidade sem tremer

No intermediário: `trim` + `setpts=(PTS-STARTPTS)/vel` por trecho → `concat` →
`framerate=fps=30` (mistura quadros vizinhos = borrão de movimento natural) → vidstab →
cor. Cada mudança de velocidade numa batida da música. Limites que funcionaram: subida a pé
1,2–1,6× (1,8× voltou a tremer), revelação perto de 1,0× (0,85–1,15).

## Medir (sempre antes e depois, mesmo trecho)

- `kit/tremor_horizonte.py arquivo faixa_ini faixa_fim [ss dur]` → tremor e **balanço** (o
  que o olho percebe) da faixa do horizonte. Compare original × vidstab × trava.
- `kit/tremor_planos.py id...` → tremor global (engana com primeiro plano rápido).
- `kit/slitscan.py saida.jpg orig@ss@dur tratado.mp4` → verificação visual independente:
  coluna central de cada quadro lado a lado; horizonte estável = linha reta.
- O QA (`qa-de-video`) acusa tremor > 4 px/quadro; em movimento intencional, aceite com motivo.

Explique para a pessoa em linguagem simples o que estava causando o tremor e mostre os
números de antes e depois.
