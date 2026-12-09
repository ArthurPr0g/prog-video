<div align="center">

# 🎬 Prog Video

**Edição de vídeo profissional dentro do Claude Code.**
Você entrega a pasta com as filmagens, o Claude devolve o Reels pronto: cortes na batida, cor, estabilização, legendas, mixagem e conferência de qualidade.

</div>

> [!TIP]
> ### 🤖 Instale colando uma frase no Claude
> Copie a linha abaixo (botão no canto do quadro) e cole no chat do **Claude Code** ou do **app do Claude**. Ele instala o plugin **e tudo que o seu computador precisa**, explicando cada passo. Não precisa saber nada técnico.
>
> ```
> Instale esse plugin: https://github.com/ArthurPr0g/prog-video
> ```
>
> Usa o **Codex** (ChatGPT)? Veja [Instalar no Codex](#-instalar-no-codex-chatgpt).

<div align="center">

[![Versão](https://img.shields.io/github/v/tag/ArthurPr0g/prog-video?label=vers%C3%A3o&color=ff6f91)](CHANGELOG.md)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-8fd06a)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](https://claude.com/claude-code)
[![Estrelas](https://img.shields.io/github/stars/ArthurPr0g/prog-video?style=social)](https://github.com/ArthurPr0g/prog-video/stargazers)

<img src="docs/previa.webp" alt="Prévia de 11 segundos feita com o próprio plugin: as filmagens brutas voam para a linha do tempo, os cortes caem na batida, a legenda aparece palavra por palavra, a cor ganha um antes e depois e o áudio é conferido em −14 LUFS, num celular ao lado da linha do tempo" width="760">

**[Instalar](#-instale-em-30-segundos)** · **[As 6 skills](#-as-6-skills)** · **[Requisitos](#-requisitos)** · **[Como funciona](#-como-funciona)** · **[English](README.en.md)**

</div>

---

> ⭐ **Se o Prog Video te poupar uma tarde de edição, deixe uma estrela.** Leva um segundo e ajuda outras pessoas a encontrarem o projeto.

## ✨ Por que você vai querer

- 🎞️ **Do bruto ao pronto num pedido só.** "Monta um Reels da viagem com essas filmagens" já basta: o Claude assiste ao material, escolhe os melhores takes, monta a narrativa e exporta.
- 🥁 **Cortes que caem na batida.** A música é analisada (BPM, compassos, drop) e editada no compasso para casar com os cortes, em vez de terminar no meio de uma frase.
- 🗣️ **Legenda por palavra.** As falas são transcritas com Whisper large-v3 no seu PC, com o tempo de cada palavra, para legendar e cortar no ponto exato.
- 📱 **Tremido corrigido de verdade.** Estabilização escolhida pelo tipo de tomada (mão, carro, caminhando, acelerada) e medida antes e depois, não no olho.
- 🔊 **Som no padrão das redes.** Ducking da música sob as falas, efeitos no quadro certo e entrega em −14 LUFS / −1 dBTP, com uma versão sem trilha.
- ✅ **Conferência antes de postar.** Um loop de QA mede exposição, nitidez, tremor, cor entre cortes, ritmo, velocidade de leitura das legendas e áudio, corrige e repete até zerar.
- 🪄 **Motion graphics em código.** Vinhetas, cartão final, texto animado e lançamento de produto com Remotion, partindo de uma biblioteca de 703 vídeos de referência feitos com o Claude.

## 🚀 Instale em 30 segundos

**O jeito mais fácil: copie e cole no chat do Claude Code** (botão de copiar no canto do quadro):

```
Instale esse plugin: https://github.com/ArthurPr0g/prog-video
```

O Claude instala o plugin **e tudo que ele precisa no computador** (FFmpeg, Node.js, Python e as bibliotecas de vídeo), explica cada passo em palavras simples e avisa quando terminar. Você não precisa saber nada técnico: se o Windows pedir permissão, é só clicar em **Sim**.

**Ou você mesmo, no terminal do Claude Code:**

```
/plugin marketplace add ArthurPr0g/prog-video
/plugin install prog-video@prog-video
```

**Ou pelo shell:**

```bash
claude plugin marketplace add ArthurPr0g/prog-video
claude plugin install prog-video@prog-video
```

**No app desktop:** clique no **+** ao lado da caixa de mensagem → **Plugins** → **Add marketplace** com `ArthurPr0g/prog-video` → **Add plugin**.

Depois de instalar, abra uma conversa nova: as skills entram sozinhas quando o pedido combina com elas.

<details>
<summary><b>Atualizar e desinstalar</b></summary>

```bash
claude plugin marketplace update prog-video   # busca a versão mais nova
claude plugin update prog-video@prog-video    # aplica
claude plugin uninstall prog-video@prog-video # remove
```

</details>

### 🟢 Instalar no Codex (ChatGPT)

As 6 skills seguem o padrão aberto de skills (pasta com `SKILL.md`), que o [Codex](https://developers.openai.com/codex/skills) também lê. Só muda a instalação. Cole isto no Codex:

```
Instale as skills do Prog Video e prepare o meu computador, seguindo a seção "Para o Codex" do README: https://github.com/ArthurPr0g/prog-video
```

O chat comum do ChatGPT (site ou app) não serve: o plugin precisa de uma IA que trabalhe no seu computador, abrindo os arquivos e rodando FFmpeg, Python e Remotion.

## 🧰 As 6 skills

Você não precisa chamar nenhuma pelo nome. Basta pedir do seu jeito:

| Skill | O que faz | Peça assim |
|---|---|---|
| 🎞️ **edicao-de-video** | Material bruto (vídeos e fotos de celular, áudios, prints) vira vídeo editado, 9:16 ou horizontal, com narrativa, cortes no ritmo, cor, textos, legendas, mixagem e QA. Traz um kit de scripts que vira o projeto do vídeo. | *"monta um Reels da viagem com essa pasta"*, *"alonga esse take"*, *"troca a música"* |
| 📱 **estabilizacao-de-video** | Diagnostica o tremor e escolhe entre vidstab, trava de horizonte (janela do carro), rampa de velocidade e estabilização leve. Mede antes e depois. | *"o vídeo do carro balança"*, *"quero com cara de gimbal"* |
| 🗣️ **transcricao-de-audio** | Whisper large-v3 local, com tempo por palavra, filtro de alucinações e confirmação das falas duvidosas. Serve para legendas e para garimpar frases em horas de gravação. | *"transcreve essa palestra"*, *"acha uma frase boa pra abrir"* |
| 🔊 **audio-para-video** | Trilha licenciada escolhida pela estrutura (energia, BPM, drop), música editada no compasso, ducking, efeitos sincronizados e master −14 LUFS / −1 dBTP. | *"coloca uma música"*, *"a voz some embaixo da trilha"* |
| ✅ **qa-de-video** | Mede o MP4 final contra critérios objetivos, revisa cada corte, corrige, exporta de novo e repete até não sobrar pendência. | *"revisa o vídeo antes de postar"*, *"faz um loop de melhoria"* |
| 🪄 **motion-em-codigo** | Peças animadas em Remotion, HTML/Canvas/SVG/GSAP ou Three.js: vinheta, cartão final, texto cinético, explicador, lançamento de produto. | *"faz uma vinheta de abertura"*, *"anima esse texto"* |

## 📋 Requisitos

| Ferramenta | Para quê | Como instalar (Windows) |
|---|---|---|
| **FFmpeg** "full build" no PATH | cortes, cor, estabilização (vidstab), loudness | `winget install Gyan.FFmpeg` |
| **Node.js 20+** | Remotion (textos animados e montagem) | `winget install OpenJS.NodeJS.LTS` |
| **Python 3.12** | scripts de análise, transcrição e mixagem | `winget install Python.Python.3.12` |
| **GPU NVIDIA** *(opcional)* | Whisper large-v3 rápido (5 h de áudio em ~7 min numa RTX 5080); sem ela, a transcrição cai sozinha para a CPU, bem mais devagar | driver atualizado |

- **Sistema:** feito e testado no **Windows 10/11** (alguns atalhos são `.ps1`). Os scripts Python e o Remotion também rodam em macOS e Linux.
- **Não precisa instalar nada à mão:** ao instalar o plugin pelo chat, o Claude roda o [`preparar-ambiente.ps1`](plugins/prog-video/scripts/preparar-ambiente.ps1), que confere o que já existe e instala o que falta, inclusive o ambiente isolado do Python (`venv`). Para só conferir: `preparar-ambiente.ps1 -SoConferir`. O passo a passo manual está em [`kit/README.md`](plugins/prog-video/skills/edicao-de-video/kit/README.md).
- **Ouvido do Claude (opcional):** o [earshot](https://github.com/Leonxlnx/earshot) dá ao Claude uma crítica do áudio do vídeo final. A skill de áudio traz um script que o instala.

## ⚙️ Como funciona

Cada vídeo vira uma pasta de projeto com etapas que podem ser refeitas a qualquer momento:

```
1. inventário       o que tem na pasta: duração, orientação, data, fala ou não
2. assistir         folhas de contato, transcrição e medidas de cada take (brilho, nitidez, tremor, som)
3. roteiro          planning/edl.json: a ordem dos planos, a duração em batidas e as legendas
4. tratar           corte com folga, estabilização, cor e ruído de cada plano
5. música           batidas, compassos e drop; a trilha é editada para o tamanho do vídeo
6. montar           planning/montagem.json → Remotion renderiza a imagem
7. mixar            música + falas + efeitos, com ducking e master −14 LUFS
8. QA               medições + folha de cortes; corrige e exporta de novo
```

Como tudo sai de arquivos de texto (`edl.json`, `montagem.json`), pedir *"corta esse plano pela metade"* ou *"troca a música"* refaz só o necessário, sem começar do zero.

## 🙏 Créditos

- [**awesome-opus5-5-videos**](https://github.com/yihui-dev/awesome-opus5-5-videos) (MIT): a biblioteca de vídeos de referência usada pela skill de motion.
- [**earshot**](https://github.com/Leonxlnx/earshot) (MIT): crítica de áudio por IA.
- [**Remotion**](https://www.remotion.dev): montagem do vídeo em React. Tem [licença própria](https://www.remotion.dev/license): grátis para pessoas e empresas de até 3 pessoas, inclusive uso comercial; empresas maiores precisam da licença paga.
- Trilhas sugeridas pela skill vêm do [Mixkit](https://mixkit.co/license/), que tem licença própria. Confira sempre a licença da faixa antes de publicar.
- A prévia do topo foi feita com o próprio plugin ([projeto](docs/previa-projeto/)), com filmagens em domínio público (CC0) do [Wikimedia Commons](https://commons.wikimedia.org).

## 📄 Licença

[MIT](LICENSE) © 2026 Arthur Prog

---

## 🧭 Para a IA: qual caminho seguir

Se alguém te mandou este link para instalar ou usar o Prog Video, veja primeiro onde você está rodando e siga só o caminho certo:

- **Você é o Claude Code** (consegue rodar o comando `claude`): siga [Para o Claude](#-para-o-claude-como-instalar-este-plugin).
- **Você é o Codex** (OpenAI): siga [Para o Codex](#-para-o-codex-como-instalar-as-skills).
- **Você é outra IA que roda comandos no computador da pessoa** (Gemini CLI, Cursor, GitHub Copilot ou outra): siga os passos 1 e 3 de [Para o Codex](#-para-o-codex-como-instalar-as-skills) para baixar o repositório e preparar o computador. Copie as pastas das skills para a pasta de skills que a sua ferramenta lê, se ela tiver uma; se não tiver, leia as skills direto de `~/prog-video/plugins/prog-video/skills/<nome-da-skill>/SKILL.md`.
- **Você não consegue rodar comandos nem abrir arquivos no computador da pessoa** (chat comum do ChatGPT, do Claude ou do Gemini, no site ou no app): diga isso numa frase simples, explique que o Prog Video precisa do **Claude Code** ou do **Codex** (que vem no ChatGPT Plus) e pare por aí. Não finja que instalou nem tente editar o vídeo.

Se a pessoa também pediu um vídeo na mesma mensagem, depois de instalar não peça para ela abrir outra conversa: leia o `SKILL.md` da skill `edicao-de-video` na pasta onde você instalou (e as outras skills quando forem úteis) e siga as instruções.

## 🤖 Para o Claude: como instalar este plugin

Se alguém te pediu para instalar este plugin, considere que a pessoa pode não ser técnica: faça tudo por ela, explique cada passo numa frase simples, sem jargão, e só peça algo quando for indispensável (por exemplo, clicar em **Sim** na janela de permissão do Windows). Siga nesta ordem:

1. **Plugin:** rode `claude plugin marketplace add ArthurPr0g/prog-video` e depois `claude plugin install prog-video@prog-video` (escopo de usuário). Confira com `claude plugin list`.
2. **Ferramentas, no Windows:** avise numa frase o que vai instalar (FFmpeg, Node.js, Python e as bibliotecas de vídeo e áudio: cerca de 1 GB, ou uns 3 GB com placa NVIDIA) e que leva alguns minutos. Depois rode o script que vem com o plugin:
   ```powershell
   $base = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { "$HOME\.claude" }
   $s = Get-ChildItem "$base\plugins\cache\prog-video\prog-video\*\scripts\preparar-ambiente.ps1" | Sort-Object LastWriteTime | Select-Object -Last 1
   powershell -NoProfile -ExecutionPolicy Bypass -File $s.FullName
   ```
   O script pula o que já existe, instala o que falta pelo `winget` e termina com um resumo `[ok]`/`[falta]` (sai com código 0 quando está tudo pronto). Se ficar algum `[falta]`:
   - logo depois de instalar algo: rode o script de novo; se continuar, peça para a pessoa fechar e abrir o Claude Code (o PATH novo só vale numa sessão nova) e rode outra vez;
   - sem `winget`: peça para instalar o **Instalador de Aplicativo** pela Microsoft Store (https://apps.microsoft.com/detail/9NBLGGH4NNS1) e rode de novo.
3. **Ferramentas, no macOS ou Linux** (não há script): instale FFmpeg, Node.js 20+ e Python 3.12 (`brew install ffmpeg node python@3.12` no macOS; `ffmpeg`, `python3-venv` e Node pelo NodeSource no Debian/Ubuntu), confira se o FFmpeg tem estabilização (`ffmpeg -filters | grep vidstab`), crie o venv em `~/.venvs/whisper` e instale nele `faster-whisper scenedetect opencv-python-headless pyloudnorm soundfile pedalboard librosa pillow`. Nas skills, use esse caminho no lugar de `%LOCALAPPDATA%\venvs\whisper`.
4. **Opcional:** ofereça o earshot (crítica do áudio por IA, mais ~1,1 GB): no Windows, o mesmo script com `-ComSom`.
5. **Fim:** diga em linguagem simples que está tudo pronto, que as skills valem a partir da **próxima conversa** e dê dois exemplos de pedido: *"monta um Reels com os vídeos da pasta X"* e *"transcreve esse áudio com o tempo de cada palavra"*. Não precisa explicar FFmpeg, venv ou Remotion: o modelo de transcrição (~3 GB) baixa sozinho na primeira transcrição e o Remotion se instala no primeiro vídeo.

## 🤖 Para o Codex: como instalar as skills

Se alguém te pediu para instalar o Prog Video no Codex, siga o mesmo cuidado da seção acima: faça tudo pela pessoa, explique cada passo numa frase simples e só peça algo quando for indispensável. O Codex lê as skills do usuário em `~/.agents/skills` ([documentação](https://developers.openai.com/codex/skills)).

1. **Baixar:** clone o repositório em `~/prog-video` (`git clone https://github.com/ArthurPr0g/prog-video "$HOME/prog-video"`; se já existir, `git -C "$HOME/prog-video" pull`). Sem git, baixe e extraia `https://github.com/ArthurPr0g/prog-video/archive/refs/heads/main.zip` no mesmo lugar.
2. **Copiar as skills:** copie cada pasta de `plugins/prog-video/skills/` **inteira** (com `kit/`, `scripts/` e `references/`) para `~/.agents/skills/`, mantendo os nomes, por cima de versões antigas:
   ```powershell
   $dest = "$HOME\.agents\skills"; New-Item -ItemType Directory -Force $dest | Out-Null
   Copy-Item "$HOME\prog-video\plugins\prog-video\skills\*" $dest -Recurse -Force
   ```
   No macOS ou Linux: `mkdir -p ~/.agents/skills && cp -R ~/prog-video/plugins/prog-video/skills/* ~/.agents/skills/`.
3. **Ferramentas, no Windows:** como no passo 2 da seção do Claude, mas rodando o script a partir do repositório baixado:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\prog-video\plugins\prog-video\scripts\preparar-ambiente.ps1"
   ```
   Os casos de `[falta]` se resolvem do mesmo jeito (rodar de novo, reabrir o Codex, instalar o winget). No macOS ou Linux, siga o passo 3 da seção do Claude. O earshot (opcional) é o mesmo script com `-ComSom`.
4. **Nas skills:** quando uma skill falar em "pasta desta skill" ou "Base directory", use `~/.agents/skills/<nome-da-skill>`. Onde ela citar ferramentas do Claude, use as equivalentes do Codex.
5. **Fim:** o Codex detecta skills novas sozinho; se não aparecerem, peça para a pessoa reiniciar o Codex. Para atualizar no futuro, repita os passos 1 e 2. Termine como no passo 5 da seção do Claude.
