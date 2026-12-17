# Versão para o artigo: fontes 1,25x maiores, 300 dpi e títulos curtos (gerada a partir de figuras_d1.py)
"""All D1 figures in English, with large fonts, for the report, the block article and the slides.

Usage, inside D1/docs:  python figuras_d1.py
Reads D1/dados and D1/results/tabelas. Writes D1/results/figures_en/*.png and copies them to
D1/docs/relatorio/figuras (report names) and ../docs/artigo/figs (article names).
The XGBoost used for partial dependence is the one of notebook 14 (same inputs, hyperparameters and seed).
"""
from pathlib import Path
import shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

D1 = Path(__file__).resolve().parent.parent
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
import os
SLIDES = os.environ.get("D1_SLIDES") == "1"   # D1_SLIDES=1: smaller canvas, same fonts, for the slides
OUT = D1 / "results" / ("figures_en_slides" if SLIDES else "figures_artigo"); OUT.mkdir(parents=True, exist_ok=True)
REL = D1 / "docs" / "relatorio" / "figuras"
ART = D1.parent / "docs" / "artigo" / "figs"
SEED = 0

BY, ML, HYB, GRY, DARK = "#0B5394", "#B46018", "#087E71", "#A7B1BC", "#3A3F45"
PURPLE = "#6A3FB5"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 17.5, "axes.titlesize": 18.8, "axes.titleweight": "bold",
    "axes.labelsize": 17.5, "xtick.labelsize": 16.2, "ytick.labelsize": 16.2, "legend.fontsize": 16.2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlepad": 10, "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.08})


def grid(ax, axis="y"):
    ax.grid(True, axis=axis, color="#E3E3E3"); ax.set_axisbelow(True)


def bars(ax, cats, series, fmt="{:.2f}", ylim=None):
    n = len(series); w = 0.8 / n; x = np.arange(len(cats))
    for k, (name, vals, col) in enumerate(series):
        b = ax.bar(x + (k - (n - 1) / 2) * w, vals, w * 0.95, color=col, label=name)
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, r.get_height(), fmt.format(v), ha="center", va="bottom",
                    fontsize=16.2, fontweight="bold")
    ax.set_xticks(x, cats); grid(ax); ax.tick_params(axis="y", length=0)
    if ylim: ax.set_ylim(*ylim)


def save(fig, name):
    fig.savefig(OUT / name); plt.close(fig); print("ok", name)


base = pd.read_csv(DADOS / "base_d1.csv.gz")
ROLE = {"treino": "Training", "teste_comum": "Common test", "novo_regime": "2013–14 campaign"}

# 1. ROP profiles ---------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(9.5, 6.2) if SLIDES else (12, 6.2))
for ax, p in zip(axs, ["F-15 D", "F-14", "F-1 C"]):
    g = base[base.poco == p].sort_values("prof")
    ax.scatter(g.ROP, g.prof, s=2, color="#7FA7D1", alpha=0.45, rasterized=True)
    tr = g.set_index("prof").ROP.rolling(41, center=True, min_periods=5).median()
    ax.plot(tr.values, tr.index, color=ML, lw=2)
    ax.set_xlim(0, 80); ax.invert_yaxis(); grid(ax, "both")
    ax.set_title(f"{p}\n{ROLE[g.papel_d1.iloc[0]].lower()}" if SLIDES else f"{p}  ({ROLE[g.papel_d1.iloc[0]].lower()})", fontsize=17.5)
    ax.set_xlabel("ROP (m/h)")
axs[0].set_ylabel("Measured depth (m)")
fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", color="#7FA7D1", label="0.5 m bins"),
                       plt.Line2D([], [], color=ML, lw=2, label="20 m running median")],
              loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False)
fig.tight_layout(); save(fig, "fig_rop_profiles.png")

# 2. partition ------------------------------------------------------------------------------------
ordem = ["F-10", "F-12", "F-4", "F-5", "F-7", "F-9", "F-9 A", "F-14", "F-15", "F-15 A", "F-15 S",
         "F-1", "F-1 A", "F-1 B", "F-1 C", "F-11 A", "F-11 B", "F-11 T2", "F-15 D"]
COLR = {"treino": BY, "teste_comum": ML, "novo_regime": HYB}
fig, ax = plt.subplots(figsize=(10, 7))
for i, p in enumerate(ordem):
    g = base[base.poco == p]
    livre, ctrl = (~g.rop_controlada).sum() * 0.5, g.rop_controlada.sum() * 0.5
    c = COLR[g.papel_d1.iloc[0]]
    ax.barh(i, livre, color=c, height=0.72)
    ax.barh(i, ctrl, left=livre, color="white", edgecolor=c, hatch="///", height=0.72, lw=1.2)
ax.set_yticks(range(len(ordem)), ordem); ax.invert_yaxis(); grid(ax, "x"); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Drilled length on the 0.5 m grid (m)")
ax.legend(handles=[Patch(color=BY, label="Training (6 slots)"), Patch(color=ML, label="Common test"),
                   Patch(color=HYB, label="2013–14 campaign"),
                   Patch(facecolor="white", edgecolor=DARK, hatch="///", label="Driller-controlled ROP")],
          loc="upper center", bbox_to_anchor=(0.45, -0.1), ncol=2, frameon=False)
fig.tight_layout(); save(fig, "fig_partition.png")

# 3. regimes --------------------------------------------------------------------------------------
reg = pd.read_csv(DADOS / "regimes_d1.csv.gz").merge(base, on=["wellbore", "prof", "poco", "papel_d1"])
A = np.pi / 4 * (reg.bit_in * 0.0254) ** 2
N = reg.RPM.fillna(reg.RPM_broca)
reg["MSE"] = (reg.WOB * 1e3 / A + 2 * np.pi * N * reg.TQ * 1e3 / (A * reg.ROP / 60)) / 1e6
am = reg.sample(15000, random_state=SEED)
CR = ["#2a9d8f", "#e9c46a", "#f4a261", "#e76f51"]
NOMES_R = ["0 shallow, efficient", "1 shallow, high WOB", "2 deep, normal", "3 deep, inefficient"]
fig, axs = plt.subplots(1, 2, figsize=(13, 5.0) if SLIDES else (13, 5.4))
for r in range(4):
    g = am[am.regime == r]
    axs[0].scatter(g.MSE, g.ROP, s=4, alpha=.45, color=CR[r], rasterized=True)
    axs[1].scatter(g.WOB, g.TQ, s=4, alpha=.45, color=CR[r], rasterized=True)
axs[0].set(xscale="log", yscale="log", xlabel="Mechanical specific energy (MPa)", ylabel="ROP (m/h)")
axs[0].set_xlim(1, 1e5)
axs[1].set(xlabel="WOB (kN)", ylabel="Torque (kN·m)")
axs[0].set_title("(a) ROP versus MSE"); axs[1].set_title("(b) Torque versus WOB")
fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", ms=11, color=c, label=f"Regime {n}") for c, n in zip(CR, NOMES_R)],
           loc="lower center", ncol=4, fontsize=16.2, frameon=False, bbox_to_anchor=(0.5, -0.08))
fig.tight_layout(); save(fig, "fig_regimes.png")

# 4. model selection ------------------------------------------------------------------------------
sel = pd.read_csv(TAB / "escolha_modelo_validacao.csv", index_col=0)
NM = {"BY_fase": "B-Y per phase", "Ridge": "Ridge", "KNN": "KNN", "RF": "Random forest", "XGB": "XGBoost",
      "MLP": "MLP", "LSTM": "LSTM", "CNN": "CNN 1D", "H_Ridge": "Ridge hybrid", "H_RF": "RF hybrid", "H_XGB": "XGBoost hybrid",
      "RF_ajustado": "Random forest, tuned", "XGB_ajustado": "XGBoost, tuned"}
cand = sel.drop("BY_fase").sort_values("validacao")
best, besth = "XGB", "H_XGB"
fig = plt.figure(figsize=(12.5, 5.8) if SLIDES else (13, 6.4))
ax = fig.add_axes([0.21, 0.08, 0.46, 0.80])
y = np.arange(len(cand))[::-1]
ax.barh(y, cand.validacao, color=[ML if m == best else HYB if m == besth else GRY for m in cand.index], height=0.7)
for yi, m in zip(y, cand.index):
    ax.text(max(cand.loc[m, "validacao"], sel.loc["BY_fase", "validacao"]) + 0.15, yi, f"{cand.loc[m, 'validacao']:.2f}", va="center", fontsize=16.2,
            fontweight="bold" if m in (best, besth) else "normal")
ax.set_yticks(y, [NM[m] for m in cand.index]); ax.tick_params(axis="y", length=0)
for t, m in zip(ax.get_yticklabels(), cand.index):
    if m in (best, besth): t.set_fontweight("bold")
vby = sel.loc["BY_fase", "validacao"]
ax.axvline(vby, color=BY, ls="--", lw=2)
ax.text(vby, len(cand) - 0.3, f"B-Y {vby:.2f}", color=BY, fontsize=16.2, ha="center", va="bottom", fontweight="bold")
ax.set_xlim(12, max(24, cand.validacao.max() + 3)); grid(ax, "x"); ax.spines["left"].set_visible(False)
ax.set_title("(a) Selection: slot left out (m/h)" if SLIDES else "(a) Validation MAE, one slot left out (m/h)", pad=30)
tb = fig.add_axes([0.71, 0.08, 0.28, 0.80]); tb.axis("off"); tb.set_xlim(0, 2); tb.set_ylim(-0.6, len(cand) + 0.4)
tb.set_title("(b) Tests, check only" if SLIDES else "(b) Test sets (m/h)", pad=30, loc="left")
for j, (c, lab) in enumerate([("teste_comum", "Common\ntest"), ("novo_regime", "2013–14\ncampaign")]):
    tb.text(j + 0.5, len(cand) + 0.1, lab, ha="center", va="center", fontsize=16.2, color="#444")
    vb = sel.loc["BY_fase", c]
    for yi, m in zip(y, cand.index):
        v = cand.loc[m, c]
        tb.add_patch(plt.Rectangle((j + 0.05, yi - 0.4), 0.9, 0.8, color="#F4E3D4" if v > vb else "#D9EEE9", lw=0))
        tb.text(j + 0.5, yi, f"{v:.2f}", ha="center", va="center", fontsize=16.2,
                fontweight="bold" if m in (best, besth) else "normal")
    tb.text(j + 0.5, -1.05, f"B-Y {vb:.2f}", ha="center", va="center", fontsize=16.2, color=BY, fontweight="bold")
save(fig, "fig_selection.png")

# 5. main comparison ------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 5.2))
bars(ax, ["Common test", "2013–14 campaign"],
     [("Bourgoyne–Young per phase", [10.44, 8.39], BY), ("XGBoost (selected)", [11.92, 10.71], ML),
      ("XGBoost hybrid (selected)", [11.01, 11.21], HYB)], ylim=(0, 14))
ax.set_ylabel("MAE (m/h)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=15.6)
fig.tight_layout(); save(fig, "fig_main.png")

# 6. validation (random versus slot) and 7. USROP ------------------------------------------------
VAL = [("Ridge", 15.12, 17.09), ("KNN", 5.75, 22.03), ("Random forest", 4.57, 16.52), ("XGBoost", 5.12, 15.88)]
def dumbbell(ax):
    for i, (n, r, s) in enumerate(VAL):
        ax.plot([r, s], [i, i], color="#CFCFCF", lw=5, zorder=1)
        ax.scatter(r, i, s=170, color=GRY, zorder=2); ax.scatter(s, i, s=170, color=BY, zorder=3)
        ax.text(s + 0.7, i, f"{1 - r / s:.0%} optimism", va="center", fontsize=16.2)
    ax.set_yticks(range(len(VAL)), [v[0] for v in VAL]); ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 33); ax.set_ylim(-0.6, len(VAL) - 0.4); grid(ax, "x"); ax.set_xlabel("MAE on training wells (m/h)")
    ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", ms=12, color=GRY, label="Random 5-fold split"),
                       plt.Line2D([], [], marker="o", ls="", ms=12, color=BY, label="Whole slot left out")],
              loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1, frameon=False)
USR = (["Well out\n(published)", "Slot out", "Slot out,\nF-7 with F-9", "Slot out,\nF-7 not scored"],
       [11.93, 12.37, 12.81, 12.19], [9.80, 10.56, 13.20, 12.31])
def usrop_b(ax):
    bars(ax, USR[0], [("Bourgoyne–Young per phase", USR[1], BY), ("XGBoost (11 USROP inputs)", USR[2], ML)],
         fmt="{:.1f}", ylim=(0, 15.5))
    ax.set_ylabel("MAE on USROP (m/h)"); ax.tick_params(axis="x", labelsize=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1, frameon=False)

fig, ax = plt.subplots(figsize=(9, 5)); dumbbell(ax); fig.tight_layout(); save(fig, "fig_validation.png")
fig, axs = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1, 1.5]})
bars(axs[0], ["Gradient boosting", "Bingham"], [("Tunkiel et al. (2021)", [10.73, 14.61], GRY),
                                                ("This work", [10.88, 14.61], DARK)], ylim=(0, 17))
axs[0].set_ylabel("MAE (m/h)"); axs[0].set_title("(a) Reproduction, well left out")
axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1, frameon=False)
usrop_b(axs[1]); axs[1].set_title("(b) Models of this work, leaks removed step by step")
fig.tight_layout(); save(fig, "fig_usrop.png")
fig, axs = plt.subplots(1, 2, figsize=(15, 6.4), gridspec_kw={"width_ratios": [1, 1.4]})
dumbbell(axs[0]); axs[0].set_title("(a) Random split versus slot left out")
usrop_b(axs[1]); axs[1].set_title("(b) USROP, four validation schemes")
fig.tight_layout(); save(fig, "fig_validation_usrop.png")

# 8. transfer -------------------------------------------------------------------------------------
tm = pd.read_csv(TAB / "transferencia_mae_por_fase.csv", index_col=0)
tb_ = pd.read_csv(TAB / "transferencia_bootstrap_por_fase.csv")
k = np.array([0, 50, 100, 200, 400])
fig, axs = plt.subplots(1, 2, figsize=(14, 5.8))
ax = axs[0]
for m, lab, c, ls in [("BY_fase", "B-Y, training fit", BY, "-"), ("BY_recal", "B-Y, level recalibrated", PURPLE, "--"),
                      ("XGB", "XGBoost", ML, "-"), ("H_XGB", "XGBoost hybrid", HYB, "-")]:
    ax.plot(k, tm.loc[m].values, marker="o", ms=8, lw=2.8, color=c, ls=ls, label=lab)
ax.set_xticks(k); grid(ax, "both"); ax.set_xlabel("Metres of the new phase in training"); ax.set_ylabel("MAE (m/h)")
ax.set_title("(a) MAE after the first 400 m, 11 intervals")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
ax = axs[1]
for m, lab, c, dx in [("XGB", "XGBoost", ML, -7), ("H_XGB", "XGBoost hybrid", HYB, 7)]:
    g = tb_[tb_.modelo == m]
    ax.errorbar(g.k_m + dx, g.dif_MAE, yerr=[g.dif_MAE - g.IC95_inf, g.IC95_sup - g.dif_MAE], fmt="o", ms=9,
                capsize=6, lw=2.2, color=c, label=lab)
ax.axhline(0, color=BY, ls="--", lw=2)
ax.text(-20, -0.55, "B-Y, training fit", color=BY, fontsize=16.2, fontweight="bold", ha="left", va="top")
ax.set_xticks(k); grid(ax, "both"); ax.set_xlabel("Metres of the new phase in training")
ax.set_ylabel("MAE minus B-Y MAE (m/h)"); ax.set_title("(b) Difference to B-Y, 95% bootstrap interval")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
fig.tight_layout(); save(fig, "fig_transfer.png")

# 9. XAI partial dependence -----------------------------------------------------------------------
from xgboost import XGBRegressor
from sklearn.inspection import partial_dependence
by = pd.read_csv(DADOS / "pred_by.csv.gz")
df = by.merge(base[["wellbore", "prof", "WOB", "RPM_broca", "TQ", "FLOW", "bit_in"]], on=["wellbore", "prof"], how="left")
df.loc[df.poco == "F-9", "TQ"] = np.nan
ENT = ["prof", "WOB", "RPM_broca", "TQ", "FLOW", "ECD_uso", "bit_in", "pp_emw"]
livre = df[~df.rop_controlada.astype(bool)]
treino = livre[livre.papel_d1 == "treino"]
xgb = XGBRegressor(n_estimators=600, learning_rate=0.03, max_depth=6, subsample=0.8, colsample_bytree=0.8,
                   min_child_weight=5, random_state=SEED, n_jobs=2).fit(treino[ENT], treino.ROP)
coef = pd.read_csv(TAB / "by_coeficientes.csv", index_col=0)["BY_fase"]
amostra = treino.sample(3000, random_state=SEED)[ENT]
ela = pd.read_csv(TAB / "xai_elasticidades.csv").set_index("entrada")   # values of notebook 14
fig, axs = plt.subplots(1, 3, figsize=(13, 4.5) if SLIDES else (15, 5.2))
lab = {"WOB": "WOB (kN)", "RPM_broca": "Rotary speed (rpm)", "FLOW": "Flow rate (L/min)"}
for ax, (v, a_by, tit) in zip(axs, [("WOB", coef["a5"], "(a) Weight on bit"), ("RPM_broca", coef["a6"], "(b) Rotary speed"),
                                   ("FLOW", np.nan, "(c) Flow rate")]):
    lo, hi = treino[v].quantile([.1, .9]); gr = np.linspace(lo, hi, 25)
    p = partial_dependence(xgb, amostra, [ENT.index(v)], custom_values={ENT.index(v): gr}, kind="average")["average"][0]
    e = ela.loc[v, "elasticidade_XGB"]
    ax.plot(gr, p, color=ML, lw=2.8, label="XGBoost, partial dependence")
    if not np.isnan(a_by):
        ax.plot(gr, p[len(p) // 2] * (gr / gr[len(gr) // 2]) ** a_by, "--", color=BY, lw=2.6,
                label="Bourgoyne–Young exponent")
        tit = f"{tit}\nXGBoost {e:.2f} | B-Y {a_by:.3f}" if SLIDES else f"{tit}\nXGBoost {e:.2f} | B-Y {a_by:.3f}"
    else:
        tit = f"{tit}\nXGBoost {e:.2f} | no B-Y term" if SLIDES else f"{tit}\nXGBoost {e:.2f} | no B-Y term"
    ax.set_xlabel(lab[v]); ax.set_title(tit, fontsize=17.5); grid(ax, "both")
axs[0].set_ylabel("Predicted ROP (m/h)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.08))
fig.tight_layout(); save(fig, "fig_xai_pdp.png")

# 10. coverage ------------------------------------------------------------------------------------
cob = pd.read_csv(TAB / "incerteza_cobertura.csv")
MET = [("QR_XGB", "Quantile XGBoost"), ("QR_XGB_conf", "Quantile XGBoost\n+ conformal (CQR)"),
       ("BY_resid", "B-Y residual\nquantiles"), ("LSTM_ens", "LSTM deep\nensemble")]
fig, axs = plt.subplots(1, 2, figsize=(14, 5.6), sharey=True)
for j, (cj, lab_, mk, c) in enumerate([("teste_comum", "Common test", "o", DARK), ("novo_regime", "2013–14 campaign", "s", HYB)]):
    g = cob[cob.conjunto == cj].set_index("metodo")
    yy = np.arange(len(MET))[::-1] + (0.15 if j == 0 else -0.15)
    axs[0].scatter([g.loc[m, "cobertura"] for m, _ in MET], yy, s=190, marker=mk, color=c, label=lab_, zorder=3)
    axs[1].scatter([g.loc[m, "largura_media"] for m, _ in MET], yy, s=190, marker=mk, color=c, zorder=3)
axs[0].axvline(0.9, color=BY, ls="--", lw=2); axs[0].text(0.9, len(MET) - 0.45, "nominal 0.90", color=BY, ha="center",
                                                        fontsize=16.2, fontweight="bold")
axs[0].set_yticks(np.arange(len(MET))[::-1], [n for _, n in MET]); axs[0].tick_params(axis="y", length=0)
axs[0].set_xlim(0, 1.05); axs[0].set_xlabel("Coverage of the 90% interval"); axs[0].set_title("(a) Coverage", pad=26)
axs[1].set_xlabel("Mean interval width (m/h)"); axs[1].set_title("(b) Width", pad=26)
for a in axs: grid(a, "x")
axs[0].legend(loc="upper center", bbox_to_anchor=(1.0, -0.17), ncol=2, frameon=False)
fig.tight_layout(); fig.subplots_adjust(wspace=0.08); save(fig, "fig_coverage.png")

if SLIDES:
    print("slide figures ok")
    raise SystemExit(0)
# copies ------------------------------------------------------------------------------------------
REL.mkdir(parents=True, exist_ok=True)
for src, dst in [("fig_rop_profiles", "fig1_rop_profiles"), ("fig_regimes", "fig2_regimes"),
                 ("fig_selection", "fig3_selection"), ("fig_validation_usrop", "fig4_validation_usrop"),
                 ("fig_transfer", "fig5_transfer"), ("fig_xai_pdp", "fig6_xai_pdp"), ("fig_coverage", "fig7_coverage")]:
    shutil.copy(OUT / f"{src}.png", REL / f"{dst}.png")
if ART.exists():
    for src, dst in [("fig_partition", "fig02_d1_partition"), ("fig_validation_usrop", "fig05_d1_validation_usrop"),
                     ("fig_transfer", "fig06_d1_transfer"), ("fig_xai_pdp", "fig07_d1_xai"),
                     ("fig_coverage", "fig08_d1_coverage"), ("fig_selection", "fig04b_d1_selection")]:
        shutil.copy(OUT / f"{src}.png", ART / f"{dst}.png")
print("copies ok")
