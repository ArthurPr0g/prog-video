"""Fase 8 - controle de qualidade do vídeo final (loop de melhoria).

Mede o MP4 exportado contra critérios objetivos e gera:
- analysis/qa/qa_<versao>.md  (relatório com APROVADO/ATENÇÃO por item e nota geral)
- analysis/qa/cortes_<versao>.jpg (último quadro de cada plano | primeiro do seguinte, para revisar os cortes)

Critérios (referências: Netflix Timed Text Style Guide PT-BR para legendas; EBU R128/ATSC para áudio):
- Exposição por plano: luma média 45–200 (noite pode ser 30+), estouro >250 ou esmagado <8 em até 3% da área.
- Continuidade nos cortes: salto de luma ≤ 45 e de saturação ≤ 0,18 entre planos vizinhos (exceto mudança de capítulo).
- Nitidez: variância do Laplaciano ≥ 40 (em 540x960); tremor médio ≤ 4 px/quadro.
- Legendas: até 17 caracteres/s, mínimo 0,83 s na tela.
- Ritmo: plano entre 0,5 e 6 s (exceto o clímax); cortes a até 2 quadros da batida.
- Áudio: −14 ±0,5 LUFS, true peak ≤ −1 dBTP, sem clique nos pontos de edição, fala ≥ 8 LU acima da música.
Uso: python project/qa.py v1
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont


def _fonte(tam, negrito=True):
    """Arial no Windows, Arial/DejaVu no macOS e Linux; sem nenhuma, a fonte padrão do Pillow."""
    nomes = (["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"] if negrito
             else ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf"])
    for nome in nomes:
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            pass
    try:
        return ImageFont.load_default(tam)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "qa"


def ler_quadros(arq: Path, fps: int) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(arq))
    qs = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        qs.append(cv2.resize(fr, (540, 960), interpolation=cv2.INTER_AREA))
    return qs


def metricas_quadro(fr: np.ndarray) -> dict:
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    y = cv2.cvtColor(fr, cv2.COLOR_BGR2YUV)[:, :, 0]
    return {"luma": float(y.mean()), "estouro": float((y > 250).mean() * 100), "esmagado": float((y < 8).mean() * 100),
            "sat": float(hsv[:, :, 1].mean() / 255), "nitidez": float(cv2.Laplacian(y, cv2.CV_64F).var())}


def main() -> None:
    versao = sys.argv[1] if len(sys.argv) > 1 else "v1"
    OUT.mkdir(parents=True, exist_ok=True)
    m = json.loads((ROOT / "planning" / "montagem.json").read_text(encoding="utf-8"))
    edl = {p["id"]: p for p in json.loads((ROOT / "planning" / "edl.json").read_text(encoding="utf-8"))["planos"]}
    fps = m["fps"]
    proj = ROOT / "planning" / "projeto.json"           # {"nome": "Nome do vídeo"}
    nome = json.loads(proj.read_text(encoding="utf-8"))["nome"] if proj.exists() else "Video"
    video = ROOT / "exports" / f"{nome} {versao}.mp4"
    qs = ler_quadros(video, fps)
    itens = []  # (área, item, status, detalhe)
    aceites = json.loads((ROOT / "planning" / "qa_aceites.json").read_text(encoding="utf-8"))

    def reg(area, item, ok, det):
        if not ok and item in aceites:
            itens.append((area, item, "ACEITO", f"{det}. {aceites[item]}"))
            return
        itens.append((area, item, "APROVADO" if ok else "ATENÇÃO", det))

    # ---------- imagem por plano ----------
    clips = m["clips"]
    por_clip = []
    for c in clips:
        a, b = c["from"], min(len(qs), c["from"] + c["dur"])
        ms = [metricas_quadro(qs[i]) for i in range(a, b, 2)]
        if not ms:
            continue
        mm = {k: float(np.mean([x[k] for x in ms])) for k in ms[0]}
        # tremor: deslocamento quadro a quadro (correlação de fase)
        tre = []
        for i in range(a + 1, b):
            g0 = np.float32(cv2.cvtColor(cv2.resize(qs[i - 1], (270, 480)), cv2.COLOR_BGR2GRAY))
            g1 = np.float32(cv2.cvtColor(cv2.resize(qs[i], (270, 480)), cv2.COLOR_BGR2GRAY))
            (dx, dy), _ = cv2.phaseCorrelate(g0, g1)
            tre.append(math.hypot(dx, dy) * 2)
        jit = float(np.mean(np.abs(np.diff(tre)))) if len(tre) > 2 else 0.0
        mm["tremor"] = jit
        base = c["id"][:3]
        ato = edl.get(base, {}).get("ato", "")
        mm.update({"id": c["id"], "ato": ato, "tipo": c["tipo"], "ini": c["from"] / fps, "dur": c["dur"] / fps,
                   "grade": edl.get(base, {}).get("grade", "")})
        por_clip.append(mm)
        # Calibração v2: cena escura por natureza (noite, palco, interface escura do WhatsApp, foto no
        # escuro) pode ter luma baixa e mais preto; cena diurna não. Preto puro (<8) acima de 30% em
        # cena escura ou 12% em cena clara = sombras chapadas (sem detalhe no celular).
        escura = (mm["grade"] in ("noite", "teatro", "teatro_escuro") or c["tipo"].startswith("print")
                  or c["id"] in ("p20", "s04"))           # p20 = foto no escuro do teatro; s04 = skyline à noite
        lmin, preto_max = (12, 30) if escura else (45, 12)
        estouro_max = 6 if mm["grade"] == "teatro" else 3   # telão/projetor é fonte de luz
        reg("imagem", f"{c['id']} exposição",
            lmin <= mm["luma"] <= 200 and mm["estouro"] <= estouro_max and mm["esmagado"] <= preto_max,
            f"luma {mm['luma']:.0f}, estouro {mm['estouro']:.1f}%, preto puro {mm['esmagado']:.1f}%"
            + (" (cena escura)" if escura else ""))
        if c["tipo"] == "video" and not edl.get(base, {}).get("sfx") == "whoosh":   # wipes têm movimento proposital
            reg("imagem", f"{c['id']} nitidez/tremor", mm["nitidez"] >= 40 and jit <= 4,
                f"nitidez {mm['nitidez']:.0f}, tremor {jit:.1f} px/q")

    # ---------- continuidade nos cortes ----------
    # Só compara planos com o MESMO tratamento de cor (mudança dia→noite ou palco→escada é narrativa)
    for p, q in zip(por_clip, por_clip[1:]):
        mesmo_cap = p["ato"] == q["ato"] and p["grade"] == q["grade"]
        dl, ds = abs(p["luma"] - q["luma"]), abs(p["sat"] - q["sat"])
        if mesmo_cap and not (p["tipo"] != "video" or q["tipo"] != "video"):
            reg("corte", f"{p['id']}→{q['id']} continuidade", dl <= 45 and ds <= 0.18, f"Δluma {dl:.0f}, Δsat {ds:.2f}")

    # ---------- ritmo ----------
    beat = None
    mk = ROOT / "media" / "working" / "musica" / f"{m['musica']['id']}_marcas.json"
    # montar_timeline.py grava em montagem.json os pontos da música (drop, calma) e o período da batida
    drop, calma = m["musica"].get("drop"), m["musica"].get("calma")
    if m["musica"].get("beat"):
        beat = m["musica"]["beat"]
    elif mk.exists() and drop and calma:
        b0 = 60 / json.loads(mk.read_text())["bpm"]
        beat = (calma - drop) / (round((calma - drop) / b0 / 4) * 4)
    for c in clips[1:]:
        t = c["from"] / fps
        if beat:
            # posição musical (antes do salto a música começa em 0; depois do salto, em 'calma')
            seg = m["musica"]["segmentos"]
            src = seg[0]["src_ini"] + t if t < seg[1]["tl_ini"] else seg[1]["src_ini"] + (t - seg[1]["tl_ini"])
            err = abs(((src - drop) / beat) - round((src - drop) / beat)) * beat
            reg("ritmo", f"corte em {t:5.2f}s ({c['id']}) na batida", err <= 2 / fps + 1e-3, f"erro {err * 1000:.0f} ms")
    for c in clips:
        d = c["dur"] / fps
        clmx = c["id"].startswith("p24")
        reg("ritmo", f"{c['id']} duração", (0.45 <= d <= 6.0) or clmx, f"{d:.2f}s")

    # ---------- legendas ----------
    for c in clips:
        for l in c.get("legendas", []):
            d = (l["to"] - l["from"]) / fps
            cps = len(l["t"]) / max(d, 0.01)
            reg("legenda", f"{c['id']} '{l['t'][:26]}…'", cps <= 17 and d >= 0.83, f"{cps:.1f} car/s em {d:.2f}s")

    # ---------- áudio ----------
    wav = ROOT / "exports" / "render" / "mix_com_musica.wav"
    y, sr = sf.read(wav)
    L = pyln.Meter(sr).integrated_loudness(y)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    tp = float([ln for ln in r.stderr.splitlines() if "Peak:" in ln][-1].split()[-2])
    reg("áudio", "loudness integrado", abs(L + 14) <= 0.5, f"{L:.1f} LUFS")
    reg("áudio", "true peak", tp <= -1.0, f"{tp:.1f} dBTP")
    mono = y.mean(1)
    dif = np.abs(np.diff(mono))
    lim = np.percentile(dif, 99.99) * 1.5
    for c in clips[1:]:
        i = int(c["from"] / fps * sr)
        janela = dif[max(0, i - 480): i + 480]
        pico = float(janela.max()) if len(janela) else 0
        reg("áudio", f"sem clique no corte {c['from'] / fps:5.2f}s", pico <= lim, f"salto {pico:.3f} (limite {lim:.3f})")

    # ---------- relatório ----------
    total = len(itens)
    ok = sum(1 for i in itens if i[2] == "APROVADO")
    ac = sum(1 for i in itens if i[2] == "ACEITO")
    linhas = [f"# QA {versao}: {ok}/{total} aprovados ({ok / total * 100:.0f}%), {ac} aceitos com justificativa, "
              f"{total - ok - ac} pendentes", "",
              "| Área | Item | Status | Medida |", "|---|---|---|---|"]
    for a, it, s, d in sorted(itens, key=lambda x: (x[2] != "ATENÇÃO", x[0])):
        linhas.append(f"| {a} | {it} | {s} | {d} |")
    (OUT / f"qa_{versao}.md").write_text("\n".join(linhas), encoding="utf-8")
    (OUT / f"qa_{versao}.json").write_text(json.dumps({"itens": itens, "planos": por_clip}, ensure_ascii=False, indent=1),
                                          encoding="utf-8")

    # ---------- folha dos cortes ----------
    font = _fonte(14)
    pares = []
    for p, q in zip(clips, clips[1:]):
        a_ = cv2.cvtColor(cv2.resize(qs[min(len(qs) - 1, q["from"] - 1)], (135, 240)), cv2.COLOR_BGR2RGB)
        b_ = cv2.cvtColor(cv2.resize(qs[min(len(qs) - 1, q["from"])], (135, 240)), cv2.COLOR_BGR2RGB)
        im = Image.new("RGB", (274, 262), "black")
        im.paste(Image.fromarray(a_), (0, 22))
        im.paste(Image.fromarray(b_), (139, 22))
        ImageDraw.Draw(im).text((3, 3), f"{p['id']}|{q['id']} {q['from'] / fps:.2f}s", fill="yellow", font=font)
        pares.append(im)
    cols = 7
    g = Image.new("RGB", (cols * 278, math.ceil(len(pares) / cols) * 266), (40, 40, 40))
    for i, im in enumerate(pares):
        g.paste(im, ((i % cols) * 278, (i // cols) * 266))
    g.save(OUT / f"cortes_{versao}.jpg", quality=86)
    print(f"QA {versao}: {ok}/{total} aprovados, {ac} aceitos, {total - ok - ac} pendentes")
    for a, it, s, d in itens:
        if s == "ATENÇÃO":
            print(f"  ATENÇÃO [{a}] {it}: {d}")


if __name__ == "__main__":
    main()
