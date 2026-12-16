"""Escolha do modelo de ML que segue para a transferência, o XAI e a incerteza (notebooks 13 a 15).

Regra: o modelo é escolhido só pela validação dentro do treino (um slot inteiro de fora por vez), sem olhar
os conjuntos de teste. É a mesma regra de Tunkiel et al. (2021, seção 3.5): qualquer seleção de modelo usa
apenas os dados disponíveis para treino. Os MAE dos testes aparecem na figura só para conferência.

Entradas: dados/pred_*.csv.gz (predições fora da amostra dos notebooks 08, 09, 11, 11b e 12) e
results/tabelas/busca_hiperparametros_mae.csv (notebook 09b).
Saídas: results/tabelas/escolha_modelo_validacao.csv e escolha_modelo_por_slot.csv. A figura
(fig_selection.png) é feita por D1/docs/figuras_d1.py.
Uso, dentro de D1/notebooks: python 12b_escolha_do_modelo.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

D1 = Path(__file__).resolve().parent.parent
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
k = ["wellbore", "prof"]
d = (pd.read_csv(DADOS / "pred_by.csv.gz")
     .merge(pd.read_csv(DADOS / "pred_ml.csv.gz"), on=k)
     .merge(pd.read_csv(DADOS / "pred_dl.csv.gz"), on=k)
     .merge(pd.read_csv(DADOS / "pred_hibrido.csv.gz"), on=k)
     .merge(pd.read_csv(DADOS / "pred_cnn.csv.gz"), on=k))
d = d[~d.rop_controlada.astype(bool)]
tr = d[d.papel_d1 == "treino"]

M = ["BY_fase", "Ridge", "KNN", "RF", "XGB", "MLP", "LSTM", "CNN", "H_Ridge", "H_RF", "H_XGB"]
linhas = []
for m in M:
    linhas.append({"modelo": m,
                   "validacao": (tr[m + "_oof"] - tr.ROP).abs().mean(),
                   "teste_comum": (d[d.papel_d1 == "teste_comum"][m] - d[d.papel_d1 == "teste_comum"].ROP).abs().mean(),
                   "novo_regime": (d[d.papel_d1 == "novo_regime"][m] - d[d.papel_d1 == "novo_regime"].ROP).abs().mean()})
b = pd.read_csv(TAB / "busca_hiperparametros_mae.csv").set_index("conjunto")
for m in ["RF_ajustado", "XGB_ajustado"]:
    linhas.append({"modelo": m, "validacao": b.loc["treino", m], "teste_comum": b.loc["teste_comum", m],
                   "novo_regime": b.loc["novo_regime", m]})
r = pd.DataFrame(linhas).set_index("modelo")
cand = r.drop("BY_fase").sort_values("validacao")
escolhido = cand.index[0]
hib = cand.loc[[m for m in cand.index if m.startswith("H_")]].index[0]
r["escolha"] = ""
r.loc[escolhido, "escolha"] = "ML escolhido"
r.loc[hib, "escolha"] = "híbrido escolhido"
r.loc["BY_fase", "escolha"] = "referência física"
r.round(2).sort_values("validacao").to_csv(TAB / "escolha_modelo_validacao.csv")

# MAE por slot de validação e intervalo bootstrap (reamostrando os 6 slots)
ps = pd.DataFrame({m: (tr[m + "_oof"] - tr.ROP).abs().groupby(tr.slot).mean() for m in M})
ps.round(2).to_csv(TAB / "escolha_modelo_por_slot.csv")
rng = np.random.default_rng(0)
slots = tr.slot.unique(); g = {s: tr[tr.slot == s] for s in slots}
def boot(a, c, n=2000):
    v = []
    for _ in range(n):
        x = pd.concat([g[s] for s in rng.choice(slots, len(slots))])
        v.append((x[a + "_oof"] - x.ROP).abs().mean() - (x[c + "_oof"] - x.ROP).abs().mean())
    return np.percentile(v, [2.5, 97.5])
for a, c in [("XGB", "RF"), ("XGB", "BY_fase"), ("H_XGB", "H_Ridge")]:
    lo, hi = boot(a, c)
    print(f"{a} - {c} na validação: IC95% {lo:+.2f} a {hi:+.2f} m/h")
print("escolhido:", escolhido, "| híbrido escolhido:", hib)
print(r.round(2).sort_values("validacao"))

# as figuras (em inglês) ficam em D1/docs/figuras_d1.py, que lê a tabela escolha_modelo_validacao.csv
