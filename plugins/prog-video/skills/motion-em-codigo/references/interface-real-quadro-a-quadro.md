# Interface REAL do app, quadro a quadro, a 60 fps (sem gravar a tela)

Técnica criada num caso real (Reels de lançamento de app, 17-18/11/2026, 40 s, 1080x1920, 60 fps, 0 quadro duplicado). Use quando o vídeo
precisa mostrar **o produto de verdade** (a regra "toda função aparece rodando na interface real") e a interface é
HTML (Electron, pywebview, site, painel). Melhor que gravar a tela: determinístico, 60 fps exatos, em qualquer escala,
com dados de exemplo e sem tocar no app.

Script pronto: `scripts/interface_real/motor.mjs` (copie para `projeto/captura/` e ajuste `UI` e `CHROME`).

## Como funciona

1. **Servidor local só de leitura** para a pasta da interface (`http://127.0.0.1:PORTA/...`). Em `file://` os módulos
   ES são bloqueados por CORS (a página do mapa importava o Mind Elixir e ficou em branco).
2. **Ponte simulada**: `addInitScript` cria `window.pywebview.api` (ou a API que a página espera) como um `Proxy` que
   devolve dados de exemplo; rotas desconhecidas devolvem `null`. Campos que andam com o tempo (timer, gravação,
   posição da música, tempo da fala) são calculados dentro de `estado()` a partir de `Date.now()` (que é o relógio
   virtual). Função que a página chama sem `await` (ex.: `caminho_do_arquivo(f)`) tem de ser síncrona no stub.
3. **Relógio virtual**: `page.clock.install({time})` **e logo depois `page.clock.pauseAt(...)`**. Sem o `pauseAt`
   o tempo virtual continua andando junto com o real: cada print "comia" ~20 ms e a animação aprovada tocou 4x mais
   rápido. Depois, só `page.clock.runFor(ms)` anda (1000/60 por quadro, arredondado e acumulado).
4. **Animações CSS e WAAPI** não seguem o relógio do Playwright. A cada quadro: `document.getAnimations()`, pausar
   cada uma e pôr `currentTime` = tempo virtual desde que ela apareceu (guardar o "nascimento" num `WeakMap`); quando
   passar do fim, `finish()`.
5. **`Math.random` com semente** (mulberry32) no `addInitScript`: partículas e sorteios saem iguais em toda execução.
6. **Print com fundo transparente** (`omitBackground: true`, `html,body{background:transparent}`), PNG, `dpr` =
   escala final na câmera (k=4 -> dpr 4 a 4,5; k até 3 -> dpr 3). O vídeo (Remotion) põe os PNGs no lugar certo.
7. **Ações por quadro** (`{f, js}`) em quadros DO FILME, vindas da mesma tabela de tempos do vídeo e do som:
   mudar o estado, disparar eventos (`DragEvent` com `DataTransfer` + `File` para soltar arquivo), clicar no botão real.
   **Medir posições** (`getBoundingClientRect`) no quadro do clique e salvar `medidas.json`: o cursor desenhado no
   vídeo vai até o botão real.
8. 480 quadros a dpr 4 levam ~40 s. Os clipes rodam em série num processo só (Chrome + servidor).

## Armadilhas que custaram tempo

- **Viewport mais estreito que o cartão aberto** corta a interface (a ilha aberta tinha ~540 px CSS). Use o mesmo
  viewport em todos os clipes que aparecem no mesmo lugar e confira a largura na folha de contato.
- **Mudar a largura do viewport sem recapturar** um clipe antigo: o vídeo usa a largura nova e o clipe velho aparece
  33 % maior (salto na troca para o clipe seguinte). Guarde viewport e dpr na tabela de clipes e recapture tudo que
  depende dela.
- **Comportamento real que muda o roteiro**: o "!" de susto segura o aviso ~0,9 s; avisos que chegam juntos empilham
  de uma vez; a ilha só celebra fim de tarefa com o campo `progresso`. Leia a folha de contato do clipe ANTES de montar
  e ajuste os tempos (ou registre como fato), em vez de forçar.
- **O stub precisa guardar o que a página grava**: o botão "Traduzir letra" grava a config pela ponte; se o `estado()`
  seguinte devolve a config antiga, a tradução "desliga sozinha".
- **Nada de recurso falso**: antes de pôr na tela, confira no código o que a interface realmente mostra (no caso real,
  "mensagem privada desfocada" não valia para a ilha; o passo do controle visual só aparece na bolinha, não no Entalhe;
  o nível de volume só aparece pela rodinha do mouse).
- Nome real no código da interface (abas com nomes de empresas ou pessoas reais): troque só na captura com um `MutationObserver` no texto,
  sem mexer no app, e registre como pendência do produto.

## No Remotion

- `publicDir` = pasta dos PNGs; `<Img src={staticFile(`quadros/${clipe}/${i}.png`)}>` com `i = f - clipe.ini` (limitado).
- Uma "Tela" (espaço CSS da interface) com origem na âncora do produto e `transform: scale(k)`; a câmera é só `k(f)`.
- Clipe de cena com troca em onda: comece a captura **16 quadros antes** da troca (a onda começa 14 antes da batida);
  senão o começo da cena repete o quadro 0 (quadro duplicado no QA).
