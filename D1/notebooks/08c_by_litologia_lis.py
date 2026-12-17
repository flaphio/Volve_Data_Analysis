"""08c Sensibilidade do Bourgoyne-Young à litologia do mud log (LIS), só nos trechos que têm o dado.

Entrada: dados/litologia_lis_volve.csv (05f, canal LITH dos MUD_LOG_1.LIS, um valor por metro, códigos NPD),
dados/pred_by.csv.gz e dados/base_d1.csv.gz.
1) Pareamento por intervalo: cada bin de 0,5 m recebe o código LITH do registro mais próximo a até 0,5 m
   (o LIS tem passo de 1 m; o pareamento por MD exata só alcança metade dos bins).
2) Classe litológica = centena do código NPD (3xx arenitos, 6xx argilitos e folhelhos etc.). A codificação NPD foi conferida no F-14
   e nos outros sete poços (MUD_LOG_1_INF_1.PDF, página 2; ver 05g_validar_litologia_npd.py).
3) No subconjunto com LITH, compara B-Y por fase com B-Y por fase + intercepto por classe litológica,
   com um slot de fora por vez no treino e treino inteiro para o teste comum. A campanha 2013-14 não tem LIS.
Saídas: dados/litologia_lis_bins.csv.gz, results/tabelas/litologia_lis_cobertura.csv e by_litologia_lis.csv.
Uso, dentro de D1/notebooks: python 08c_by_litologia_lis.py
"""
from pathlib import Path
import re
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

D1 = Path(__file__).resolve().parents[1]
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
chave = lambda n: re.sub(r"[\s-]+", "", str(n).strip().upper().removeprefix("NO ").removesuffix(" - MAIN WELLBORE"))

bd = pd.read_csv(DADOS / "pred_by.csv.gz")
bd = bd.merge(pd.read_csv(DADOS / "base_d1.csv.gz", usecols=["wellbore", "prof", "bit_in"]), on=["wellbore", "prof"], how="left")
bd["rop_controlada"] = bd.rop_controlada.astype(bool)
lis = pd.read_csv(DADOS / "litologia_lis_volve.csv")
lis["k"] = lis.wellbore_lis.map(chave); bd["k"] = bd.wellbore.map(chave)

# ---------- 1) pareamento por intervalo (vizinho mais próximo a até 0,5 m) ----------
bd["lith_codigo"] = np.nan; bd["lith_exata"] = False
for k, g in bd.groupby("k"):
    m = lis[lis.k == k].sort_values("md_m")
    if m.empty: continue
    md = m.md_m.to_numpy(); j = np.clip(np.searchsorted(md, g.prof.to_numpy()), 1, len(md) - 1)
    j = np.where(np.abs(md[j - 1] - g.prof.to_numpy()) <= np.abs(md[j] - g.prof.to_numpy()), j - 1, j)
    d = np.abs(md[j] - g.prof.to_numpy())
    bd.loc[g.index, "lith_codigo"] = np.where(d <= 0.5, m.lith_codigo.to_numpy()[j], np.nan)
    bd.loc[g.index, "lith_exata"] = d < 1e-6
bd["lith_classe"] = np.where(bd.lith_codigo.notna(), (bd.lith_codigo // 100).astype("Int64").astype(str) + "xx", "sem")
bd[["wellbore", "prof", "lith_codigo", "lith_classe", "lith_exata"]].to_csv(DADOS / "litologia_lis_bins.csv.gz", index=False)

cob = (bd.assign(com=bd.lith_codigo.notna()).groupby(["papel_d1", "wellbore"])
       .agg(bins=("prof", "size"), md_exata=("lith_exata", "sum"), intervalo=("com", "sum")).reset_index())
cob.to_csv(TAB / "litologia_lis_cobertura.csv", index=False)
print(cob.groupby("papel_d1")[["bins", "md_exata", "intervalo"]].sum().assign(
    pct_exata=lambda t: (100 * t.md_exata / t.bins).round(1), pct_intervalo=lambda t: (100 * t.intervalo / t.bins).round(1)).to_string())

# ---------- 2) B-Y por fase com e sem intercepto por classe litológica ----------
PPG, X = 8.345, ["x2", "x3", "x4", "x5", "x6"]
def termos(df):
    D = df.prof * 3.28084; gp, rc = df.pp_emw * PPG, df.ECD_uso * PPG
    return pd.DataFrame({"x2": 10000 - D, "x3": D ** 0.69 * (gp - 9), "x4": D * (gp - rc), "x5": df.x5, "x6": df.x6}, index=df.index)
def ajustar_prever(tr, te, por):
    cats = [(c, v) for c in por for v in sorted(tr[c].astype(str).unique())]
    if len(por) == 2: cats = cats[:-1]                                   # tira uma classe (colinear com as fases)
    M = lambda df: np.column_stack([np.column_stack([(df[c].astype(str) == v).to_numpy(float) for c, v in cats]), termos(df).to_numpy(float)])
    A = M(tr); esc = np.abs(A).max(axis=0); esc[esc == 0] = 1; n0 = len(cats)
    coef = lsq_linear(A / esc, np.log(tr.ROP), bounds=(np.r_[np.full(n0, -np.inf), np.zeros(len(X))], np.inf)).x / esc
    B = M(te); sem = B[:, :n0].sum(axis=1) == 0
    return np.exp(B @ coef + np.where(sem, coef[:len(tr[por[0]].astype(str).unique())].mean(), 0))

sub = bd[bd.lith_codigo.notna() & bd[X].notna().all(axis=1) & bd.papel_d1.isin(["treino", "teste_comum"])].copy()
tr = sub[(sub.papel_d1 == "treino") & ~sub.rop_controlada]
linhas = []
for nome, por in {"BY_fase": ["bit_in"], "BY_fase_litologia": ["bit_in", "lith_classe"]}.items():
    pred = pd.Series(ajustar_prever(tr, sub, por), index=sub.index)
    for s in tr.slot.unique():
        m = (sub.papel_d1 == "treino") & (sub.slot == s)
        pred[m] = ajustar_prever(tr[tr.slot != s], sub[m], por)
    for papel, g in sub[~sub.rop_controlada].groupby("papel_d1"):
        linhas.append({"modelo": nome, "conjunto": papel, "MAE": (g.ROP - pred[g.index]).abs().mean(), "n": len(g),
                       "slots_ou_pocos": ", ".join(sorted(g.wellbore.str.replace(" - Main Wellbore", "").unique()))})
res = pd.DataFrame(linhas); res.to_csv(TAB / "by_litologia_lis.csv", index=False)
print(res.round(2).to_string(index=False))
