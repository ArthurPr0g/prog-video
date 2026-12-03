"""Efeitos sonoros SINTETIZADOS (exemplo real: Reels de lançamento de app; gerados aqui, sem amostras de terceiros: licença própria).
Tudo é determinístico (sementes fixas). Cada função devolve (amostras estéreo float32, índice do PICO), para alinhar
o pico do som ao quadro do evento (não o início do arquivo), como pede a skill audio-para-video.
"""
import numpy as np
from scipy import signal

SR = 48000


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def est(m, pan=0.0):
    """mono -> estéreo com pan de potência constante (-1 esquerda, 1 direita)"""
    a = (pan + 1) * np.pi / 4
    return np.stack([m * np.cos(a), m * np.sin(a)], axis=1).astype(np.float32)


def ruido(n, semente, cor='rosa'):
    r = np.random.default_rng(semente).standard_normal(n)
    if cor == 'rosa':  # filtro de Paul Kellet (aprox. 1/f)
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
        a = [1, -2.494956002, 2.017265875, -0.522189400]
        r = signal.lfilter(b, a, r)
    return r / (np.abs(r).max() + 1e-9)


def passa_banda(x, f1, f2, ordem=2):
    sos = signal.butter(ordem, [max(20, f1), min(SR / 2 - 100, f2)], 'band', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def passa(x, fc, tipo='low', ordem=2):
    sos = signal.butter(ordem, min(SR / 2 - 100, max(20, fc)), tipo, fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def varredura_filtro(x, fcs, q=1.2):
    """filtro passa-banda variável (por blocos de 256 amostras, com estado), centro fcs[i] por amostra"""
    y = np.zeros_like(x)
    bloco = 256
    zi = None
    for i in range(0, len(x), bloco):
        fc = float(np.clip(fcs[min(i, len(fcs) - 1)], 60, SR / 2 - 2000))
        bw = fc / q
        b, a = signal.iirpeak(fc, fc / bw, fs=SR)
        if zi is None:
            zi = signal.lfilter_zi(b, a) * 0
        y[i:i + bloco], zi = signal.lfilter(b, a, x[i:i + bloco], zi=zi)
    return y


def env_ad(n, ataque, queda, curva=4.0):
    t = np.arange(n) / SR
    e = np.where(t < ataque, (t / max(ataque, 1e-6)), np.exp(-curva * (t - ataque) / max(queda, 1e-6)))
    return e


def fade(x, ini=0.004, fim=0.02):
    n = len(x)
    a, b = int(ini * SR), int(fim * SR)
    if a: x[:a] *= np.linspace(0, 1, a)[:, None] if x.ndim == 2 else np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)[:, None] if x.ndim == 2 else np.linspace(1, 0, b)
    return x


# ------------------------------------------------------------------ sons
def plink(f0=900, sobe=1.7, dur=0.16, semente=1, brilho=1.0):
    """gota d'água (bolha de Minnaert): seno com subida rápida de frequência + estalo curtinho"""
    t = t_(dur)
    f = f0 * (1 + (sobe - 1) * (1 - np.exp(-t / 0.025)))
    fase = 2 * np.pi * np.cumsum(f) / SR
    corpo = np.sin(fase) * np.exp(-t / 0.045)
    corpo += 0.25 * np.sin(2 * fase) * np.exp(-t / 0.02) * brilho
    estalo = passa_banda(ruido(len(t), semente, 'branco'), 2500, 9000) * np.exp(-t / 0.0025) * 0.35
    m = corpo + estalo
    m = fade(m, 0.0008, 0.03)
    return est(m), int(0.004 * SR)


def assobio_queda(dur=0.38, f1=2600, f2=1300):
    t = t_(dur)
    f = f1 * (f2 / f1) ** (t / dur)
    m = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dur) ** 2 * 0.35
    m += passa_banda(ruido(len(t), 4), 3000, 7000) * 0.05 * np.sin(np.pi * t / dur)
    return est(m), len(t) - 1


def sino_vidro(freqs=(1318.5, 1975.5), atraso=0.085, dur=1.4, semente=3):
    """toque de vidro (FM com parciais inarmônicos), uma nota por freq, escalonadas"""
    tot = np.zeros(int((dur + atraso * len(freqs)) * SR))
    for i, fc in enumerate(freqs):
        t = t_(dur)
        idx = 2.2 * np.exp(-t / 0.08)
        mod = np.sin(2 * np.pi * fc * 3.5 * t) * idx
        m = np.sin(2 * np.pi * fc * t + mod) * np.exp(-t / 0.42)
        m += 0.3 * np.sin(2 * np.pi * fc * 2.76 * t) * np.exp(-t / 0.12)
        m = fade(m, 0.001, 0.05)
        o = int(i * atraso * SR)
        tot[o:o + len(m)] += m * (0.8 if i == 0 else 1.0)
    return est(tot * 0.5), int(0.002 * SR)


def whoosh(dur=0.5, pico=0.33, f_ini=300, f_pico=2600, f_fim=900, semente=5, pan=(-0.7, 0.7), ar=1.0):
    """whoosh: ruído rosa por um passa-banda que varre e cresce até o pico (o pico cai no corte)"""
    t = t_(dur)
    n = len(t)
    u = t / dur
    p = pico / dur
    fc = np.where(u < p, f_ini * (f_pico / f_ini) ** (u / p), f_pico * (f_fim / f_pico) ** ((u - p) / (1 - p)))
    r = ruido(n, semente)
    m = varredura_filtro(r, fc, q=1.4) * 1.0 + varredura_filtro(ruido(n, semente + 1, 'branco'), fc * 2.2, q=2.5) * 0.25 * ar
    e = np.where(u < p, (u / p) ** 2.2, np.exp(-(u - p) / (1 - p) * 4.5))
    m = m * e
    m = m / (np.abs(m).max() + 1e-9)
    # pan que acompanha o movimento
    pans = pan[0] + (pan[1] - pan[0]) * u
    a = (pans + 1) * np.pi / 4
    s = np.stack([m * np.cos(a), m * np.sin(a)], axis=1).astype(np.float32)
    return fade(s, 0.01, 0.03), int(pico * SR)


def impacto(dur=1.2, f1=110, f2=42, forca=1.0, semente=8):
    """batida grave: queda de frequência + clique + corpo de ruído"""
    t = t_(dur)
    f = f2 + (f1 - f2) * np.exp(-t / 0.035)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.32 * forca + 0.1))
    clique = passa_banda(ruido(len(t), semente, 'branco'), 1500, 8000) * np.exp(-t / 0.004) * 0.5
    corpo = passa(ruido(len(t), semente + 1), 900) * np.exp(-t / 0.06) * 0.6
    m = np.tanh((sub * 1.3 + clique + corpo) * 1.2) * 0.9
    return est(fade(m, 0.0005, 0.08)), int(0.003 * SR)


def tick(f=3200, dur=0.045, semente=9, nivel=1.0):
    t = t_(dur)
    m = passa_banda(ruido(len(t), semente, 'branco'), f * 0.7, f * 2.2) * np.exp(-t / 0.004)
    m += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.006) * 0.4
    return est(fade(m * nivel, 0.0003, 0.01)), int(0.0008 * SR)


def clique(semente=10, grave=1.0):
    t = t_(0.09)
    alto = passa_banda(ruido(len(t), semente, 'branco'), 1800, 7000) * np.exp(-t / 0.003)
    baixo = np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.012) * 0.6 * grave
    return est(fade(alto + baixo, 0.0002, 0.02)), int(0.0006 * SR)


def pop(f=700, cai=0.55, dur=0.16, semente=11):
    t = t_(dur)
    fr = f * (cai + (1 - cai) * np.exp(-t / 0.018))
    m = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.05)
    m += passa_banda(ruido(len(t), semente, 'branco'), 2000, 7000) * np.exp(-t / 0.002) * 0.25
    return est(fade(m, 0.0005, 0.03)), int(0.002 * SR)


def papel(semente=12):
    """pop de papel: ruído curto filtrado com dois micro-estalos"""
    t = t_(0.18)
    m = passa_banda(ruido(len(t), semente), 800, 5000) * np.exp(-t / 0.03)
    m += passa_banda(ruido(len(t), semente + 1, 'branco'), 3000, 9000) * np.exp(-((t - 0.02) ** 2) / 0.00002) * 0.5
    p, _ = pop(520, 0.7, 0.12, semente + 2)
    m2 = m[:len(p)] * 0.6 + p[:, 0]
    return est(fade(m2, 0.0005, 0.03)), int(0.003 * SR)


def sino_timer(dur=1.4, semente=13):
    """sininho de timer tocando (trinado rápido)"""
    t = t_(dur)
    fc = 2350
    trem = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14 * t))
    m = (np.sin(2 * np.pi * fc * t + 1.4 * np.sin(2 * np.pi * fc * 2.4 * t)) * 0.6 + np.sin(2 * np.pi * fc * 1.5 * t) * 0.3) * (0.35 + 0.65 * trem)
    m *= np.minimum(1, t / 0.02) * np.exp(-t / 0.9)
    return est(fade(m * 0.5, 0.002, 0.1)), int(0.01 * SR)


def subida(dur=1.5, f1=200, f2=3000, semente=14):
    """riser: ruído que sobe de filtro e de volume + seno subindo"""
    t = t_(dur)
    u = t / dur
    fc = f1 * (f2 / f1) ** (u ** 1.4)
    m = varredura_filtro(ruido(len(t), semente), fc, q=1.0) * (u ** 2.2)
    m = m / (np.abs(m).max() + 1e-9)
    tom = np.sin(2 * np.pi * np.cumsum(220 * (4 ** u)) / SR) * (u ** 3) * 0.25
    s = np.stack([m + tom, np.roll(m, 37) + tom], axis=1)
    return fade(s.astype(np.float32), 0.05, 0.004), len(t) - 1


def succao(dur=0.5, semente=15):
    """som de 'sucção' invertido: um whoosh com cauda, ao contrário (cresce até o fim)"""
    s, _ = whoosh(dur, 0.12, 2400, 1400, 300, semente, (0.6, -0.6))
    s = s[::-1].copy()
    return fade(s, 0.01, 0.008), len(s) - 1


def bipe(f=880, dur=0.13):
    t = t_(dur)
    m = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)) * np.minimum(1, t / 0.006) * np.exp(-t / 0.07)
    return est(fade(m * 0.6, 0.001, 0.02)), int(0.006 * SR)


def zip_luz(dur=0.32, semente=16):
    t = t_(dur)
    f = 500 * (8 ** (t / dur))
    m = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dur) ** 1.5 * 0.5
    m += varredura_filtro(ruido(len(t), semente, 'branco'), f * 1.5, 3) * np.sin(np.pi * t / dur) * 0.4
    return est(fade(m, 0.003, 0.02), -0.2), int(dur * 0.62 * SR)


def acorde(freqs, dur=2.2, ataque=0.012, semente=17, brilho=1.0):
    """acorde de 'pronto': piano elétrico (FM) suave"""
    n = int(dur * SR)
    tot = np.zeros(n)
    t = t_(dur)
    for i, fc in enumerate(freqs):
        idx = 1.3 * brilho * np.exp(-t / 0.25)
        m = np.sin(2 * np.pi * fc * t + idx * np.sin(2 * np.pi * fc * t)) * np.exp(-t / (0.9 + 0.2 * i))
        tot += m * np.minimum(1, t / ataque)
    return est(fade(tot / len(freqs), 0.001, 0.15)), int(ataque * SR)


def deslizar(dur=0.5, f1=1400, f2=500):
    """deslizar descendente (volume abaixando), com tiques"""
    t = t_(dur)
    f = f1 * (f2 / f1) ** (t / dur)
    m = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.sin(np.pi * t / dur)
    for k in range(6):
        o = int(k * dur / 6 * SR)
        tk, _ = tick(2600 - k * 220, 0.03, 30 + k, 0.5)
        m[o:o + len(tk)] += tk[:len(m) - o, 0]
    return est(fade(m, 0.002, 0.02)), 0


def respingo(dur=0.9, semente=18):
    """água: corpo líquido curto (fim de tarefa, gota no botão)"""
    t = t_(dur)
    m = passa(ruido(len(t), semente), 2200) * np.exp(-t / 0.12) * 0.5
    for k in range(7):
        rng = np.random.default_rng(semente + k)
        p, _ = plink(rng.uniform(700, 1500), rng.uniform(1.3, 1.9), 0.12, semente + k, 0.6)
        o = int(rng.uniform(0, 0.35) * SR)
        m[o:o + len(p)] += p[:len(m) - o, 0] * rng.uniform(0.2, 0.5)
    return est(fade(m, 0.002, 0.08)), int(0.01 * SR)


def onda_agua(dur=1.2, semente=19):
    """varredura suave filtrada (cauda de água) da primeira onda"""
    t = t_(dur)
    u = t / dur
    fc = 500 * (3 ** np.sin(np.pi * u))
    m = varredura_filtro(ruido(len(t), semente), fc, q=0.9) * np.sin(np.pi * u) ** 1.5
    m = m / (np.abs(m).max() + 1e-9) * 0.6
    return est(fade(m, 0.02, 0.1)), int(0.15 * SR)


def drone(dur, f=55.0):
    t = t_(dur)
    m = (np.sin(2 * np.pi * f * t) * 0.6 + np.sin(2 * np.pi * f * 2 * t) * 0.25 + np.sin(2 * np.pi * f * 3.01 * t) * 0.08) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.35 * t))
    m *= np.minimum(1, t / 0.3)
    s = np.stack([m, m * 0.97], axis=1)
    return fade(s.astype(np.float32), 0.3, 0.4), 0


def ambiencia(dur, semente=20):
    """ar de fundo muito discreto (evita silêncio morto), ruído rosa abafado em estéreo"""
    n = int(dur * SR)
    l = passa(passa(ruido(n, semente), 1400), 90, 'high')
    r = passa(passa(ruido(n, semente + 1), 1400), 90, 'high')
    s = np.stack([l, r], axis=1) * 0.5
    return fade(s.astype(np.float32), 0.6, 0.6), 0


def pad(dur, freqs, semente=21):
    """cama tonal muito suave (só na versão sem trilha): acorde aberto, levemente desafinado, abafado e respirando"""
    t = t_(dur)
    m = np.zeros((len(t), 2))
    for i, f in enumerate(freqs):
        for k, det in enumerate((-0.0035, 0.0035)):
            fase = np.random.default_rng(semente + i * 2 + k).uniform(0, 2 * np.pi)
            onda = np.sin(2 * np.pi * f * (1 + det) * t + fase) + 0.3 * np.sin(2 * np.pi * 2 * f * (1 + det) * t + fase)
            m[:, k] += onda * (0.8 + 0.2 * np.sin(2 * np.pi * (0.07 + 0.03 * i) * t + i))
    m[:, 0] = passa(m[:, 0], 1500)
    m[:, 1] = passa(m[:, 1], 1500)
    m /= np.abs(m).max() + 1e-9
    return fade(m.astype(np.float32), 1.2, 1.5), 0
