"""Busca referências na biblioteca awesome-opus5-5-videos (703 vídeos feitos em código
com Claude Opus 5.5, cada um com o prompt do criador).

Uso:
  python buscar_referencias.py "lançamento produto" --categoria motion --tag gsap -n 8
  python buscar_referencias.py --slug heyiamnick-119558          # imprime o prompt inteiro
  python buscar_referencias.py --atualizar                         # git pull na biblioteca

Termos são procurados no prompt (inglês na maioria; use termos em inglês: "product launch",
"kinetic", "beat", "remotion"). Prompts completos vêm antes dos parciais; empate → mais longo
(prompts longos e detalhados são os que mais ensinam).

Onde fica a biblioteca: variável AWESOME_OPUS_VIDEOS, senão %LOCALAPPDATA%\\awesome-opus5-5-videos
(Windows) ou ~/.cache/awesome-opus5-5-videos (Mac/Linux). Se não existir, clona do GitHub.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/yihui-dev/awesome-opus5-5-videos.git"
CANDIDATAS = [
    os.environ.get("AWESOME_OPUS_VIDEOS"),
    os.path.join(os.environ["LOCALAPPDATA"], "awesome-opus5-5-videos") if os.environ.get("LOCALAPPDATA")
    else str(Path.home() / ".cache" / "awesome-opus5-5-videos"),
]


def achar_biblioteca() -> Path:
    for c in CANDIDATAS:
        if c and (Path(c) / "data" / "videos.json").exists():
            return Path(c)
    destino = Path(CANDIDATAS[-1])
    print(f"Biblioteca não encontrada; clonando em {destino} ...", file=sys.stderr)
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(destino)], check=True)
    return destino


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("termos", nargs="*", help="todas as palavras precisam aparecer no prompt")
    ap.add_argument("--categoria", choices=["motion", "3d", "explainer", "interactive"])
    ap.add_argument("--tag", action="append", default=[],
                    help="canvas, svg, threejs, shader, gsap, css, audio, particles...")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--slug", help="mostra o prompt completo desse item")
    ap.add_argument("--atualizar", action="store_true")
    a = ap.parse_args()

    base = achar_biblioteca()
    if a.atualizar:
        subprocess.run(["git", "-C", str(base), "pull", "--ff-only"], check=True)
        return

    videos = json.loads((base / "data" / "videos.json").read_text(encoding="utf-8"))

    if a.slug:
        v = next((x for x in videos if x["slug"] == a.slug), None)
        if not v:
            sys.exit(f"slug não encontrado: {a.slug}")
        print(f"# {v['slug']}  ({v['category']}, {', '.join(v.get('tech_tags') or [])})")
        print(f"autor: {v['author']}  post: {v['post_url']}")
        if v.get("skillry_url"):
            print(f"ver o vídeo: {v['skillry_url']}")
        print("PROMPT PARCIAL (o criador não publicou tudo)" if v.get("prompt_partial") else "")
        print(v.get("prompt") or "")
        return

    termos = [t.lower() for t in a.termos]
    achados = []
    for v in videos:
        p = (v.get("prompt") or "").lower()
        if a.categoria and v.get("category") != a.categoria:
            continue
        if any(t not in (v.get("tech_tags") or []) for t in a.tag):
            continue
        if any(t not in p for t in termos):
            continue
        achados.append(v)
    achados.sort(key=lambda v: (bool(v.get("prompt_partial")), -len(v.get("prompt") or "")))

    print(f"{len(achados)} resultado(s) em {base}\n")
    for v in achados[: a.n]:
        p = " ".join((v.get("prompt") or "").split())
        parcial = " [parcial]" if v.get("prompt_partial") else ""
        print(f"- {v['slug']}  ({v['category']}; {', '.join(v.get('tech_tags') or []) or '-'};"
              f" {len(p)} car.){parcial}")
        print(f"  {p[:220]}...")
        if v.get("skillry_url"):
            print(f"  vídeo: {v['skillry_url']}")
    if achados:
        print("\nPrompt inteiro: --slug <slug>")


if __name__ == "__main__":
    main()
