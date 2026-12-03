"""Fase 6 - monta a linha do tempo final, com cortes alinhados às batidas da música.

Entrada: planning/edl.json, media/working/planos/<id>.json (folgas, gravadas por tratar_planos.py),
         media/working/musica/<id>_marcas.json (gravado por musica_marcas.py)
Saída:   planning/montagem.json (lido pelo Remotion, por mixar.py e por qa.py)
Uso:     python -I project/montar_timeline.py [id_musica]
         (sem id, usa edl.json -> musica.id)

Formato do planning/edl.json (campos opcionais entre colchetes):
{
  "fps": 30, "largura": 1080, "altura": 1920,
  "musica": {"id": "327", "titulo": "Nome da faixa", "drop": 33.97, ["calma": 69.02], ["inicio": 0.0], ["fade_out": 1.4]},
  ["sfx": [{"tipo": "pop", "t": 1.2}]],             # efeitos em tempo absoluto do vídeo
  "planos": [
    {"id": "p01", "tipo": "video" | "foto" | "print" | "fecho",
     "arq": "IMG_0001.MOV",                          # arquivo em media/originals (qualquer subpasta)
     "ini": 0.2, "fim": 1.8,                         # trecho útil, em segundos do arquivo original (vídeo)
     ["dur": 1.2] | ["batidas": 4] | ["compassos": 1],  # duração desejada; dur é encaixada na batida mais próxima
     ["termina_no_drop": true],                      # o corte depois deste plano cai exatamente no DROP
     ["salto_calma": true],                          # a música salta para "calma" no começo deste plano
     ["min_dur": 2.6],                               # duração mínima (plano com fala)
     ["ancora": "ini" | "fim" | "centro_fala" | "fala_fim"],
     ["legenda": [{"t": "texto falado", "ini": 0.0, "fim": 2.1}]],   # tempos do arquivo original
     ["rotulo": "20.10 · 10:22 · Cidade"], ["rotulo_de": 1.5],        # rótulo e quando ele aparece (s)
     ["audio": "ambiente" | "dialogo" | "mudo"], ["audio_lead": 0.8],
     ["rate": 1.0],
     ["sfx": "whoosh", "sfx_t": 15.36],              # efeito no instante sfx_t do arquivo original
     ["pops": [6, 22, 44]], ["pop_forte": 66],       # print: quadros (relativos ao plano) das bolhas
     ["rampa": [{"de": 0, "ate": 3, "vel": 1.0}, {"de": 3, "ate": 8, "vel": 1.5}]],  # rampa assada
     ["kb": "in" | "out" | "up"], ["horizontal": true], ["escura": true],           # foto
     ["print": {"largura": 1242, "faixas": [[0, 150], [150, 322]], "minha": 1, "kicker": "19.10 · 18:43"}],
     ["texto": "✓ 21/10"], ["subtitulo": "Que venham os próximos."]}                 # fecho
  ]
}

Regras de ritmo:
- Antes do DROP: os planos até o marcado com termina_no_drop são escalados juntos para que esse corte
  caia exatamente no DROP; os cortes do meio vão para a batida mais próxima. O primeiro e o último
  plano desse trecho mantêm a duração pedida (gancho e frase-tema).
- Depois do DROP: cada plano dura N batidas/compassos (ou dur encaixada na batida).
- salto_calma: a música salta para a parte calma, que começa num compasso.
"""
import json
import sys
from bisect import bisect_left
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = ROOT / "media" / "working"
ORIG = ROOT / "media" / "originals"


def mais_proximo(lista: list[float], t: float) -> float:
    i = bisect_left(lista, t)
    cand = [lista[j] for j in (i - 1, i) if 0 <= j < len(lista)]
    return min(cand, key=lambda x: abs(x - t)) if cand else t


def achar_original(arq: str) -> Path:
    achados = list(ORIG.rglob(arq))
    if not achados:
        raise SystemExit(f"não achei {arq} em {ORIG}")
    return achados[0]


def preparar_stills(planos: list[dict]) -> None:
    """Fotos e prints vão para media/working/stills, já de pé (orientação do EXIF aplicada)."""
    from PIL import Image, ImageOps  # noqa: PLC0415

    dst = W / "stills"
    dst.mkdir(parents=True, exist_ok=True)
    for p in planos:
        if p["tipo"] in ("foto", "print", "fecho") and p.get("arq"):
            alvo = dst / p["arq"]
            if alvo.exists():
                continue
            im = ImageOps.exif_transpose(Image.open(achar_original(p["arq"])))
            if alvo.suffix.lower() in (".jpg", ".jpeg"):
                im.convert("RGB").save(alvo, quality=94)
            else:
                im.save(alvo)


def main() -> None:
    edl_arq = json.loads((ROOT / "planning" / "edl.json").read_text(encoding="utf-8"))
    fps = edl_arq.get("fps", 30)
    larg, alt = edl_arq.get("largura", 1080), edl_arq.get("altura", 1920)
    mus = edl_arq["musica"]
    mid = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].strip() else str(mus["id"])
    planos = edl_arq["planos"]
    edl = {p["id"]: p for p in planos}

    def f(t: float) -> int:
        return int(round(t * fps))

    marcas = json.loads((W / "musica" / f"{mid}_marcas.json").read_text(encoding="utf-8"))
    drop = float(mus["drop"])
    calma = mus.get("calma")
    m0 = float(mus.get("inicio", 0.0))          # onde a música começa (s do arquivo da música)

    # Grade regular ancorada no DROP: o detector de batidas falha em introduções esparsas, mas o
    # andamento é fixo. Com "calma", o período sai da distância DROP→calma (número inteiro de compassos).
    beat = 60 / marcas["bpm"]
    if calma:
        n_bat = max(4, round((calma - drop) / beat / 4) * 4)
        beat = (calma - drop) / n_bat
    batidas = [drop + k * beat - m0 for k in range(-400, 600) if drop + k * beat - m0 >= 0]
    compassos = [drop + k * 4 * beat - m0 for k in range(-100, 150) if drop + k * 4 * beat - m0 >= 0]
    DROP = drop - m0                            # posição do DROP na linha do tempo do vídeo

    folgas = {j.stem: json.loads(j.read_text(encoding="utf-8")) for j in (W / "planos").glob("*.json")}
    preparar_stills(planos)

    def nominal(p: dict) -> float:
        if "batidas" in p:
            return p["batidas"] * beat
        if "compassos" in p:
            return p["compassos"] * 4 * beat
        if "rampa" in p:
            return sum((r["ate"] - r["de"]) / r["vel"] for r in p["rampa"])
        if "dur" in p:
            return float(p["dur"])
        if "ini" in p and "fim" in p:
            return (p["fim"] - p["ini"]) / p.get("rate", 1.0)
        return 2 * 4 * beat

    clips: list[dict] = []
    sfx: list[dict] = list(edl_arq.get("sfx", []))

    def add(p: dict, t0: float, t1: float) -> None:
        pid = p["id"]
        rate = p.get("rate", 1.0)
        c = {"id": pid, "tipo": p["tipo"], "from": f(t0), "dur": f(t1) - f(t0), "rotulo": p.get("rotulo"),
             "audio": p.get("audio", "ambiente"), "sfx": p.get("sfx")}
        if p.get("rotulo_de") is not None:
            c["rotuloDe"] = f(p["rotulo_de"])
        if p["tipo"] == "video":
            fo = folgas.get(pid)
            if fo is None:
                raise SystemExit(f"falta media/working/planos/{pid}.json: rode tratar_planos.py antes")
            if p.get("rampa"):
                # rampa assada no próprio arquivo (tratar_planos.py lê planning/rampa_<id>.json)
                (ROOT / "planning" / f"rampa_{pid}.json").write_text(json.dumps(p["rampa"], indent=1), encoding="utf-8")
                c.update({"src": f"planos/{pid}.mp4", "wav": f"planos/{pid}.wav", "startFrom": 0, "srcIn": 0.0,
                          "rate": 1.0, "legendas": [], "srcCorteIni": fo["corte_ini"], "lento": 1.0})
                c["audio"] = p.get("audio", "mudo")   # passos não acompanhariam a rampa
                clips.append(c)
                return
            L = fo.get("lento", 1.0)              # câmera lenta: o intermediário é 1/L mais longo
            def arq_t(t_orig: float) -> float:    # tempo do original -> tempo no intermediário
                return (t_orig - fo["corte_ini"]) / L
            dur = t1 - t0
            ancora = p.get("ancora") or ("centro_fala" if p.get("legenda") else "ini")
            if ancora == "ini":
                src_in = arq_t(p["ini"])
            elif ancora == "fim":                 # o plano TERMINA num quadro exato
                src_in = arq_t(p["fim"]) - dur * rate
            else:
                l0 = arq_t(p["legenda"][0]["ini"])
                l1 = arq_t(p["legenda"][-1]["fim"])
                src_in = l1 + 0.03 - dur if ancora == "fala_fim" else l0 - (dur - (l1 - l0)) / 2
            maximo = (fo["corte_fim"] - fo["corte_ini"]) / L - dur * rate
            if maximo < 0:
                print(f"AVISO {pid}: o plano pede {dur:.2f}s, mas o material tratado tem "
                      f"{(fo['corte_fim'] - fo['corte_ini']) / L / rate:.2f}s (aumente ini/fim ou reduza a duração)")
            src_in = max(0.0, min(src_in, maximo))
            c.update({"src": f"planos/{pid}.mp4", "wav": f"planos/{pid}.wav", "startFrom": f(src_in),
                      "srcIn": round(src_in, 3), "rate": rate})
            ls = p.get("legenda", [])
            c["legendas"] = []
            for n, l in enumerate(ls):
                a_ = max(0, f(arq_t(l["ini"]) - src_in))
                b_ = f(arq_t(l["fim"]) - src_in) + 6                       # 0,2 s de leitura após a fala
                if n + 1 < len(ls):                                       # nunca sobrepor a parte seguinte
                    b_ = min(b_, f(arq_t(ls[n + 1]["ini"]) - src_in))
                c["legendas"].append({"t": l["t"], "from": a_, "to": min(c["dur"], b_)})
            c["srcCorteIni"] = fo["corte_ini"]
            c["lento"] = L
            c["audioLead"] = p.get("audio_lead", 0.0)   # J-cut: a fala entra antes da imagem
            if p.get("sfx") and p.get("sfx_t") is not None:
                t_tl = t0 + (arq_t(p["sfx_t"]) - src_in)
                sfx.append({"tipo": p["sfx"], "t": round(t_tl, 3)})
        else:
            if p.get("arq"):
                c["src"] = f"stills/{p['arq']}"
            for k in ("kb", "horizontal", "escura", "print", "texto", "subtitulo"):
                if k in p:
                    c[k] = p[k]
            if p["tipo"] == "foto":
                c.setdefault("kb", "in")
            for q in p.get("pops", []):
                sfx.append({"tipo": "pop", "t": round(t0 + q / fps, 3)})
            if p.get("pop_forte") is not None:
                sfx.append({"tipo": "pop_forte", "t": round(t0 + p["pop_forte"] / fps, 3)})
            if p.get("sfx") and p.get("sfx_t") is not None:
                sfx.append({"tipo": p["sfx"], "t": round(t0 + p["sfx_t"], 3)})
        clips.append(c)

    # ---------- antes do DROP ----------
    idx_drop = next((i for i, p in enumerate(planos) if p.get("termina_no_drop")), None)
    t = 0.0
    inicio_depois = 0
    if idx_drop is not None:
        pre = planos[: idx_drop + 1]
        if len(pre) == 1:
            cortes = [0.0, DROP]
        else:
            primeiro, ultimo = nominal(pre[0]), nominal(pre[-1])
            ini_meio, fim_meio = primeiro, DROP - ultimo
            meio = pre[1:-1]
            soma = sum(nominal(p) for p in meio) or 1.0
            escala = (fim_meio - ini_meio) / soma
            cortes = [0.0, mais_proximo(batidas, ini_meio)]
            acc = ini_meio
            for p in meio[:-1]:
                acc += nominal(p) * escala
                cortes.append(mais_proximo(batidas, acc))
            if meio:
                cortes.append(mais_proximo(batidas, fim_meio))
            cortes.append(DROP)
            for i, p in enumerate(pre):           # durações mínimas para as falas
                if p.get("min_dur") and cortes[i + 1] - cortes[i] < p["min_dur"]:
                    cortes[i + 1] = cortes[i] + p["min_dur"]
            cortes[-1] = DROP
        for i, p in enumerate(pre):
            add(p, cortes[i], cortes[i + 1])
        t = DROP
        inicio_depois = idx_drop + 1

    # ---------- depois do DROP (ou o vídeo inteiro, se não houver DROP marcado) ----------
    salto_video = None
    depois = planos[inicio_depois:]
    for i, p in enumerate(depois):
        if p.get("salto_calma") and calma:
            salto_video = t                      # o plano anterior já terminou num compasso (abaixo)
        if "batidas" in p or "compassos" in p or "rampa" in p:
            t1 = t + nominal(p)
            if "rampa" not in p:
                t1 = mais_proximo(batidas, t1)
        else:
            t1 = mais_proximo(batidas, t + nominal(p)) if not p.get("livre") else t + nominal(p)
        if p.get("min_dur"):
            t1 = max(t1, t + p["min_dur"])
        proximo = depois[i + 1] if i + 1 < len(depois) else None
        if proximo and proximo.get("salto_calma") and calma:
            t1 = mais_proximo(compassos, t1)     # a música salta para a parte calma num compasso
        if t1 <= t:
            t1 = t + beat
        add(p, t, t1)
        t = t1
    total = t

    segmentos = [{"tl_ini": 0.0, "tl_fim": salto_video or total, "src_ini": round(m0, 4)}]
    if salto_video:
        segmentos.append({"tl_ini": salto_video, "tl_fim": total, "src_ini": calma})
    out = {"fps": fps, "largura": larg, "altura": alt, "durFrames": f(total), "musica": {
        "id": mid, "titulo": mus.get("titulo", mid), "arquivo": mus.get("arquivo", f"musica/candidatas/{mid}.mp3"),
        "drop": drop, "calma": calma, "beat": round(beat, 6),   # usados pelo qa.py
        "segmentos": segmentos, "fade_out": mus.get("fade_out", 1.4)},
        "clips": clips, "sfx": sorted(sfx, key=lambda e: e["t"])}
    (ROOT / "planning" / "montagem.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    salto = f", salto da música em {salto_video:.2f}s" if salto_video else ""
    print(f"total {total:.2f}s ({f(total)} quadros), {len(clips)} clips{salto}")
    for c in clips:
        print(f"  {c['id']:7} {c['from']/fps:6.2f}s  {c['dur']/fps:5.2f}s  rate {c.get('rate', '')}")


if __name__ == "__main__":
    main()
