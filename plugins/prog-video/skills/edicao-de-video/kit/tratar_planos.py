"""Fase 6/7 - trata cada plano de vídeo direto do original e gera intermediários 1080x1920 @30 fps.

Para cada plano do EDL: corte com folga de 0,5 s, (opcional) estabilização vidstab em 2 passes,
redução de ruído, correção de cor por capítulo, escala/recorte para 9:16 e áudio WAV separado.
Saída: media/working/planos/<id>.mp4 (sem áudio) + <id>.wav e um JSON com o deslocamento da folga.
Uso: python -I project/tratar_planos.py planning/edl.json [id ...]
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "media" / "originals" / "iphone"
OUT = ROOT / "media" / "working" / "planos"
FOLGA = 0.5

# Correção de cor por capítulo: leve, sem LUT, protegendo pele.
GRADES = {
    "neutro": "eq=contrast=1.03:saturation=1.04",
    # v2: curvas suaves = pretos com detalhe (sem chapar) e altas luzes que "rolam" em vez de estourar
    "estrada": "colorbalance=rm=0.025:bm=-0.03:rh=0.02:bh=-0.02,eq=contrast=1.05:saturation=1.06:gamma=0.98,"
               "curves=all='0/0.03 0.25/0.26 0.85/0.84 1/0.96'",
    "noite": "colorbalance=bs=0.035:rs=-0.01:rh=0.015,eq=contrast=1.04:brightness=0.015:gamma=1.06:saturation=0.95,"
             "curves=all='0/0.035 0.2/0.21 1/0.97'",
    "teatro": "eq=contrast=1.02:gamma=1.1:saturation=0.94,colorbalance=rm=0.015:bm=-0.01,"
              "curves=all='0/0.03 0.8/0.77 1/0.92'",
    "teatro_escuro": "eq=gamma=1.55:contrast=0.98:brightness=0.02:saturation=0.9,colorbalance=rm=0.02:bm=-0.02,"
                     "curves=all='0/0.03 1/0.97'",
    "interior_quente": "colorbalance=rm=0.03:gm=0.005:bm=-0.03,eq=contrast=1.06:saturation=1.05,curves=all='0/0.02 1/0.98'",
    "volta": "colorbalance=bs=0.02:bm=0.01,eq=contrast=1.04:saturation=0.85:gamma=1.0",
}
RUIDO = {1: "hqdn3d=3:2:5:4", 2: "nlmeans=s=3.5:p=7:r=15"}


def probe(src: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,avg_frame_rate:stream_side_data=rotation:format=duration", "-of", "json",
                        str(src)], capture_output=True, text=True)
    d = json.loads(r.stdout)
    s = d["streams"][0]
    n, dd = (s.get("avg_frame_rate", "30/1").split("/") + ["1"])[:2]
    fps_src = float(n) / float(dd) if float(dd) else 30.0
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0))
    w, h = s["width"], s["height"]
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"w": w, "h": h, "dur": float(d["format"]["duration"]), "fps": fps_src}


def tratar(p: dict) -> None:
    src = ORIG / p["arq"]
    info = probe(src)
    a = max(0.0, p["ini"] - FOLGA)
    b = min(info["dur"], p["fim"] + FOLGA)
    dst = OUT / f"{p['id']}.mp4"
    # 9:16: 4K vertical -> escala; 3:4 (Live Photo) -> recorte central
    cadeia = ["scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"]
    if p.get("ruido"):  # depois da escala: 4x mais rápido e o ruído já cai com a redução
        cadeia.append(RUIDO[p["ruido"]])
    # Câmera lenta suave ("lento" = fator de velocidade, ex. 0,7): se a fonte tem quadros suficientes
    # (60 fps) usa quadros reais; senão gera quadros intermediários por compensação de movimento.
    lento = p.get("lento")
    if lento:
        alvo_fps = 30 / lento
        if info["fps"] >= alvo_fps - 0.5:
            cadeia.append(f"setpts=PTS/{lento}")
        else:
            cadeia.append(f"minterpolate=fps={alvo_fps:.3f}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,"
                          f"setpts=PTS/{lento}")
    cadeia.append(GRADES[p.get("grade", "neutro")])
    cadeia.append("fps=30,format=yuv420p")
    rampa_arq = ROOT / "planning" / f"rampa_{p['id']}.json"
    if p.get("rampa") and rampa_arq.exists():
        # rampa de velocidade assada: trechos com velocidades diferentes, concatenados, e `framerate` mistura
        # quadros vizinhos na parte acelerada (borrão de movimento natural em vez de pular quadros)
        rampa = json.loads(rampa_arq.read_text(encoding="utf-8"))
        partes, rot = [], []
        for k, r in enumerate(rampa):
            partes.append(f"[0:v]trim=start={r['de']:.4f}:end={r['ate']:.4f},setpts=(PTS-STARTPTS)/{r['vel']}[r{k}]")
            rot.append(f"[r{k}]")
        fc = ";".join(partes) + ";" + "".join(rot) + f"concat=n={len(rampa)}:v=1:a=0,framerate=fps=30," \
             "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920[v]"
        tmp_r = OUT / f"_{p['id']}_rampa.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['ini']:.3f}", "-to", f"{b:.3f}", "-i", str(src),
                        "-filter_complex", fc, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "10",
                        str(tmp_r)], check=True)
        src, a, b = tmp_r, 0.0, probe(tmp_r)["dur"]
    if p.get("horizonte"):
        # tomadas da janela do carro: trava de horizonte (ver project/horizonte.py), não vidstab
        import horizonte  # noqa: PLC0415  (precisa de OpenCV: rodar no venv de análise)
        resto = ",".join(cadeia[1:])          # a escala já é feita na leitura
        r = horizonte.estabilizar(src, a, b, tuple(p["horizonte"]), resto, dst)
        print(f"   horizonte {p['id']}: tremor bruto {r['tremor_antes']:.2f} px/q, correção máx {r['correcao_max_px']:.0f} px")
    with tempfile.TemporaryDirectory() as td:
        if p.get("estab") and not p.get("horizonte"):
            trf = Path(td) / "t.trf"
            trf_f = str(trf).replace("\\", "/").replace(":", "\\:")
            forte = p["estab"] >= 35            # janela do carro / escada: trava horizonte com mais força
            det = "shakiness=10:accuracy=15:stepsize=4:mincontrast=0.2" if forte else "shakiness=6:accuracy=15"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(src),
                            "-vf", f"vidstabdetect={det}:result='{trf_f}'", "-f", "null", "-"], check=True)
            cadeia.insert(0, f"vidstabtransform=input='{trf_f}':smoothing={p['estab']}:optalgo=gauss:optzoom=1:"
                             f"zoomspeed=0.2:interpol=bicubic,unsharp=5:5:0.4:3:3:0")
        if not p.get("horizonte"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(src),
                            "-vf", ",".join(cadeia), "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                            "-g", "15", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            str(dst)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(src),
                    "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s24le", str(OUT / f"{p['id']}.wav")])
    (OUT / f"{p['id']}.json").write_text(json.dumps({"id": p["id"], "arq": p["arq"], "corte_ini": a,
                                                     "corte_fim": b, "folga_ini": p["ini"] - a,
                                                     "util": p["fim"] - p["ini"], "lento": lento or 1.0},
                                                    ensure_ascii=False),
                                         encoding="utf-8")
    print("ok", p["id"], p["arq"], flush=True)


def main() -> None:
    edl = json.loads((ROOT / sys.argv[1]).read_text(encoding="utf-8"))
    so = set(sys.argv[2:])
    OUT.mkdir(parents=True, exist_ok=True)
    for p in edl["planos"]:
        if p["tipo"] == "video" and (not so or p["id"] in so):
            tratar(p)


if __name__ == "__main__":
    main()
