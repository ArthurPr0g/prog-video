# Modelo de briefing de motion (Reels 9:16)

Copie para `planning/briefing-motion.md` do projeto e preencha. Os campos entre `[ ]` são
perguntas para a pessoa; os outros valores são os padrões, que ficam se ela não disser nada.
A estrutura segue a anatomia dos prompts mais fortes da biblioteca awesome-opus5-5-videos.

```text
<entradas>
Pedir: [nome da marca/produto], [frase principal de até 6 palavras], [3 passos ou 3 provas],
[logo em SVG/PNG], [fotos ou clipes reais], [música com drop, ~120 BPM, licença comercial].
Padrões se faltar: música da Mixkit (licença gratuita), fotos/clipes do próprio material bruto.
Fonte de verdade: [arquivo ou link]. Todo número, nome, preço e promessa na tela sai daqui.
Nada inventado: sem cliente, depoimento, resultado ou painel falso.
</entradas>

<direcao>
Peça: [vinheta de abertura | cartão final | explicador | lançamento de produto | sobreposição].
Conceito em uma frase: [um objeto que carrega a história do começo ao fim].
Formato: 1080×1920, 30 fps, [N] s. Nada importante nos 270 px de cima, ~450 px de baixo e
120 px da direita.
Paleta: fundo [#], texto [#], destaque único [#] (a única cor saturada).
Fontes: Inter ou Geist; [peso 800–900] nos títulos e [600] nos rótulos; números tabulares.
Curva: mola sem passar do alvo (w 18–30); saídas com aceleração exponencial.
  (Se a marca tem curva própria, ex.: cubic-bezier(.2,.7,.1,1) sem bounce/glitch, ela vale.)
Câmera: um movimento suave por cena, empurrão lento contínuo de 1,03 a 1,06.
Proibido: fade cruzado entre cenas, partículas, brilho/lens flare, gradiente genérico, rebote,
tremor, separação RGB, parado mais de 1 s, cara de template.
</direcao>

<estrutura>
[BPM] BPM, [N] batidas; a música começa [X] batidas antes do drop.
0,0–2,0 s  Gancho: [o que aparece] · texto: "[exato]" · sai por: [forma/máscara]
2,0–… s    [cena] · texto: "[exato]" · objeto que passa para a próxima: [qual]
…          Drop: [o momento mais forte, exatamente na batida do drop]
últimos 2–3 s  Cartão final: [marca + chamada + @/site], parado o tempo de ler.
Três momentos-assinatura (descritos sem nome de efeito): 1) … 2) … 3) …
</estrutura>

<construcao>
Remotion do kit (useCurrentFrame); tudo função do tempo; sem aleatório sem semente.
Movimento começa 0,05 s antes da batida. Letras escalonadas a 1/16 de compasso.
Desfoque de movimento por subquadros só nos movimentos rápidos.
Teste de 5 s antes do filme inteiro.
</construcao>

<verificacao>
Still por batida forte → corrigir → render → folha a cada 0,2 s + densa nas transições →
revisão como crítico contra este briefing → qa-de-video. Funciona sem som. Primeiro quadro
é uma imagem pronta. Versão só com música junto.
</verificacao>
```
