"""08b Sensibilidade do Bourgoyne-Young: TVD no lugar de MD e a1 por formação (roda localmente).

Entradas (de 05d e 05e, em D1/dados/): trajetoria.csv, topos.csv, litologia_mudlog.csv.
Saídas: D1/dados/tvd_formacao_d1.csv.gz e results/tabelas/by_tvd_litologia.csv.
Não muda o pipeline principal; é teste de sensibilidade, como o 11c.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

D1 = Path(__file__).resolve().parents[1]
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"

bd = pd.read_csv(DADOS / "pred_by.csv.gz")          # x2..x6, pp_emw, ECD_uso, ROP já prontos
bd = bd.merge(pd.read_csv(DADOS / "base_d1.csv.gz", usecols=["wellbore", "prof", "bit_in"]),
              on=["wellbore", "prof"], how="left")
tr = pd.read_csv(DADOS / "trajetoria.csv")


# ---------- TVD por curvatura mínima ----------
def tvd_min_curv(st):
    st = st.sort_values("md")
    md, i, a = st.md.to_numpy(), np.radians(st.incl.to_numpy()), np.radians(st.azi.fillna(0).to_numpy())
    tvd0 = st.tvd.iloc[0] if pd.notna(st.tvd.iloc[0]) else md[0]   # sem TVD: vertical até a 1a estação
    cosb = np.cos(i[1:] - i[:-1]) - np.sin(i[:-1]) * np.sin(i[1:]) * (1 - np.cos(a[1:] - a[:-1]))
    b = np.arccos(np.clip(cosb, -1, 1))
    rf = np.where(b > 1e-9, 2 / np.where(b > 1e-9, b, 1) * np.tan(b / 2), 1.0)
    dtvd = np.diff(md) / 2 * (np.cos(i[:-1]) + np.cos(i[1:])) * rf
    return md, tvd0 + np.r_[0, np.cumsum(dtvd)]

bd["tvd"] = np.nan
conf = []
for w, g in bd.groupby("wellbore"):
    st = tr[tr.wellbore == w]
    mae_slot = tr[tr.wellbore.str.contains(g.slot.iloc[0] + r"\b", regex=True) & (tr.wellbore != w)]
    if len(st) and g.prof.min() < st.md.min() and len(mae_slot):   # sidetrack: acima do KOP usa o poço-mãe
        st = pd.concat([mae_slot[mae_slot.md < st.md.min()], st])
    if len(st) < 2:
        continue
    md, tvd = tvd_min_curv(st)
    # Há objetos de trajetória sobrepostos (planejado e realizado) no mesmo wellbore, o que estraga a
    # curvatura mínima em alguns poços (F-1, F-4, F-12). Usa a TVD informada, limpa: ordenada em MD,
    # sem MD repetida, TVD <= MD e não decrescente. Curvatura mínima só onde não há TVD informada.
    inf = st.dropna(subset=["tvd"]).sort_values(["md", "tvd"]).drop_duplicates("md")
    inf = inf[inf.tvd <= inf.md + 0.5]
    inf = inf[inf.tvd >= inf.tvd.cummax() - 1e-6]
    if len(inf) >= 2:
        bd.loc[g.index, "tvd"] = np.interp(g.prof, inf.md, inf.tvd)
    else:
        bd.loc[g.index, "tvd"] = np.interp(g.prof, md, tvd)
    if st.tvd.notna().any():
        conf.append((w, float(np.nanmax(np.abs(tvd - st.tvd.to_numpy())))))
print("diferença máxima TVD calculada x informada (m):", dict(conf))
print("bins com TVD:", round(bd.tvd.notna().mean(), 3))

# ---------- formação (topos) e litologia dominante (mudLog) ----------
bd["formacao"] = "sem_topo"
tp = pd.read_csv(DADOS / "topos.csv") if (DADOS / "topos.csv").stat().st_size > 5 else pd.DataFrame()
tp = tp.rename(columns={"mdTopSample": "md_topo", "nome": "name"})   # colunas do 05e
if len(tp):
    for w, g in bd.groupby("wellbore"):
        t = tp[tp.wellbore == w].dropna(subset=["md_topo"]).sort_values("md_topo")
        if len(t):
            k = np.searchsorted(t.md_topo.to_numpy(), g.prof.to_numpy(), side="right") - 1
            bd.loc[g.index, "formacao"] = np.where(k >= 0, t.name.to_numpy()[np.maximum(k, 0)], "acima_1o_topo")

bd["litologia"] = pd.Series(np.nan, index=bd.index, dtype=object)
ml = pd.read_csv(DADOS / "litologia_mudlog.csv") if (DADOS / "litologia_mudlog.csv").stat().st_size > 5 else pd.DataFrame()
ml = ml.rename(columns={"lithology": "type"})                         # colunas do 05d
if len(ml):
    dom = (ml.sort_values("lithPc", ascending=False).drop_duplicates(["wellbore", "mdTop", "mdBottom"]))
    for w, g in bd.groupby("wellbore"):
        m = dom[dom.wellbore == w].sort_values("mdTop")
        if len(m):
            k = np.searchsorted(m.mdTop.to_numpy(), g.prof.to_numpy(), side="right") - 1
            dentro = (k >= 0) & (g.prof.to_numpy() <= m.mdBottom.to_numpy()[np.maximum(k, 0)])
            bd.loc[g.index, "litologia"] = np.where(dentro, m.type.to_numpy()[np.maximum(k, 0)], np.nan)
print(bd.groupby("papel_d1")[["tvd", "litologia"]].apply(lambda d: d.notna().mean()).round(2))
print(bd.formacao.value_counts().head(25).to_string())
bd[["wellbore", "prof", "tvd", "formacao", "litologia"]].to_csv(DADOS / "tvd_formacao_d1.csv.gz", index=False)

# ---------- Bourgoyne-Young por fase: MD, TVD e TVD + a1 por formação ----------
PPG, X = 8.345, ["x2", "x3", "x4", "x5", "x6"]

def termos(df, prof):
    D = df[prof] * 3.28084
    gp, rc = df.pp_emw * PPG, df.ECD_uso * PPG
    return pd.DataFrame({"x2": 10000 - D, "x3": D ** 0.69 * (gp - 9), "x4": D * (gp - rc),
                         "x5": df.x5, "x6": df.x6}, index=df.index)

def matriz(df, T, cats):
    dum = np.column_stack([(df[c].astype(str) == v).to_numpy(float) for c, v in cats])
    return np.column_stack([dum, T.to_numpy(float)])

def ajustar_prever(tr_df, te_df, prof, por):
    cats = [(c, v) for c in por for v in sorted(tr_df[c].astype(str).unique())]
    if len(por) == 2:                                   # fase + formação: tira uma formação (colinear)
        cats = [cv for cv in cats if not (cv[0] == por[1] and cv[1] == cats[-1][1])]
    A = matriz(tr_df, termos(tr_df, prof), cats)
    esc = np.abs(A).max(axis=0); esc[esc == 0] = 1
    n0 = len(cats)
    lo = np.r_[np.full(n0, -np.inf), np.zeros(len(X))]
    coef = lsq_linear(A / esc, np.log(tr_df.ROP), bounds=(lo, np.inf)).x / esc
    B = matriz(te_df, termos(te_df, prof), cats)
    sem_cat = B[:, :n0].sum(axis=1) == 0               # categoria não vista: intercepto médio
    p = B @ coef + np.where(sem_cat, coef[:len(sorted(tr_df[por[0]].astype(str).unique()))].mean(), 0)
    return np.exp(p)

ok = bd[bd.tvd.notna() & bd[X].notna().all(axis=1)].copy()
treino = ok[(ok.papel_d1 == "treino") & ~ok.rop_controlada]
VERS = {"BY_fase_MD": ("prof", ["bit_in"]), "BY_fase_TVD": ("tvd", ["bit_in"]),
        "BY_fase_TVD_formacao": ("tvd", ["bit_in", "formacao"])}
linhas = []
for nome, (prof, por) in VERS.items():
    pred = pd.Series(ajustar_prever(treino, ok, prof, por), index=ok.index)
    for s in treino.slot.unique():                      # treino: slot de fora
        m = (ok.papel_d1 == "treino") & (ok.slot == s)
        pred[m] = ajustar_prever(treino[treino.slot != s], ok[m], prof, por)
    for papel, g in ok[~ok.rop_controlada].groupby("papel_d1"):
        linhas.append({"modelo": nome, "conjunto": papel, "MAE": (g.ROP - pred[g.index]).abs().mean(), "n": len(g)})
res = pd.DataFrame(linhas)
res.to_csv(TAB / "by_tvd_litologia.csv", index=False)
print(res.pivot(index="conjunto", columns="modelo", values="MAE").round(2).to_string())
print("Conferência: BY_fase_MD deve ficar perto de 10,44 (teste comum) e 8,39 (novo regime) "
      "se todos os bins tiverem TVD.")
