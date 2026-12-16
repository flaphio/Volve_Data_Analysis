"""12c Variações de híbrido, sem vazamento: existe um híbrido melhor que o Bourgoyne-Young?

Protocolo igual ao do notebook 12: em cada rodada de validação um slot de treino sai, o B-Y por fase é
reajustado sem ele e o corretor aprende o resíduo do B-Y nos slots restantes. Toda escolha (lambda,
janela) é feita só pela validação dentro do treino; os testes são calculados uma vez, no fim.

Cenário A, poço novo sem nenhuma ROP medida (o mesmo do trabalho):
  H_XGB        híbrido do notebook 12 (referência)
  H_XGB_enc    B-Y + lambda * corretor, com lambda de 0 a 1 escolhido na validação (encolhimento para a física)
  H_XGB_oper   corretor só com variáveis de operação (sem profundidade e diâmetro, que carregam o perfil do treino)
  H_Ridge_oper o mesmo com Ridge
Cenário B, tempo real: ao prever um ponto, já se conhece a ROP medida até 30 m acima dele (a extensão de
uma seção de tubos, como no cenário Continuous Learning de Tunkiel et al., 2021). O modelo é corrigido
pela mediana do seu próprio resíduo nos W metros anteriores a essa folga (W escolhido na validação):
  BY_rt, H_XGB_rt, XGB_rt e, como referência ingênua, Persistencia (mediana da ROP medida na mesma janela).

Saídas: dados/pred_hibridos_variantes.csv.gz, results/tabelas/hibridos_variantes.csv
Uso, dentro de D1/notebooks: python 12c_hibridos_variantes.py   (cerca de 3 min)
"""
from pathlib import Path
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from sklearn.linear_model import RidgeCV
from scipy.optimize import lsq_linear

D1 = Path(__file__).resolve().parent.parent
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
k = ["wellbore", "prof"]
df = (pd.read_csv(DADOS / "pred_by.csv.gz")
      .merge(pd.read_csv(DADOS / "base_d1.csv.gz")[k + ["bit_in", "WOB", "RPM_broca", "TQ", "FLOW"]], on=k)
      .merge(pd.read_csv(DADOS / "pred_ml.csv.gz")[k + ["XGB", "XGB_oof"]], on=k)
      .sort_values(k).reset_index(drop=True))
df["rc"] = df.rop_controlada.astype(bool)
df.loc[df.poco == "F-9", "TQ"] = np.nan
df["lnROP"] = np.log(df.ROP)
XBY = ["x2", "x3", "x4", "x5", "x6"]
ENT = ["prof", "WOB", "RPM_broca", "TQ", "FLOW", "ECD_uso", "bit_in", "pp_emw"]
OPER = ["WOB", "RPM_broca", "TQ", "FLOW", "ECD_uso", "pp_emw"]
DIAM = sorted(df.bit_in.unique())
TR = (df.papel_d1 == "treino") & ~df.rc
SLOTS = sorted(df.loc[TR, "slot"].unique())


def by_fit(m):
    """B-Y por fase como no notebook 08: a2 a a6 >= 0 (lsq_linear), um a1 por diâmetro e, para diâmetro
    ausente do ajuste, a1 médio ponderado pelo número de bins."""
    sub = df[m]
    A = np.column_stack([(sub.bit_in == d).to_numpy(float) for d in DIAM] + [sub[XBY].to_numpy(float)])
    esc = np.abs(A).max(axis=0); esc[esc == 0] = 1
    lo = np.r_[np.full(len(DIAM), -np.inf), np.zeros(len(XBY))]
    c = lsq_linear(A / esc, sub.lnROP.to_numpy(), bounds=(lo, np.full(A.shape[1], np.inf))).x / esc
    vistos = sub.bit_in.value_counts()
    media = np.average([c[i] for i, d in enumerate(DIAM) if d in vistos], weights=[vistos[d] for d in DIAM if d in vistos])
    c[:len(DIAM)] = [c[i] if d in vistos else media for i, d in enumerate(DIAM)]
    Aall = np.column_stack([(df.bit_in == d).to_numpy(float) for d in DIAM] + [df[XBY].to_numpy(float)])
    return Aall @ c                                     # ln B-Y para todos os bins


def corretor(tipo, cols):
    if tipo == "xgb":
        return XGBRegressor(n_estimators=400, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.8,
                            min_child_weight=20, random_state=0, n_jobs=2)
    return RidgeCV(alphas=np.logspace(-2, 4, 13))


def ajustar(m_tr, tipo, cols):
    lnby = by_fit(m_tr)
    X = df[cols].copy(); med = X[m_tr].median(); X = X.fillna(med)
    g = corretor(tipo, cols).fit(X[m_tr], (df.lnROP - lnby)[m_tr])
    return lnby, g.predict(X)


# --- predições de validação (slot de fora) e de teste, em ln -------------------------------------
VAR = {"H_XGB": ("xgb", ENT), "H_XGB_oper": ("xgb", OPER), "H_Ridge_oper": ("ridge", OPER)}
oof = {v: np.full(len(df), np.nan) for v in list(VAR) + ["BY"]}
corr_oof = np.full(len(df), np.nan)                     # corretor do H_XGB, para o encolhimento
tst = {}
for s in SLOTS:
    m = TR & (df.slot != s); fora = (df.papel_d1 == "treino") & (df.slot == s)
    for v, (t, c) in VAR.items():
        lnby, corr = ajustar(m, t, c)
        oof[v][fora] = lnby[fora] + corr[fora]
        if v == "H_XGB": corr_oof[fora] = corr[fora]
    oof["BY"][fora] = lnby[fora]
for v, (t, c) in VAR.items():
    lnby, corr = ajustar(TR, t, c)
    tst[v] = lnby + corr
    if v == "H_XGB": corr_tst = corr
tst["BY"] = lnby

ehtr = (df.papel_d1 == "treino").to_numpy()
def comb(v):                                            # validação nos bins de treino, teste nos demais
    return np.where(ehtr, oof[v], tst[v])

def mae(lnp, conj):
    m = (~df.rc) & (df.papel_d1 == conj)
    return float(np.abs(np.exp(lnp[m]) - df.ROP[m]).mean())

LAMB = np.round(np.arange(0, 1.01, 0.1), 1)
val_l = {l: mae(np.where(ehtr, oof["BY"] + l * corr_oof, np.nan), "treino") for l in LAMB}
lam = min(val_l, key=val_l.get)
pred = {v: comb(v) for v in VAR}
pred["BY"] = comb("BY")
pred["H_XGB_enc"] = np.where(ehtr, oof["BY"] + lam * corr_oof, tst["BY"] + lam * corr_tst)
pred["XGB"] = np.log(np.clip(np.where(ehtr, df.XGB_oof, df.XGB), 0.5, None))

# --- cenário B: correção pelo resíduo já medido, com folga de 30 m ---------------------------------
GAP = 30.0
def rolante(res, W):
    """mediana de res nos bins do mesmo poço com profundidade em [z - GAP - W, z - GAP)."""
    out = np.full(len(df), np.nan)
    ok = (~df.rc).to_numpy() & np.isfinite(res)
    for wb, idx in df.groupby("wellbore").indices.items():
        z = df.prof.to_numpy()[idx]; r = np.where(ok[idx], res[idx], np.nan)
        lo = np.searchsorted(z, z - GAP - W); hi = np.searchsorted(z, z - GAP)
        for j, (a, b) in enumerate(zip(lo, hi)):
            if b > a:
                seg = r[a:b]; seg = seg[np.isfinite(seg)]
                if len(seg) >= 10: out[idx[j]] = np.median(seg)
    return out

lnrop = df.lnROP.to_numpy()
JAN = [20, 50, 100, 200]
rt = {}
for base_nome in ["BY", "H_XGB", "XGB"]:
    p = pred[base_nome]
    cands = {W: p + np.nan_to_num(rolante(lnrop - p, W)) for W in JAN}
    W = min(JAN, key=lambda w: mae(np.where(ehtr, cands[w], np.nan), "treino"))
    rt[base_nome + "_rt"] = (cands[W], W)
med_tr = np.log(df.ROP[TR].median())
cands = {W: np.where(np.isnan(x := rolante(lnrop, W)), med_tr, x) for W in JAN}
W = min(JAN, key=lambda w: mae(np.where(ehtr, cands[w], np.nan), "treino"))
rt["Persistencia"] = (cands[W], W)

# --- tabela ----------------------------------------------------------------------------------------
linhas = []
for nome, p, cen, extra in ([(n, pred[n], "A, sem ROP do poço novo", "") for n in ["BY", "XGB", "H_XGB", "H_XGB_enc", "H_XGB_oper", "H_Ridge_oper"]]
                            + [(n, p, "B, ROP medida até 30 m acima", f"W = {w} m") for n, (p, w) in rt.items()]):
    if nome == "H_XGB_enc": extra = f"lambda = {lam}"
    linhas.append({"cenario": cen, "modelo": nome, "escolha": extra, "validacao": mae(p, "treino"),
                   "teste_comum": mae(p, "teste_comum"), "novo_regime": mae(p, "novo_regime")})
res = pd.DataFrame(linhas).round(2)
res.to_csv(TAB / "hibridos_variantes.csv", index=False)
out = df[k].copy()
for n in ["H_XGB_enc", "H_XGB_oper", "H_Ridge_oper"]: out[n] = np.exp(pred[n])
for n, (p, w) in rt.items(): out[n] = np.exp(p)
out.to_csv(DADOS / "pred_hibridos_variantes.csv.gz", index=False)
print("lambda na validação:", {l: round(v, 2) for l, v in val_l.items()})
print(res.to_string(index=False))
