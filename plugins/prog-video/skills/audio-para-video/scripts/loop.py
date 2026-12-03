# Loop de melhoria: monta -> mede -> corrige o volume de cada momento até a hierarquia bater.
import json, subprocess, sys, os
TARGET = {"S": 0.0, "A": -1.5, "B": -3.0, "C": -4.5, "T": -4.5, "U": -6.0}  # dB relativos ao clímax
TOL = 1.0
trims = json.load(open("trims.json")) if os.path.exists("trims.json") else {}
for it in range(1, 11):
    json.dump(trims, open("trims.json", "w"), indent=0)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    b = subprocess.run([sys.executable, "build.py", "out"], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    if b.returncode: print(b.stderr); sys.exit(1)
    subprocess.run([sys.executable, "verify.py", "out/efeitos-novos.wav", "out/medidas.json"],
                   capture_output=True, text=True, encoding="utf-8", env=env, check=True)
    R = json.load(open("out/medidas.json", encoding="utf-8"))
    score = {r["quadro"]: (r["cheio"] + r["celular"]) / 2 for r in R}
    ref = next(score[r["quadro"]] for r in R if r["classe"] == "S")
    worst, sync_bad = 0.0, 0
    for r in R:
        err = (score[r["quadro"]] - ref) - TARGET[r["classe"]]
        r["erro"] = err
        sync_bad += not (-15 <= r["desvio"] <= 45)
        if r["classe"] != "S":
            worst = max(worst, abs(err))
            k = str(r["quadro"])
            trims[k] = max(-10.0, min(6.0, trims.get(k, 0.0) - 0.8 * err))
    print(f"rodada {it}: pior erro de hierarquia = {worst:.1f} dB | fora da sincronia = {sync_bad} | "
          f"{b.stdout.strip().splitlines()[-1]}")
    if worst <= TOL:
        json.dump(trims, open("trims.json", "w"), indent=0)
        break
print()
for r in R:
    print(f"  {r['nome']:17s} [{r['classe']}] desvio {r['desvio']:+4.0f} ms | cheio {r['cheio']:6.1f} | "
          f"celular {r['celular']:6.1f} | erro {r['erro']:+5.1f} dB | ajuste {trims.get(str(r['quadro']), 0):+5.1f}")
