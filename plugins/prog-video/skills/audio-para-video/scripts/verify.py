# Confere a trilha de efeitos: loudness, true peak e se cada efeito cai no quadro do evento.
# Exemplo real (Reels de lançamento de app): troque a lista de eventos pela do seu vídeo.
import numpy as np, soundfile as sf, sys, pyloudnorm as pyln
from scipy.signal import butter, sosfilt
x, sr = sf.read(sys.argv[1], always_2d=True)

def energy_attack(sig, t):
    p = (sig ** 2).mean(1); k = int(sr * 0.008)
    a, b = int((t - 0.10) * sr), int((t + 0.10) * sr)
    r = np.sqrt(np.convolve(p[a - k:b + k], np.ones(k) / k, "same"))[k:-k]
    h = int(sr * 0.002); w = r[::h]
    d = w[3:] - w[:-3]
    return t - 0.10 + (int(np.argmax(d)) + 3) * 0.002

# celular: alto-falante pequeno não reproduz grave (~<200 Hz) nem muito agudo
phone = sosfilt(butter(4, [200, 10000], btype="band", fs=sr, output="sos"), x, axis=0)
meter = pyln.Meter(sr, block_size=0.1)
# quadros de todos os eventos visuais (inclusive os que não estão na lista), para a janela
# de medição de um evento nunca invadir o seguinte
BOUND = sorted([48, 52, 56, 88, 101, 119, 137, 140, 249, 285, 318, 351, 384, 420, 446, 465, 508, 517,
                749, 759, 782, 786, 791, 835, 839, 846])
def mom(sig, t):   # loudness (ponderação K, blocos de 100 ms) máxima no começo do evento
    best = -99
    nxt = min([b / 30 for b in BOUND if b / 30 > t + 0.01] + [t + 1])
    last = max(t - 0.02, min(t + 0.10, nxt - 0.13))
    for s in np.arange(t - 0.02, last + 1e-6, 0.01):
        seg = sig[int(s * sr):int((s + 0.12) * sr)]
        best = max(best, meter.integrated_loudness(seg))
    return best
results = []

ev = [("DIA DO", 48, "T"), ("DE TI", 56, "T"), ("IMPACTO título", 88, "A"), ("TECNOLOGIA.", 101, "T"),
      ("ERROR 404", 249, "B"), ("card SUPORTE", 285, "C"), ("card DESENVOLV.", 318, "C"),
      ("card PROJETOS", 351, "C"), ("card PRODUÇÃO", 384, "C"), ("congela", 420, "B"),
      ("ponto laranja", 446, "C"), ("ARTHUR PROG", 465, "A"), ("card Programação", 508, "U"),
      ("FALHOU", 749, "U"), ("FUNCIONOU", 759, "U"), ("FELIZ DIA DO", 782, "T"),
      ("CLÍMAX DE TI!", 791, "S"), ("aperta CTRL", 835, "U"), ("aperta ALT", 839, "U"), ("PARABÉNS!", 846, "B")]
print(f"{'evento':17s} {'imagem':>7s} {'desvio':>7s}  {'ok?':4s} {'LUFS cheio':>10s} {'LUFS celular':>12s}")
bad = 0
for name, f, cls in ev:
    t = f / 30
    # sincronia medida acima de 200 Hz: o ouvido julga o "tempo" pelos ataques médios/agudos;
    # o sub (50 Hz) leva um ciclo inteiro para crescer e não define o instante da batida
    d = (energy_attack(phone, t) - t) * 1000
    ok = -15 <= d <= 45
    bad += not ok
    lf, lp = mom(x, t), mom(phone, t)
    results.append(dict(nome=name, quadro=f, classe=cls, desvio=d, cheio=lf, celular=lp))
    print(f"{name:17s} {t:7.3f} {d:+6.0f}ms  {'OK' if ok else 'FORA':4s} {lf:10.1f} {lp:12.1f}   [{cls}]")
if len(sys.argv) > 2:
    import json; json.dump(results, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
print("fora da janela ATSC (-15/+45 ms):", bad)
end = int(899 / 30 * sr)
print("depois do corte (29,967 s): pico =", round(20 * np.log10(np.abs(x[end + 10:]).max() + 1e-12), 1), "dBFS")
print("classes: S=clímax A=impacto grande B=batida forte C=card/transição T=título U=interface")
