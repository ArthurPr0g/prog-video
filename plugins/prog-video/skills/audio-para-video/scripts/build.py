# Monta a trilha de efeitos sincronizada com o vídeo (30 fps).
# Exemplo real (Reels de lançamento de app, 40 s): adapte os quadros e as notas ao seu vídeo.
import json, os, sys, random, csv
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt
from pedalboard import (Pedalboard, HighpassFilter, LowpassFilter, PeakFilter, HighShelfFilter,
                        LowShelfFilter, Compressor, Reverb, Limiter, Gain, Distortion)

SR = 44100
DUR = 30.0
CUT = 899 / 30          # corte seco (quadro preto)
F = lambda n: n / 30    # quadro -> segundos
BAND = butter(4, [200, 10000], btype="band", fs=SR, output="sos")
WAV = "mixkit/wav"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
info = {x["id"]: x for x in json.load(open("mixkit/catalog.json", encoding="utf-8"))}
rng = random.Random(19102026)

_cache = {}
def load(i):
    if i not in _cache:
        x, sr = sf.read(f"{WAV}/{i}.wav", always_2d=True, dtype="float32")
        if x.shape[1] == 1: x = np.repeat(x, 2, 1)
        x = x[:, :2] / (np.abs(x).max() + 1e-9)   # pico 0 dBFS; ganho do cue = pico alvo
        _cache[i] = x
    return _cache[i]

def env(x):
    m = np.abs(x).max(1); k = int(SR * 0.004)
    return np.convolve(m, np.ones(k) / k, "same")

def attack(e, search=0.6, seg=None):
    """Ataque percebido: instante em que a energia (RMS 8 ms) chega a -6 dB do seu máximo
    nos primeiros 600 ms do som (aproximação clássica do 'perceptual attack time')."""
    src = e if seg is None else seg
    if src.ndim > 1:
        # ataque medido na faixa média (200 Hz–10 kHz), onde o ouvido julga o tempo;
        # sons quase só graves (ex.: sub) usam a faixa toda
        mid = sosfilt(BAND, src, axis=0)
        if (mid ** 2).sum() > 0.1 * (src ** 2).sum():
            src = mid
    p = src ** 2 if src.ndim == 1 else (src ** 2).mean(1)
    k = int(0.008 * SR)
    r = np.sqrt(np.convolve(p, np.ones(k) / k, "same"))
    r = r[:int(search * SR)] if len(r) > int(search * SR) else r
    return int(np.argmax(r >= 0.5 * r.max()))

def onsets(i, thr_db=-30, min_gap=0.06, maxlen=0.14):
    """Fatia gravações de digitação/cliques em toques individuais."""
    x = load(i); e = env(x); thr = e.max() * 10 ** (thr_db / 20)
    out, last = [], -1e9
    above = e > thr
    idx = np.flatnonzero(above[1:] & ~above[:-1]) + 1
    for s in idx:
        if (s - last) / SR < min_gap: continue
        a = max(0, s - int(0.004 * SR)); b = min(len(x), a + int(maxlen * SR))
        seg = x[a:b]
        if np.abs(seg).max() > 0.15: out.append((i, a / SR, (b - a) / SR))
        last = s
    return out

buses = {k: np.zeros((int(SR * DUR), 2), np.float32) for k in
         ["teclado", "interface", "whoosh", "impacto", "sub", "glitch", "ambiencia"]}
log = []
placed = []
TRIMS = json.load(open("trims.json")) if os.path.exists("trims.json") else {}
HITS = {1485, 1472, 898, 1022, 1031, 563, 1704}   # sons com batida: alinhar pelo ataque
DEFAULTS = {563: dict(length=0.5, fo=0.25)}   # "Drum deep impact": só a batida, sem a cauda longa

def cue(t, i, gain, bus, align="onset", offset=0.0, length=None, fi=0.0, fo=0.0,
        pitch=0.0, pan=0.0, note="", anchor=None, gap=0.0):
    """gap: para subidas/whooshes antes de batidas grandes. O topo da subida cai 'gap' segundos
    ANTES do evento e o som é cortado logo depois, deixando um respiro para a batida explodir."""
    if align == "peak" and (bus == "impacto" or i in HITS):
        align = "hit"
    if i == 2303:
        bus = "sub"   # sub grave em canal próprio, sem saturação
    gain += TRIMS.get(str(round(t * 30)), 0.0)   # ajuste automático do loop de balanceamento
    d = DEFAULTS.get(i, {})
    if length is None: length = d.get("length")
    if not fo: fo = d.get("fo", 0.0)
    x = load(i)
    a = int(offset * SR)
    seg = x[a:] if length is None else x[a:a + int(length * SR)]
    seg = seg.copy()
    if pitch:  # varispeed (como fita): muda tom e duração juntos, soa natural em efeitos
        r = 2 ** (pitch / 12); n = int(len(seg) / r)
        pos = np.arange(n) * r
        seg = np.stack([np.interp(pos, np.arange(len(seg)), seg[:, c]) for c in (0, 1)], 1).astype(np.float32)
    n = len(seg)
    if fi: k = min(n, int(fi * SR)); seg[:k] *= np.linspace(0, 1, k)[:, None]
    k = min(n, int((fo or 0.004) * SR)); seg[n - k:] *= np.linspace(1, 0, k)[:, None] ** 2
    e = env(seg)
    if align == "onset":
        thr = e.max() * 10 ** (-40 / 20); anc = int(np.argmax(e > thr))
    elif align == "peak":      # subidas/whooshes: o ponto mais alto cai no evento
        anc = int(np.argmax(e))
    elif align == "hit":       # batidas: o ATAQUE (subida mais forte de energia) cai no evento
        anc = attack(None, seg=seg)
    else:
        anc = 0
    if anchor is not None:   # ponto de batida informado à mão (segundos no arquivo original)
        anc = int((anchor - offset) * SR / (2 ** (pitch / 12)))
    if gap:
        end = min(len(seg), anc + int(0.012 * SR))
        seg = seg[:end].copy(); k = min(end, int(0.03 * SR))
        seg[end - k:] *= np.linspace(1, 0, k)[:, None] ** 2
        n = len(seg); e = env(seg)
        t = t - gap
    seg *= 10 ** (gain / 20)
    if pan:
        seg[:, 0] *= np.cos((pan + 1) * np.pi / 4) * 1.414
        seg[:, 1] *= np.sin((pan + 1) * np.pi / 4) * 1.414
    start = int(round(t * SR)) - anc
    placed.append((start, seg, note, bus, i))
    s0, s1 = max(0, start), min(len(buses[bus]), start + n)
    if s1 > s0:
        buses[bus][s0:s1] += seg[s0 - start:s1 - start]
    # medição independente: onde o ataque deste som caiu de fato na linha do tempo
    real = (start + (anc if anchor is not None else attack(None, seg=seg))) / SR if align == "hit" \
        else (start + int(np.argmax(e))) / SR
    if align == "onset":
        thr = e.max() * 10 ** (-40 / 20); real = (start + int(np.argmax(e > thr))) / SR
    log.append(dict(t=round(t, 3), quadro=round(t * 30), efeito=i, nome=info[str(i)]["title"],
                    trilha=bus, ganho_db=gain, alinhamento=align, tom=pitch, offset=offset,
                    duracao=round(n / SR, 3), desvio_ms=round((real - t) * 1000), evento=note))

# ---------- banco de toques de teclado (variação = som natural) ----------
keys = onsets(2537) + onsets(2531) + onsets(1392)
rng.shuffle(keys)
ki = 0
def key(t, gain=-14, note="", pitch=0.0, bus="teclado"):
    global ki
    i, off, ln = keys[ki % len(keys)]; ki += 1
    cue(t, i, gain + rng.uniform(-2, 1.5), bus, align="onset", offset=off, length=ln, fo=0.03,
        pitch=pitch + rng.uniform(-0.6, 0.6), pan=rng.uniform(-0.15, 0.15), note=note)

clicks = onsets(2997, thr_db=-24, maxlen=0.09)

def typing(frames, gain=-15, note="digitação", pitch=0.0, bus="teclado"):
    """Um toque a cada letra, pulando quadros colados (<2 quadros) para soar como digitação real."""
    last = -99
    for k, f in enumerate(frames):
        if f - last >= 2 or k == len(frames) - 1:
            key(F(f), gain, note, pitch, bus); last = f

# =================== 0–3 s: BOOT + TÍTULO ===================
cue(0.0, 2602, -20, "ambiencia", fo=1.2, length=1.6, note="sistema ligando")
typing([4, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], -15, "digita 'iniciando sistema'")
cue(F(24), 2529, -16, "interface", length=0.55, fo=0.15, note="barra 'carregando módulos'")
cue(F(28), 2520, -17, "interface", note="100% carregado")
cue(F(34), 3122, -21, "glitch", offset=0.45, length=0.47, fi=0.02, fo=0.08, note="texto embaralhando (19 DE OUTUBRO)")
cue(F(48), 1485, -13, "whoosh", align="peak", note="DIA DO")
cue(F(48), 563,-17, "impacto", align="peak", note="DIA DO (grave)")
cue(F(52), 1485, -12, "whoosh", align="peak", pitch=2, note="PROFISSIONAL")
cue(F(52), 563,-16, "impacto", align="peak", pitch=1, note="PROFISSIONAL (grave)")
cue(F(56), 3174, -8, "impacto", align="peak", fo=0.4, length=1.0, note="DE TI (batida)")
cue(F(88), 792, -11, "whoosh", align="peak", gap=0.05, note="câmera avançando (subida + respiro)")
cue(F(88), 2908, -9, "whoosh", align="hit", anchor=0.915, fi=0.4, gap=0.05, note="ar entrando no título (+ respiro)")
cue(F(88), 3174, -6, "impacto", align="hit", fo=0.5, length=1.2, note="IMPACTO título: estalo")
cue(F(88), 563, -8, "impacto", align="hit", note="IMPACTO título: corpo")
cue(F(88), 1704, -15, "impacto", align="hit", pitch=-1, fo=0.8, length=1.4, note="IMPACTO título: explosão")
cue(F(88), 2303, -10, "impacto", align="hit", fo=0.8, length=1.6, note="IMPACTO título: sub")

# =================== 3–8 s: MAIS QUE CÓDIGO ===================
cue(F(101), 1472, -13, "whoosh", align="peak", note="TECNOLOGIA.")
cue(F(101), 563,-17, "impacto", align="peak", note="TECNOLOGIA. (grave)")
cue(F(119), 1472, -13, "whoosh", align="peak", pitch=2, note="CRIATIVIDADE.")
cue(F(119), 563,-17, "impacto", align="peak", pitch=1, note="CRIATIVIDADE. (grave)")
cue(F(137), 1472, -12, "whoosh", align="peak", pitch=4, note="SOLUÇÃO DE")
cue(F(140), 3174, -12, "impacto", align="peak", fo=0.3, length=0.8, note="PROBLEMAS.")
cue(F(162), 3114, -12, "whoosh", align="peak", note="transição de saída")
cue(F(170), 3005, -17, "interface", note="'Não é só sobre computadores.'")
cue(F(187), 3005, -17, "interface", pitch=2, note="'É sobre transformar ideias...'")
cue(F(191), 3083, -22, "interface", fo=0.6, length=1.4, note="brilho em 'realidade'")

# =================== 8–14 s: ERRO CRÍTICO ===================
cue(F(240), 2947, -9, "glitch", length=0.26, fo=0.08, note="tela apaga (música desliga) — morre antes do erro")
cue(F(249), 898, -11, "interface", align="hit", anchor=0.095, note="ERROR 404 aparece")
cue(F(249), 2951, -12, "glitch", note="ERROR 404 (glitch)")
cue(F(249), 2303, -14, "impacto", align="peak", fo=0.5, length=1.0, note="ERROR 404 (sub)")
c = clicks[0]; cue(F(267), c[0], -11, "interface", offset=c[1], length=c[2], note="clique no OK")
cue(F(269), 2964, -14, "interface", length=0.5, fo=0.15, note="OK falha / alertas começam")
for k, f in enumerate([270, 272, 273, 274, 275, 276, 277, 279, 281, 283]):
    cue(F(f), 2357 if k % 2 else 2356, -27 + k * 0.4, "interface", pitch=k * 0.7,
        pan=rng.uniform(-0.35, 0.05), note="alerta empilhando")
for k, f in enumerate([278, 284, 290, 297]):
    cue(F(f), 2519, -24, "interface", pitch=k, pan=0.3,
        note=["3 novos chamados", "Reunião em 5 minutos", "CPU em 98%", "Backup pendente"][k])
for k, (f, nm) in enumerate([(285, "SUPORTE"), (318, "DESENVOLVIMENTO"), (351, "PROJETOS"), (384, "PRODUÇÃO")]):
    cue(F(f), 1485, -9 + k * 0.5, "whoosh", align="peak", pitch=k, note=f"card {nm}")
    cue(F(f), 563,-13 + k * 0.5, "impacto", align="peak", pitch=k * 0.5, note=f"card {nm} (grave)")
    cue(F(f), 3120, -19, "interface", note=f"card {nm} (slide)")
cue(F(304), 1031, -16, "glitch", align="peak", note="ERROR 404 treme")
cue(F(326), 1110, -15, "interface", note="'✗ erro: falha ao iniciar'")
cue(F(330), 2568, -19, "interface", note="'$ rodar --local'")
cue(F(334), 2867, -15, "interface", note="'✓ tudo funcionando'")
cue(F(358), 2529, -20, "interface", length=0.5, fo=0.15, note="barra 'ajuste_rapidinho'")
cue(F(420), 790, -12, "ambiencia", align="peak", fi=0.8, gap=0.05, note="tensão subindo até congelar (+ respiro)")
for k, f in enumerate([392, 397, 401, 404, 407, 410, 412, 414, 416, 418]):
    c = clicks[k % len(clicks)]
    cue(F(f), c[0], -24 + k * 0.7, "interface", offset=c[1], length=c[2], pan=rng.uniform(-0.5, 0.5),
        note="cursores em pânico")

# =================== 14–20 s: VIRADA / ARTHUR PROG ===================
cue(F(420), 2951, -6, "glitch", note="TUDO CONGELA")
cue(F(420), 1022, -8, "glitch", align="peak", note="congela (estalo)")
cue(F(420), 2303, -9, "impacto", align="peak", fo=0.3, length=0.45, note="congela (sub)")
cue(F(441), 1465, -9, "whoosh", align="peak", fi=0.3, fo=0.1, note="tudo encolhe em um ponto")
cue(F(446), 774, -8, "impacto", align="peak", fo=0.5, length=0.65, note="ponto laranja pulsa")
cue(F(447), 2352, -18, "ambiencia", offset=0.8, fo=0.2, length=0.6, note="partículas formando a esfera")
cue(F(465), 792, -10, "whoosh", align="peak", gap=0.05, note="subida para ARTHUR PROG (+ respiro)")
cue(F(465), 3174, -5, "impacto", align="hit", pitch=-2, fo=0.5, length=1.2, note="ARTHUR PROG: estalo")
cue(F(465), 1704, -10, "impacto", align="hit", pitch=-2, fo=0.7, length=1.1, note="ARTHUR PROG: explosão")
cue(F(465), 2913, -5, "impacto", align="hit", fo=0.8, length=1.4, note="ARTHUR PROG: corpo")
cue(F(465), 2303, -10, "impacto", align="hit", fo=0.6, length=1.0, note="ARTHUR PROG: sub")
cue(F(466), 3122, -22, "glitch", offset=0.45, length=0.42, fi=0.02, fo=0.08, note="nome se revelando")
cue(F(485), 166, -19, "whoosh", align="peak", note="'Formado em TI. Movido por tecnologia.'")
for k, (f, nm) in enumerate([(508, "Programação"), (517, "Sites"), (527, "IA"), (537, "Design")]):
    cue(F(f), 3124, -15, "interface", pitch=k * 2, note=f"card {nm}")
cue(F(592), 2632, -18, "whoosh", align="peak", note="tela some")

# =================== 20–26 s: MENSAGEM ===================
cue(F(600), 2618, -17, "interface", note="moldura abre")
for k, (f, w) in enumerate([(612, "Ser"), (615, "de"), (618, "TI"), (620, "é"), (623, "enxergar"),
                            (626, "soluções"), (628, "onde"), (631, "muita"), (634, "gente"),
                            (637, "só"), (639, "vê"), (642, "problemas.")]):
    cue(F(f), 1125, -24 + (2 if w in ("soluções", "problemas.") else 0), "teclado",
        pitch=rng.uniform(-1, 1), note=f"palavra '{w}'")
cue(F(626), 3083, -19, "interface", fo=0.6, length=1.4, note="brilho em 'soluções'")
typing([713, 714, 715, 717, 718, 719, 720, 723, 724, 727, 728, 729, 730, 731, 732], -15, "digita 'E continuar tentando'")
typing([734, 735, 736, 738, 739, 742, 743, 745, 746, 747, 748], -15, "digita 'até funcionar.'")
cue(F(749), 946, -17, "interface", length=0.25, fo=0.06, note="FALHOU (2 pulsos, termina antes do FUNCIONOU)")
cue(F(759), 2865, -15, "interface", note="FUNCIONOU")

# =================== 26–30 s: CLÍMAX ===================
cue(F(777), 2632, -16, "whoosh", align="peak", note="tela escurece")
cue(F(782), 1485, -13, "whoosh", align="peak", note="FELIZ DIA DO")
cue(F(782), 563,-15, "impacto", align="peak", note="FELIZ DIA DO (grave)")
cue(F(786), 1485, -12, "whoosh", align="peak", pitch=2, note="PROFISSIONAL")
cue(F(786), 563,-14, "impacto", align="peak", pitch=1, note="PROFISSIONAL (grave)")
cue(F(791), 792, -10, "whoosh", align="peak", gap=0.05, note="subida para DE TI! (+ respiro)")
cue(F(791), 3174, -3, "impacto", align="hit", pitch=-3, fo=0.5, length=1.2, note="CLÍMAX DE TI!: estalo")
cue(F(791), 1704, -6, "impacto", align="hit", fo=0.8, length=1.3, note="CLÍMAX DE TI!: explosão (corpo audível no celular)")
cue(F(791), 2909, -5, "impacto", align="hit", fo=1.0, length=1.6, note="CLÍMAX DE TI!: corpo grave")
cue(F(791), 2913, -8, "impacto", align="hit", fo=0.7, length=1.2, note="CLÍMAX DE TI!: camada extra")
cue(F(791), 2303, -9, "impacto", align="hit", fo=0.6, length=1.1, note="CLÍMAX DE TI!: sub")
cue(F(792), 2633, -15, "interface", fo=0.6, note="brilho comemorativo")
cue(F(799), 166, -20, "whoosh", align="peak", note="'Parabéns a todos os profissionais'")
for f in [806, 807, 808, 809, 810, 811, 814, 815, 816, 817]:
    key(F(f), -19, "ARTHUR PROG decodificando", pitch=5, bus="glitch")
cue(F(820), 3005, -20, "interface", note="tecla CTRL aparece")
cue(F(824), 3005, -20, "interface", pitch=1, note="tecla ALT aparece")
cue(F(829), 3005, -19, "interface", pitch=2, note="tecla PARABÉNS! aparece")
cue(F(835), 2542, -7, "teclado", note="aperta CTRL")
cue(F(835), 563, -15, "impacto", align="hit", pitch=5, length=0.25, fo=0.15, note="aperta CTRL (corpo)")
cue(F(839), 2542, -7, "teclado", pitch=1, note="aperta ALT")
cue(F(839), 563, -15, "impacto", align="hit", pitch=6, length=0.25, fo=0.15, note="aperta ALT (corpo)")
cue(F(846), 2542, -6, "teclado", pitch=2, note="aperta PARABÉNS!")
cue(F(846), 2303, -11, "impacto", align="peak", fo=0.6, length=1.2, note="PARABÉNS! (sub)")
cue(F(846), 2946, -15, "glitch", offset=0.3, length=0.5, fo=0.15, note="título treme")
cue(F(846), 3218, -16, "interface", note="PARABÉNS! confirmado")
typing([855, 856, 858, 860, 862, 863, 864, 865, 866, 867, 868, 869, 871, 872, 873, 874, 875, 876, 877],
       -16, "digita 'STATUS: IDEIAS EM EXECUÇÃO'")

if os.environ.get("DIAG"):
    # para cada evento: quem domina a subida de energia na janela ±120 ms
    for f in map(int, os.environ["DIAG"].split(",")):
        t = f / 30; a, b = int((t - 0.12) * SR), int((t + 0.12) * SR)
        print(f"--- quadro {f} ({t:.3f}s)")
        for start, seg, note, bus, i in placed:
            if start + len(seg) < a or start > b: continue
            w = np.zeros((b - a, 2), np.float32)
            s0, s1 = max(a, start), min(b, start + len(seg))
            w[s0 - a:s1 - a] = seg[s0 - start:s1 - start]
            from scipy.signal import butter, sosfilt
            w = sosfilt(butter(4, [200, 10000], btype="band", fs=SR, output="sos"), w, axis=0)
            p = (w ** 2).mean(1); k = int(0.008 * SR)
            r = np.sqrt(np.convolve(p, np.ones(k) / k, "same"))[::int(0.002 * SR)]
            d = r[3:] - r[:-3]; j = int(np.argmax(d))
            print(f"  {note:38s} {i:5d} {bus:9s} subida máx {d[j]:.4f} em {(a / SR + (j + 3) * 0.002 - t) * 1000:+5.0f} ms")
    sys.exit()

# =================== processamento de estúdio ===================
fx = {
    "teclado":  Pedalboard([HighpassFilter(150), PeakFilter(3500, 2.0, 1.0), Compressor(-20, 3, 2, 80),
                            Reverb(room_size=0.12, damping=0.6, wet_level=0.06, dry_level=1.0, width=0.6)]),
    "interface": Pedalboard([HighpassFilter(180), HighShelfFilter(9000, 1.5),
                             Reverb(room_size=0.25, damping=0.5, wet_level=0.08, dry_level=1.0)]),
    "whoosh":   Pedalboard([HighpassFilter(70), Compressor(-16, 2.5, 8, 120)]),
    "impacto":  Pedalboard([HighpassFilter(40), Compressor(-14, 3, 12, 180)]),
    "sub":      Pedalboard([HighpassFilter(28), LowpassFilter(140), Compressor(-12, 2, 20, 200)]),
    "glitch":   Pedalboard([HighpassFilter(120), PeakFilter(2500, -1.5, 1.0)]),
    "ambiencia": Pedalboard([HighpassFilter(60), LowpassFilter(14000)]),
}
stems = {k: fx[k](v.T.copy(), SR).T for k, v in buses.items()}
# saturação paralela no grave dos impactos: gera harmônicos (120 Hz–3 kHz) para o
# impacto ser ouvido também em alto-falante de celular, que não reproduz abaixo de ~150 Hz
sat = Pedalboard([LowpassFilter(250), Distortion(22), HighpassFilter(140), LowpassFilter(3000), Gain(-10)])
stems["impacto"] = stems["impacto"] + sat(stems["impacto"].T.copy(), SR).T
mix = sum(stems.values())
master = Pedalboard([HighpassFilter(25), Compressor(-12, 2, 15, 150)])
mix = master(mix.T.copy(), SR).T

def cut(x):
    a = int(CUT * SR); k = int(0.004 * SR)
    x[a - k:a] *= np.linspace(1, 0, k)[:, None]; x[a:] = 0
    return x

def to48(x):  # padrão de vídeo: 48 kHz
    return resample_poly(x, 160, 147, axis=0).astype(np.float32)

def tp(x):  # pico real (true peak) com 4x oversampling
    return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-9)

meter = pyln.Meter(SR)
ceiling, max_gr = -1.0, 1.5
raw = mix
lufs = meter.integrated_loudness(raw)
# ganho fixo: o limiter só pode "segurar" no máximo 1,5 dB no pico mais alto (o clímax)
g = (-3.0 + max_gr) - tp(raw)
y = Pedalboard([Gain(g), Limiter(-3.0, 80)])(raw.T.copy(), SR).T
post = 10 ** ((ceiling - 0.3 - tp(y)) / 20)   # teto final em -1 dBTP (com margem do resample)
mix = cut(y * post)
lufs2 = meter.integrated_loudness(mix)
gr = max_gr

m48 = to48(mix)
sf.write(f"{OUT}/efeitos-novos.wav", m48, 48000, subtype="PCM_24")
os.makedirs(f"{OUT}/stems", exist_ok=True)
for k, v in stems.items():
    v = cut(v * 10 ** (g / 20) * post)
    v = v / max(1.0, np.abs(v).max() / 0.89)   # stem sem clipar (o limiter só existe no master)
    sf.write(f"{OUT}/stems/{k}.wav", to48(v), 48000, subtype="PCM_24")
with open(f"{OUT}/mapa-de-efeitos.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(log[0].keys()), delimiter=";")
    w.writeheader(); [w.writerow(r) for r in sorted(log, key=lambda r: r["t"])]
json.dump(log, open(f"{OUT}/cues.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"cues={len(log)}  LUFS antes={lufs:.1f}  ganho={g:+.1f} dB  LUFS final={lufs2:.1f}  "
      f"true peak={tp(m48):.2f} dBTP  limiter segurou ~{gr:.1f} dB")
