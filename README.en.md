<div align="center">

# 🎬 Prog Video

**Professional video editing inside Claude Code.**
Hand Claude a folder of raw footage and get a finished Reel back: cuts on the beat, color, stabilization, captions, mixing and a quality check.

</div>

> [!TIP]
> ### 🤖 Install by pasting one line into Claude
> Copy the line below (button in the corner of the box) and paste it into the **Claude Code** chat or the **Claude app**. It installs the plugin **and everything your computer needs**, explaining each step. No technical knowledge needed.
>
> ```
> Install this plugin: https://github.com/ArthurPr0g/prog-video
> ```
>
> Using **Codex** (ChatGPT)? See [Install in Codex](#-install-in-codex-chatgpt).

<div align="center">

[![Version](https://img.shields.io/github/v/tag/ArthurPr0g/prog-video?label=version&color=ff6f91)](CHANGELOG.md)
[![MIT License](https://img.shields.io/badge/license-MIT-8fd06a)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](https://claude.com/claude-code)
[![Stars](https://img.shields.io/github/stars/ArthurPr0g/prog-video?style=social)](https://github.com/ArthurPr0g/prog-video/stargazers)

<img src="docs/previa.webp" alt="An 11-second preview made with the plugin itself: raw footage flies into the timeline, cuts land on the beat, captions appear word by word, the color gets a before and after and the audio is checked at −14 LUFS, on a phone next to the timeline" width="760">

**[Install](#-install-in-30-seconds)** · **[The 6 skills](#-the-6-skills)** · **[Requirements](#-requirements)** · **[How it works](#-how-it-works)** · **[Português](README.md)**

</div>

---

> ⭐ **If Prog Video saves you an afternoon of editing, leave a star.** It takes a second and helps other people find the project.

> The skills are written in Brazilian Portuguese, but Claude follows them in any language: just ask in English.

## ✨ Why you'll want it

- 🎞️ **From raw to finished in one request.** "Make a Reel of the trip with this footage" is enough: Claude watches the material, picks the best takes, builds the story and exports.
- 🥁 **Cuts that land on the beat.** The track is analyzed (BPM, bars, drop) and edited on the bar to match the cuts, instead of ending mid-phrase.
- 🗣️ **Word-level captions.** Speech is transcribed locally with Whisper large-v3, with timing for every word, to caption and cut at the exact point.
- 📱 **Real shake correction.** Stabilization picked by shot type (handheld, car, walking, sped-up) and measured before and after, not by eye.
- 🔊 **Social-media-ready sound.** Music ducked under speech, sound effects on the right frame, delivered at −14 LUFS / −1 dBTP, plus a version without music.
- ✅ **A check before you post.** A QA loop measures exposure, sharpness, shake, color across cuts, pacing, caption reading speed and audio, fixes and repeats until nothing is left.
- 🪄 **Motion graphics in code.** Openers, end cards, kinetic type and product launches in Remotion, starting from a library of 703 reference videos made with Claude.

## 🚀 Install in 30 seconds

**The easiest way: copy and paste into your Claude Code chat** (copy button in the corner of the box):

```
Install this plugin: https://github.com/ArthurPr0g/prog-video
```

Claude installs the plugin **and everything it needs on your computer** (FFmpeg, Node.js, Python and the video libraries), explains each step in plain words and tells you when it's done. No technical knowledge needed: if Windows asks for permission, just click **Yes**.

**Or do it yourself, in the Claude Code terminal:**

```
/plugin marketplace add ArthurPr0g/prog-video
/plugin install prog-video@prog-video
```

**Or from your shell:**

```bash
claude plugin marketplace add ArthurPr0g/prog-video
claude plugin install prog-video@prog-video
```

**In the desktop app:** click **+** next to the message box → **Plugins** → **Add marketplace** with `ArthurPr0g/prog-video` → **Add plugin**.

After installing, start a new conversation: the skills kick in on their own when a request matches them.

<details>
<summary><b>Update and uninstall</b></summary>

```bash
claude plugin marketplace update prog-video   # fetch the latest version
claude plugin update prog-video@prog-video    # apply it
claude plugin uninstall prog-video@prog-video # remove
```

</details>

### 🟢 Install in Codex (ChatGPT)

The 6 skills follow the open skills format (a folder with a `SKILL.md`), which [Codex](https://developers.openai.com/codex/skills) reads too. Only the install is different. Paste this into Codex:

```
Install the Prog Video skills and set up my computer, following the "For Codex" section of the README: https://github.com/ArthurPr0g/prog-video
```

The regular ChatGPT chat (website or app) won't work: the plugin needs an AI that works on your computer, opening your files and running FFmpeg, Python and Remotion.

## 🧰 The 6 skills

| Skill | What it does | Ask like this |
|---|---|---|
| 🎞️ **edicao-de-video** | Turns raw material (phone videos and photos, audio, screenshots) into an edited video, 9:16 or landscape, with story, rhythm, color, titles, captions, mix and QA. Ships a script kit that becomes the video's project. | *"make a Reel of the trip from this folder"*, *"swap the music"* |
| 📱 **estabilizacao-de-video** | Diagnoses shake and picks vidstab, horizon lock (car window), baked speed ramp or light stabilization. Measures before and after. | *"the car footage is shaky"*, *"make it look like a gimbal"* |
| 🗣️ **transcricao-de-audio** | Local Whisper large-v3 with word timing, hallucination filtering and double-checking of doubtful lines. | *"transcribe this talk"*, *"find a good opening line"* |
| 🔊 **audio-para-video** | Licensed music chosen by structure (energy, BPM, drop), edited on the bar, ducking, synced sound effects and a −14 LUFS / −1 dBTP master. | *"add music"*, *"the voice gets lost under the track"* |
| ✅ **qa-de-video** | Measures the final MP4 against objective criteria, reviews every cut, fixes, re-exports and repeats. | *"review the video before I post it"* |
| 🪄 **motion-em-codigo** | Animated pieces in Remotion, HTML/Canvas/SVG/GSAP or Three.js: opener, end card, kinetic type, explainer, product launch. | *"make an opening sting"*, *"animate this text"* |

## 📋 Requirements

| Tool | What for | How to install (Windows) |
|---|---|---|
| **FFmpeg** "full build" on PATH | cuts, color, stabilization (vidstab), loudness | `winget install Gyan.FFmpeg` |
| **Node.js 20+** | Remotion (animated text and assembly) | `winget install OpenJS.NodeJS.LTS` |
| **Python 3.12** | analysis, transcription and mixing scripts | `winget install Python.Python.3.12` |
| **NVIDIA GPU** *(optional)* | fast Whisper large-v3 (5 h of audio in ~7 min on an RTX 5080); without it, transcription falls back to the CPU, much slower | up-to-date driver |

- **OS:** built and tested on **Windows 10/11** (a few helpers are `.ps1`). The Python scripts and Remotion also run on macOS and Linux.
- **Nothing to install by hand:** when you install the plugin from the chat, Claude runs [`preparar-ambiente.ps1`](plugins/prog-video/scripts/preparar-ambiente.ps1), which checks what you already have and installs what's missing, including the isolated Python environment (`venv`). To only check: `preparar-ambiente.ps1 -SoConferir`. Manual steps are in [`kit/README.md`](plugins/prog-video/skills/edicao-de-video/kit/README.md).
- **Claude's ears (optional):** [earshot](https://github.com/Leonxlnx/earshot) gives Claude a critique of the final video's audio. The audio skill ships a script that installs it.

## ⚙️ How it works

Each video becomes a project folder with steps you can redo at any time:

```
1. inventory    what's in the folder: length, orientation, date, speech or not
2. watch        contact sheets, transcripts and per-take measurements (brightness, sharpness, shake, sound)
3. script       planning/edl.json: shot order, length in beats and captions
4. treat        trim with handles, stabilization, color and denoise for each shot
5. music        beats, bars and drop; the track is edited to the video's length
6. assemble     planning/montagem.json → Remotion renders the picture
7. mix          music + speech + effects, with ducking and a −14 LUFS master
8. QA           measurements + cut sheet; fix and re-export
```

Because everything comes from text files (`edl.json`, `montagem.json`), asking *"cut this shot in half"* or *"swap the music"* only redoes what's needed.

## 🙏 Credits

- [**awesome-opus5-5-videos**](https://github.com/yihui-dev/awesome-opus5-5-videos) (MIT): the reference video library used by the motion skill.
- [**earshot**](https://github.com/Leonxlnx/earshot) (MIT): AI audio critique.
- [**Remotion**](https://www.remotion.dev): video assembly in React. It has its [own license](https://www.remotion.dev/license): free for individuals and companies of up to 3 people, commercial use included; larger companies need a paid license.
- Music suggested by the skill comes from [Mixkit](https://mixkit.co/license/), which has its own license. Always check a track's license before publishing.
- The preview at the top was made with the plugin itself ([project](docs/previa-projeto/)), using public domain (CC0) footage from [Wikimedia Commons](https://commons.wikimedia.org).

## 📄 License

[MIT](LICENSE) © 2026 Arthur Prog

---

## 🧭 For the AI: which path to take

If someone sent you this link to install or use Prog Video, first check where you are running and follow only the right path:

- **You are Claude Code** (you can run the `claude` command): follow [For Claude](#-for-claude-how-to-install-this-plugin).
- **You are Codex** (OpenAI): follow [For Codex](#-for-codex-how-to-install-the-skills).
- **You are another AI that runs commands on the person's computer** (Gemini CLI, Cursor, GitHub Copilot or other): follow steps 1 and 3 of [For Codex](#-for-codex-how-to-install-the-skills) to download the repository and set up the computer. Copy the skill folders into the skills folder your tool reads, if it has one; if not, read the skills straight from `~/prog-video/plugins/prog-video/skills/<skill-name>/SKILL.md`.
- **You can't run commands or open files on the person's computer** (the regular ChatGPT, Claude or Gemini chat, on the web or in the app): say so in one plain sentence, explain that Prog Video needs **Claude Code** or **Codex** (included with ChatGPT Plus) and stop there. Don't pretend you installed it or try to edit the video.

If the person also asked for a video in the same message, don't ask them to open a new conversation after installing: read the `SKILL.md` of the `edicao-de-video` skill from where you installed it (and the other skills when useful) and follow its instructions.

## 🤖 For Claude: how to install this plugin

If someone asked you to install this plugin, assume they may not be technical: do everything for them, explain each step in one plain sentence with no jargon, and only ask for something when it's unavoidable (for example, clicking **Yes** on the Windows permission prompt). Do it in this order:

1. **Plugin:** run `claude plugin marketplace add ArthurPr0g/prog-video`, then `claude plugin install prog-video@prog-video` (user scope). Check with `claude plugin list`.
2. **Tools, on Windows:** say in one sentence what you're about to install (FFmpeg, Node.js, Python and the video and audio libraries: about 1 GB, or around 3 GB with an NVIDIA card) and that it takes a few minutes. Then run the script that ships with the plugin:
   ```powershell
   $base = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { "$HOME\.claude" }
   $s = Get-ChildItem "$base\plugins\cache\prog-video\prog-video\*\scripts\preparar-ambiente.ps1" | Sort-Object LastWriteTime | Select-Object -Last 1
   powershell -NoProfile -ExecutionPolicy Bypass -File $s.FullName
   ```
   It skips whatever is already there, installs what's missing through `winget` and ends with an `[ok]`/`[falta]` summary (exit code 0 when everything is ready; the messages are in Portuguese, `falta` means missing). If anything is still missing:
   - right after installing something: run the script again; if it persists, ask them to close and reopen Claude Code (the new PATH only applies to a new session) and run it once more;
   - no `winget`: ask them to install **App Installer** from the Microsoft Store (https://apps.microsoft.com/detail/9NBLGGH4NNS1) and run it again.
3. **Tools, on macOS or Linux** (no script): install FFmpeg, Node.js 20+ and Python 3.12 (`brew install ffmpeg node python@3.12` on macOS; `ffmpeg`, `python3-venv` and Node from NodeSource on Debian/Ubuntu), check that FFmpeg has stabilization (`ffmpeg -filters | grep vidstab`), create the venv at `~/.venvs/whisper` and install `faster-whisper scenedetect opencv-python-headless pyloudnorm soundfile pedalboard librosa pillow` in it. In the skills, use that path instead of `%LOCALAPPDATA%\venvs\whisper`.
4. **Optional:** offer earshot (AI critique of the audio, ~1.1 GB more): on Windows, the same script with `-ComSom`.
5. **Done:** tell them in plain words that everything is ready, that the skills apply from the **next conversation**, and give two example requests: *"make a Reel from the videos in folder X"* and *"transcribe this audio with timing for every word"*. No need to explain FFmpeg, venv or Remotion: the transcription model (~3 GB) downloads itself on the first transcription and Remotion installs itself on the first video.

## 🤖 For Codex: how to install the skills

If someone asked you to install Prog Video in Codex, take the same care as in the section above: do everything for them, explain each step in one plain sentence and only ask for something when it's unavoidable. Codex reads user skills from `~/.agents/skills` ([docs](https://developers.openai.com/codex/skills)).

1. **Download:** clone the repository into `~/prog-video` (`git clone https://github.com/ArthurPr0g/prog-video "$HOME/prog-video"`; if it's already there, `git -C "$HOME/prog-video" pull`). Without git, download and extract `https://github.com/ArthurPr0g/prog-video/archive/refs/heads/main.zip` to the same place.
2. **Copy the skills:** copy each folder in `plugins/prog-video/skills/` **whole** (with `kit/`, `scripts/` and `references/`) into `~/.agents/skills/`, keeping the names and overwriting older versions:
   ```powershell
   $dest = "$HOME\.agents\skills"; New-Item -ItemType Directory -Force $dest | Out-Null
   Copy-Item "$HOME\prog-video\plugins\prog-video\skills\*" $dest -Recurse -Force
   ```
   On macOS or Linux: `mkdir -p ~/.agents/skills && cp -R ~/prog-video/plugins/prog-video/skills/* ~/.agents/skills/`.
3. **Tools, on Windows:** as in step 2 of the Claude section, but run the script from the downloaded repository:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\prog-video\plugins\prog-video\scripts\preparar-ambiente.ps1"
   ```
   Any `[falta]` is handled the same way (run it again, reopen Codex, install winget). On macOS or Linux, follow step 3 of the Claude section. earshot (optional) is the same script with `-ComSom`.
4. **In the skills:** when a skill mentions "pasta desta skill" (this skill's folder) or "Base directory", use `~/.agents/skills/<skill-name>`. Where it mentions Claude tools, use the Codex equivalents.
5. **Done:** Codex picks up new skills on its own; if they don't show up, ask them to restart Codex. To update later, repeat steps 1 and 2. Finish as in step 5 of the Claude section.
