# Projeto da prévia

A animação do topo do README (`docs/previa.webp`) foi feita com o próprio plugin: skill `motion-em-codigo`, em Remotion. Peça de 11 s, 1280×720, 30 fps, montada sobre uma grade de 120 BPM.

## Cenas

| Quadros | Cena |
|---|---|
| 0–60 | 01 · As filmagens brutas voam para a linha do tempo |
| 60–120 | 02 · Cortes na batida (120 BPM) |
| 120–165 | 03 · Legenda no tempo de cada palavra |
| 165–225 | 04 · Cor e luz: cortina de antes e depois sobre o mesmo plano |
| 225–270 | 05 · Conferência antes de postar, com medidor de −14 LUFS |
| 270–330 | Cartão final com o comando de instalação |

## Filmagens

Todas em domínio público (CC0), do Wikimedia Commons, com a licença conferida na página de cada arquivo:

- `Sunset_on_Eiffel_Tower_in_Paris_-_Vimeo.webm` → `eiffel.mp4` e `eiffel2.mp4`
- `Body_surfing_a_wave.webm` → `onda.mp4`
- `Maradu_Backwaters.webm` → `remanso.mp4` e `remanso_cor.mp4`
- `Waterfall_in_Huascarán_National_Park_-_Peru.webm` → `cachoeira.mp4`

Os clipes não estão no repositório. Para refazer:

1. Baixe os arquivos acima e corte cada um em 540×960 (9:16), H.264, alguns segundos, em `public/`, com os nomes da lista. `remanso_cor.mp4` é o mesmo trecho do `remanso.mp4` com o tratamento de cor (`curves` + `eq` do FFmpeg). Gere também uma miniatura `.jpg` de cada clipe (`eiffel.jpg`, `onda.jpg` etc.).
2. `npm install`
3. `npm run render`
4. Versão do README: `ffmpeg -i out/previa.mp4 -vf "fps=24,scale=760:-1:flags=lanczos" -c:v libwebp -loop 0 -q:v 85 -compression_level 6 previa.webp`
