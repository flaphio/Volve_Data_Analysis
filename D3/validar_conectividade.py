"""Compare temporal CRM gains and grouped SHAP on matched, out-of-time days."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from xgboost import DMatrix, XGBRegressor

from auditar_injecao import DATA, D3
from comparar_modelos_injecao import LAGS
from sensibilidade_crm import INJECTORS, matrizes


WELLS = ["15/9-F-1 C", "15/9-F-11", "15/9-F-12", "15/9-F-14", "15/9-F-15 D"]
WINDOWS = (0.65, 0.825)
BLOCK_DAYS = 28
N_BOOT = 200
SCALE = 1000.0


def block_ids(dates, reference):
    return ((pd.DatetimeIndex(dates) - reference).days // BLOCK_DAYS).to_numpy()


def panels(raw):
    injection, production, _ = matrizes(raw, "D")
    lags = pd.concat([injection.shift(k).add_suffix(f"_lag{k}") for k in LAGS], axis=1)
    tables = []
    for well in WELLS:
        y = production[well].rename("liquido")
        table = lags.join(y.shift(1).rename("liq_anterior")).join(y).dropna()
        tables.append(table.assign(produtor=well))
    return injection.index, pd.concat(tables).sort_index()


def crm_design(table, wells):
    widx = pd.Categorical(table.produtor, categories=wells).codes
    prev = table.liq_anterior.to_numpy() / SCALE
    q = table[[f"{name}_lag1" for name in INJECTORS]].to_numpy() / SCALE
    return widx, prev, q


def crm_predict(coeff, table, wells):
    group, prior, q = crm_design(table, wells)
    w, b, g4, g5 = coeff.reshape(4, len(wells))[:, group]
    return (prior + w * (b + g4 * q[:, 0] + g5 * q[:, 1] - prior)) * SCALE


def fit_crm(train, wells, with_injection=True, weights=None, start=None):
    group, prior, q = crm_design(train, wells)
    target = train.liquido.to_numpy() / SCALE
    size = len(wells)
    if weights is None:
        weights = np.ones(len(train))
    n_group = np.bincount(group, weights=weights, minlength=size)
    if (n_group == 0).any():
        return None
    var = np.maximum(train.groupby("produtor").liquido.std().reindex(wells).to_numpy() / SCALE, 0.1) ** 2
    weight = weights / (n_group[group] * var[group] * size)

    def objective(params):
        w, b, g4, g5 = params.reshape(4, size)[:, group]
        diff = b + g4 * q[:, 0] + g5 * q[:, 1] - prior
        error = prior + w * diff - target
        scaled = 2 * weight * error
        jac = np.concatenate([np.bincount(group, weights=scaled * g, minlength=size)
                              for g in (diff, w, w * q[:, 0], w * q[:, 1])])
        return np.dot(weight, error ** 2), jac

    w_min, w_max = -np.expm1(-1 / 730), -np.expm1(-1 / 0.25)
    bounds = [(w_min, w_max)] * size + [(0, None)] * size + [(0, float(with_injection))] * (2 * size)
    c = np.zeros((2, 4 * size))
    c[0, 2 * size:3 * size] = -1
    c[1, 3 * size:] = -1
    constraint = {"type": "ineq", "fun": lambda x: 1 + c @ x, "jac": lambda x: c}
    if start is None:
        base = train.groupby("produtor").liquido.mean().reindex(wells).to_numpy() / SCALE
        starts = [np.r_[np.full(size, -np.expm1(-1 / tau)), base, np.zeros(2 * size)]
                  for tau in (0.25, 1, 7, 30, 180)]
    else:
        starts = [start]
    solutions = [minimize(objective, init, jac=True, bounds=bounds, constraints=[constraint], method="SLSQP",
                          options={"maxiter": 250, "ftol": 1e-10}) for init in starts]
    valid = [r for r in solutions if r.success and np.isfinite(r.fun) and min(constraint["fun"](r.x)) > -1e-7]
    return min(valid, key=lambda r: r.fun).x if valid else None


def gain_bootstrap(train, wells, fit, rng):
    block = block_ids(train.index, train.index.min())
    ids, counts = np.unique(block, return_inverse=True)
    estimates = []
    for _ in range(N_BOOT):
        weight = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)))[counts]
        fit_sample = fit_crm(train, wells, weights=weight, start=fit)
        if fit_sample is not None:
            estimates.append(fit_sample.reshape(4, len(wells))[2:])
    return np.asarray(estimates)


def paired_interval(values, dates, rng):
    ids = block_ids(dates, dates.min())
    blocks = np.unique(ids)
    if len(blocks) < 6:
        return np.nan, np.nan
    membership = blocks[:, None] == ids
    n = membership.sum(axis=1)
    values = np.asarray(values)
    sums = membership @ values
    draws = rng.multinomial(len(blocks), np.full(len(blocks), 1 / len(blocks)), size=2000)
    return np.quantile((draws @ sums) / (draws @ n), [0.025, 0.975])


def assess(raw):
    calendar, data = panels(raw)
    all_metrics, all_gains = [], []
    cutoffs = [int(len(calendar) * f) for f in WINDOWS] + [len(calendar)]
    for window, (left, right) in enumerate(zip(cutoffs[:-1], cutoffs[1:], strict=True), 1):
        start_day, end_day = calendar[left], calendar[right - 1]
        train = data.loc[data.index < start_day]
        test = data.loc[(data.index >= start_day) & (data.index <= end_day)]
        eligible = [w for w in WELLS if train.produtor.eq(w).sum() >= 60 and test.produtor.eq(w).sum() >= 30]
        for w in set(WELLS) - set(eligible):
            all_gains.append({"janela": window, "produtor": w, "n_treino": train.produtor.eq(w).sum(),
                              "n_teste": test.produtor.eq(w).sum(), "status": "amostra_insuficiente"})
        train = train.loc[train.produtor.isin(eligible)]
        test = test.loc[test.produtor.isin(eligible)]
        rng = np.random.default_rng(420 + window)
        crm = fit_crm(train, eligible)
        no_inj = fit_crm(train, eligible, with_injection=False)
        if crm is None or no_inj is None:
            raise RuntimeError(f"CRM did not converge in window {window}")
        draws = gain_bootstrap(train, eligible, crm, rng)
        # A low bootstrap convergence rate leaves gain/dominance intervals unresolved.
        enough_draws = len(draws) >= int(0.8 * N_BOOT)
        test = test.assign(crm_com_injecao=crm_predict(crm, test, eligible),
                           crm_sem_injecao=crm_predict(no_inj, test, eligible))
        columns = [c for c in data if "_lag" in c] + ["liq_anterior"]
        for i, well in enumerate(eligible):
            tr, te = train.loc[train.produtor.eq(well)], test.loc[test.produtor.eq(well)]
            config = {"n_estimators": 150, "max_depth": 3, "learning_rate": 0.05, "random_state": 42, "n_jobs": 1}
            ml = XGBRegressor(**config).fit(tr[columns], tr.liquido)
            ml_ref = XGBRegressor(**config).fit(tr[["liq_anterior"]], tr.liquido)
            predicted = {"persistencia": te.liq_anterior.to_numpy(), "crm_com_injecao": te.crm_com_injecao.to_numpy(),
                         "crm_sem_injecao": te.crm_sem_injecao.to_numpy(),
                         "xgb_com_injecao": ml.predict(te[columns]),
                         "xgb_sem_injecao": ml_ref.predict(te[["liq_anterior"]])}
            errors = {m: np.maximum(v, 0) - te.liquido.to_numpy() for m, v in predicted.items()}
            sst = np.sum((te.liquido - te.liquido.mean()) ** 2)
            r2 = {m: 1 - np.sum(e ** 2) / sst if sst else np.nan for m, e in errors.items()}
            crm_persist = np.abs(errors["crm_com_injecao"]) - np.abs(errors["persistencia"])
            crm_control = np.abs(errors["crm_com_injecao"]) - np.abs(errors["crm_sem_injecao"])
            xgb_control = np.abs(errors["xgb_com_injecao"]) - np.abs(errors["xgb_sem_injecao"])
            cp = paired_interval(crm_persist, te.index, rng)
            cc = paired_interval(crm_control, te.index, rng)
            xc = paired_interval(xgb_control, te.index, rng)
            contrib = ml.get_booster().predict(DMatrix(te[columns]), pred_contribs=True)
            np.testing.assert_allclose(contrib.sum(axis=1), predicted["xgb_com_injecao"], rtol=1e-5, atol=0.01)
            group_abs = np.abs(contrib[:, :2 * len(LAGS)].reshape(len(te), len(LAGS), 2).sum(axis=1))
            shap_diff = group_abs[:, 0] - group_abs[:, 1]
            si = paired_interval(shap_diff, te.index, rng)
            wil, bi, f4, f5 = crm.reshape(4, len(eligible))[:, i]
            gains = np.quantile(draws[:, :, i], [0.025, 0.975], axis=0) if enough_draws else np.full((2, 2), np.nan)
            gi = np.quantile(draws[:, 0, i] - draws[:, 1, i], [0.025, 0.975]) if enough_draws else [np.nan, np.nan]
            robust = lambda ci: np.isfinite(ci).all() and ci[0] * ci[1] > 0
            if not (r2["crm_com_injecao"] > 0 and cp[1] < 0 and cc[1] < 0):
                status = "crm_sem_ganho_validado"
            elif not xc[1] < 0:
                status = "xgb_sem_ganho_da_injecao"
            elif not (robust(gi) and robust(si)):
                status = "ranking_indeterminado"
            else:
                status = "concorda" if np.sign(gi[0]) == np.sign(si[0]) else "diverge"
            all_gains.append({"janela": window, "produtor": well, "n_treino": len(tr), "n_teste": len(te),
                              "tau_dias": -1 / np.log1p(-wil), "ganho_f4": f4, "ganho_f5": f5,
                              "f4_inf": gains[0, 0], "f4_sup": gains[1, 0],
                              "f5_inf": gains[0, 1], "f5_sup": gains[1, 1],
                              "delta_ganho_inf": gi[0], "delta_ganho_sup": gi[1],
                              "shap_f4": group_abs[:, 0].mean(), "shap_f5": group_abs[:, 1].mean(),
                              "delta_shap_inf": si[0], "delta_shap_sup": si[1],
                              "boot_ganhos_validos": len(draws), "status": status})
            for name, err in errors.items():
                base = {"crm_com_injecao": (crm_persist.mean(), *cp, crm_control.mean(), *cc),
                        "xgb_com_injecao": (np.abs(err).mean() - np.abs(errors["persistencia"]).mean(),
                                            np.nan, np.nan, xgb_control.mean(), *xc)}
                delta, lo, hi, d_inj, i_lo, i_hi = base.get(name, (np.nan,) * 6)
                all_metrics.append({"janela": window, "produtor": well, "inicio_teste": start_day.date(),
                                    "fim_teste": end_day.date(), "modelo": name, "n_treino": len(tr), "n_teste": len(te),
                                    "mae": np.abs(err).mean(), "rmse": np.sqrt(np.mean(err ** 2)), "r2": r2[name],
                                    "delta_mae_persistencia": delta, "ic_persist_inf": lo, "ic_persist_sup": hi,
                                    "delta_mae_sem_injecao": d_inj, "ic_injecao_inf": i_lo, "ic_injecao_sup": i_hi})
        print(f"Window {window}: {len(eligible)} producers, {len(draws)}/{N_BOOT} converged bootstrap fits", flush=True)
    return pd.DataFrame(all_metrics), pd.DataFrame(all_gains)


def plot(metrics):
    models = metrics.loc[metrics.modelo.eq("crm_com_injecao")].copy()
    x = np.arange(len(models))
    fig, ax = plt.subplots(figsize=(9.1, 3.3))
    delta = models.delta_mae_persistencia
    err = np.vstack([delta - models.ic_persist_inf, models.ic_persist_sup - delta])
    ax.errorbar(x, delta, yerr=np.maximum(err, 0), fmt="o", color="#285477", capsize=3)
    ax.axhline(0, color="#5c6266", lw=1)
    ax.set_ylabel("CRM − persistence MAE (m³/d)")
    ax.set_xticks(x, [f"{w.removeprefix('15/9-')}\nW{win}" for w, win in zip(models.produtor, models.janela)])
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    output = D3 / "results" / "figuras"
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / "validacao_crm_temporal.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    raw = pd.read_excel(DATA, sheet_name="Daily Production Data")
    raw["DATEPRD"] = pd.to_datetime(raw.DATEPRD)
    metrics, gains = assess(raw)
    output = D3 / "results" / "tabelas"
    output.mkdir(parents=True, exist_ok=True)
    metrics.round(6).to_csv(output / "validacao_crm_temporal.csv", index=False)
    gains.sort_values(["janela", "produtor"]).round(6).to_csv(output / "validacao_crm_shap.csv", index=False)
    plot(metrics)
