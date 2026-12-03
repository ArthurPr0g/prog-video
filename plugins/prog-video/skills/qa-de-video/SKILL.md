---
name: qa-de-video
description: Loop de melhoria e validação de um vídeo editado — mede o MP4 final contra critérios objetivos (exposição, nitidez, tremor, continuidade de cor nos cortes, ritmo na batida, velocidade de leitura das legendas, loudness, true peak, cliques, quadros pretos e congelados), revisa visualmente cada corte, corrige, exporta nova versão e repete até zerar pendências. Use quando pedirem "valida se está bem feito", "faz um loop de melhoria", "revisa o vídeo", "confere a qualidade antes de postar", "o que dá pra melhorar", ou antes de entregar qualquer versão final de vídeo.
---

# QA de vídeo (loop de melhoria)

Métrica sozinha não basta e olho sozinho não basta. Os dois juntos acharam, num projeto
real, wipes que não aconteciam, legenda sobreposta, estabilizador piorando o vídeo e um
take cortando o rosto da pessoa — coisas que nenhum dos dois pegaria isolado.

## O loop

1. **Exportar** a versão (`exportar.ps1 -Versao vN`) — versões numeradas, nunca sobrescrever.
2. **Medir**: `qa.py vN` → `analysis/qa/qa_vN.md` (APROVADO / ACEITO / ATENÇÃO) e
   `cortes_vN.jpg` (último quadro de cada plano | primeiro do seguinte).
3. **Olhar**: a folha de cortes inteira + quadros parados das partes alteradas
   (`npx remotion still --frame`) + tiras de quadros de trechos suspeitos.
4. **Separar defeito de intenção.** Para cada ATENÇÃO, decida: corrigir, ou aceitar com
   justificativa escrita em `planning/qa_aceites.json` (o relatório mostra "ACEITO (motivo)"
   — nunca esconda). Calibre critérios só com motivo real (ex.: cena noturna pode ter mais
   preto), registrado no código.
5. **Corrigir na causa**, não na métrica. Antes de forçar uma correção, confira se ela não
   piora outra coisa (estabilização forte cortou o assunto → reverteu).
6. **Repetir** até 0 pendentes; registre a evolução em `analysis/qa/evolucao.md`
   (versão, aprovados, aceitos, pendentes, o que mudou).

## Critérios (referências: Netflix Timed Text PT-BR; EBU R128 / ATSC)

| Área | Critério |
|---|---|
| Exposição | luma 45–200 (cena escura 12+); estouro ≤ 3% (telão 6%); preto puro ≤ 12% (escura 30%) |
| Nitidez/tremor | Laplaciano ≥ 40 (540×960); tremor ≤ 4 px/quadro (movimento intencional → aceito) |
| Continuidade | Δluma ≤ 45 e Δsat ≤ 0,18 entre planos do mesmo tratamento de cor |
| Ritmo | plano 0,45–6 s (exceto clímax); corte a ≤ 2 quadros da batida |
| Legenda | ≤ 17 caracteres/s e ≥ 0,83 s na tela, sem sobreposição |
| Áudio | −14 ±0,5 LUFS; true peak ≤ −1 dBTP; sem clique nos pontos de edição; fala ≥ 8 LU acima da música; `critique` do earshot sem item "major" |
| Técnico | sem preto acidental (`blackdetect`), sem tela parada > 0,5 s (`freezedetect`), 1080×1920, 30 fps, BT.709 limitado |

## Peça em 60 fps (motion e interface capturada): checagens extras

Scripts em `scripts/`: `qa_video.py` (formato, CFR, duplicados, congelados, pretos, trocas na batida,
continuidade da âncora, loudness; lê `remotion/src/eventos.json` com `trocas` e `cenas`), `medir_audio.py` (LUFS,
true peak 4x, LRA, cliques, silêncios, curva por segundo) e `ocr.ps1` (OCR do Windows, sem instalar nada; usa pt-BR ou, se
não houver, en-US; os termos proibidos vão em `-Termos`).

- **60 fps constantes**: `r_frame_rate` e `avg_frame_rate` = 60/1 e intervalo entre quadros sempre 16,667 ms (pts).
- **Quadros duplicados exatos**: md5 de cada quadro decodificado do **mestre** intra (ProRes), não do H.264. Só valem no
  cartão final parado. `mpdecimate` serve para achar trechos quase parados.
- **Troca na batida**: o pico da diferença entre quadros tem de cair a ±1 quadro da troca (onda centrada na batida).
- **Privacidade**: OCR a cada 0,25 s procurando nomes reais, `@`, domínio e nome da empresa; ler a folha inteira também.
- **Cor**: o ProRes do Remotion sai em BT.601 limitado **sem etiqueta** (medido: erro 1,35 contra 1,71 em BT.709);
  converter `bt601 -> bt709` no ffmpeg e etiquetar.
- Esperar processo em segundo plano no PowerShell: `(Get-Content $o -Raw) -notmatch 'x'` com arquivo vazio devolve
  `$null` e o laço termina na hora; use `[string](Get-Content ...)`. E `[IO.File]::ReadAllText("rel\x")` usa a pasta
  do processo, não a do `Set-Location`: passe sempre o caminho completo.

## Verificações que só o olho pega

- O **wipe** cai no quadro em que o objeto cobre a tela toda? (último quadro do plano)
- O **match cut** emenda movimento com movimento?
- O rótulo não disputa com texto do cenário? A legenda não cobre logo/rosto?
- O assunto do plano (o motivo dele existir) está no quadro depois do zoom da estabilização?
- O primeiro quadro do vídeo e a capa funcionam no grid?

### Trechos animados (motion em código)

- **Antes do render completo**: um still por batida forte (`npx remotion still --frame N`);
  corrija texto cortado, palavra órfã, contraste baixo e área segura invadida.
- **Depois**: folha de contato a cada 0,2 s + folha densa (16 a 20 quadros/s) em volta de cada
  transição. O elemento que atravessa o corte cai nos mesmos pixels dos dois lados?
- O conteúdo novo só entra depois que o anterior saiu (texto nunca se sobrepõe)?
- Nada parado mais de 1 s fora do cartão final; o vídeo se entende sem som; se for loop, o
  último quadro é igual ao primeiro.
- **Revise como crítico**: compare com o briefing (`planning/briefing-motion.md`) puxando os
  próprios quadros, sem partir do que você acha que corrigiu.

## Entregando

Diga o placar (aprovados / aceitos / pendentes), compare com a versão anterior, liste o que
foi corrigido e o que foi aceito e por quê. Abra o vídeo e a pasta para a pessoa.
