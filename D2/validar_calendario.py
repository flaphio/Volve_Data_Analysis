"""Daily-calendar forecasts for five Volve oil producers, without future operations."""
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from redes_revisao import HISTORY, prever_redes, treinar_redes
from revisao_persistencia import DATA, D2, HORIZONS, OIL, OPS, WELLS, arps


FRACTIONS = (0.6, 0.7, 0.8)
STRIDE = 5
COLORS = {"persistencia": "#1d292e", "arps_exponencial": "#964c25", "arps_hiperbolico": "#cc7638",
          "ridge": "#8b62a5", "xgboost": "#2564a1", "lstm": "#347654", "tcn": "#178483",
          "hib_arps_xgb": "#708596"}


def calendario(raw, well):
    rows = raw.loc[raw.WELL_BORE_CODE.eq(f"NO 15/9-{well}") & raw.FLOW_KIND.eq("production")]
    daily = rows.set_index("DATEPRD")[[OIL, *OPS]].sort_index().asfreq("D")
    # Missing dates and invalid readings remain missing targets. Recorded zeros remain targets.
    daily[OIL] = daily[OIL].where(daily[OIL].ge(0))
    return daily


def features(hist, ops, elapsed):
    recent = hist[:, -7:]
    return np.column_stack([elapsed, hist[:, -1], hist[:, -7], hist[:, -30],
                            recent.mean(axis=1), recent.std(axis=1, ddof=1), ops])


def benchmark(daily, well, fraction):
    oil = daily[OIL].to_numpy(float)
    observed = np.isfinite(oil)
    cut = HISTORY + int((len(oil) - HISTORY) * fraction)
    test_length = len(oil) - HISTORY - int((len(oil) - HISTORY) * 0.8)
    end = min(cut + test_length, len(oil))
    history = daily[OIL].ffill().fillna(0).to_numpy()
    ops = daily[OPS].ffill()
    ops = ops.fillna(ops.iloc[:cut].median().fillna(0)).to_numpy()
    day = np.arange(len(daily), dtype=float)
    train = np.arange(HISTORY, cut)
    train = train[observed[train] & observed[train - 1]]
    positive = train[oil[train] > 0]

    def exp(t, q, d):
        return q * np.exp(-d * t)

    initial = oil[positive[0]]
    pars_exp, _ = curve_fit(exp, day[positive], oil[positive], p0=[initial, 0.001],
                           bounds=([0, 0], [np.inf, 1]))
    pars_hyp, _ = curve_fit(arps, day[positive], oil[positive], p0=[initial, 0.001, 0.5],
                           bounds=([0, 0, 1e-6], [np.inf, 1, 1]))
    baseline_hyp = arps(day, *pars_hyp)
    idx = np.arange(-HISTORY, 0)
    xtrain = features(history[train[:, None] + idx], ops[train - 1], train)
    models = {
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "xgboost": XGBRegressor(n_estimators=150, learning_rate=0.05, max_depth=4, random_state=42, n_jobs=1),
        "hib_arps_xgb": XGBRegressor(n_estimators=150, learning_rate=0.05, max_depth=4, random_state=42, n_jobs=1),
    }
    for name, model in models.items():
        target = oil[train] - baseline_hyp[train] if name == "hib_arps_xgb" else oil[train]
        model.fit(xtrain, target)

    network_inputs = np.column_stack([history, ops])
    targets = observed.copy()
    targets[1:] &= observed[:-1]
    networks = treinar_redes(network_inputs, cut, observado=targets, epochs=60, batch_size=64, threads=1)

    origins = np.arange(cut, end, STRIDE)
    origins = origins[observed[origins - 1]]
    max_h = max(HORIZONS)
    grid = origins[:, None] + np.arange(max_h)
    # Future dates are known, including targets beyond the test window; only scored cells are read.
    predictions = {"persistencia": np.broadcast_to(oil[origins - 1, None], grid.shape),
                   "arps_exponencial": exp(grid, *pars_exp), "arps_hiperbolico": arps(grid, *pars_hyp)}
    for name, model in models.items():
        past = history[origins[:, None] + idx].copy()
        fixed_ops = ops[origins - 1]
        preds = np.empty(grid.shape)
        for step in range(max_h):
            future = grid[:, step]
            forecast = model.predict(features(past, fixed_ops, future))
            if name == "hib_arps_xgb":
                forecast += arps(future, *pars_hyp)
            preds[:, step] = np.maximum(forecast, 0)
            past = np.column_stack([past[:, 1:], preds[:, step]])
        predictions[name] = preds
    for name, prediction in prever_redes(*networks, origins, max_h):
        predictions[name.split("_", 1)[0]] = prediction

    rows = []
    for horizon in HORIZONS:
        eligible = grid[:, horizon - 1] < end
        dates = grid[eligible, :horizon]
        if dates.size == 0:
            continue
        actual = oil[dates]
        interval = (daily.index[cut].date(), daily.index[end - 1].date())
        for name, values in predictions.items():
            for start, dy, actual_y, prediction in zip(origins[eligible], dates[:, -1], actual,
                                                       values[eligible, :horizon], strict=True):
                if not observed[dy]:
                    continue
                error = prediction - actual_y
                rows.append((well, fraction, *interval, daily.index[start - 1].date(), daily.index[dy].date(),
                             horizon, name, actual_y[-1], prediction[-1],
                             np.sqrt(np.nanmean(error ** 2)), np.isfinite(actual_y).sum()))
    print(f"{well} ({fraction:.0%}): {len(rows):,} predictions", flush=True)
    return rows


def run_well(args):
    well, daily = args
    return [row for fraction in FRACTIONS for row in benchmark(daily, well, fraction)]


def interval(delta, days, horizon):
    # Form blocks by elapsed calendar time, not by the number of non-missing scored rows.
    duration = max(15, horizon)
    if len(days) < 12 or (days[-1] - days[0]).days + STRIDE < 3 * duration:
        return np.nan, np.nan
    ends = np.searchsorted(days, days + pd.to_timedelta(duration, unit="D"), side="left")
    choices = np.flatnonzero(days + pd.to_timedelta(duration - STRIDE, unit="D") <= days[-1])
    if len(choices) < 6:
        return np.nan, np.nan
    rng = np.random.default_rng(42)
    rnd = rng.choice(choices, size=(2000, int(np.ceil(len(delta) / (duration / STRIDE))) + 4))
    means = []
    for draw in rnd:
        sample = np.concatenate([delta[i:ends[i]] for i in draw])
        if len(sample) >= len(delta):
            means.append(sample[:len(delta)].mean())
    return np.quantile(means, [0.025, 0.975]) if len(means) >= 1000 else (np.nan, np.nan)


def summarize(predictions):
    keys = ["poco", "fracao_treino", "horizonte_dias"]
    predictions["erro_abs"] = (predictions.previsto - predictions.observado).abs()
    rows = []
    for k, group in predictions.groupby(keys, sort=True):
        errors = group.pivot(index="data_alvo", columns="modelo", values="erro_abs").sort_index()
        baseline = errors.persistencia.to_numpy()
        n_zero = int(group.loc[group.modelo.eq("persistencia"), "observado"].eq(0).sum())
        trajectory = group.groupby("modelo").rmse_trajetoria.mean()
        for model in errors:
            e = errors[model].to_numpy()
            delta = e - baseline
            lo, hi = (np.nan, np.nan) if model == "persistencia" else interval(delta, errors.index, k[-1])
            arps_contrasts = []
            for physical in ("arps_exponencial", "arps_hiperbolico"):
                paired = e - errors[physical].to_numpy()
                arps_ci = (np.nan, np.nan) if model == physical else interval(paired, errors.index, k[-1])
                arps_contrasts.extend([paired.mean(), *arps_ci])
            rows.append((*k, model, len(e), n_zero, e.mean(), np.sqrt(np.mean(e ** 2)), trajectory[model],
                         delta.mean(), lo, hi, *arps_contrasts))
    return pd.DataFrame(rows, columns=[*keys, "modelo", "n_origens", "n_alvos_zero", "mae_alvo", "rmse_alvo",
                                       "rmse_medio_trajetoria", "delta_mae_persistencia", "ic95_inf", "ic95_sup",
                                       "delta_mae_arps_exp", "ic_arps_exp_inf", "ic_arps_exp_sup",
                                       "delta_mae_arps_hip", "ic_arps_hip_inf", "ic_arps_hip_sup"])


def plot(summary):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6), sharex=True)
    for well, ax in zip(WELLS, axes.flat):
        subset = summary.loc[summary.poco.eq(well) & summary.fracao_treino.eq(0.8)]
        for model, group in subset.groupby("modelo"):
            ax.plot(group.horizonte_dias, group.mae_alvo, marker="o", markersize=3,
                    color=COLORS[model], label=model.replace("_", " "))
        ax.set_title(well)
        ax.grid(alpha=0.2)
    axes.flat[-1].axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="center", bbox_to_anchor=(0.835, 0.29), frameon=False, fontsize=9)
    fig.supxlabel("Forecast horizon (calendar days)")
    fig.supylabel("Target-day MAE (m³/d)")
    fig.tight_layout()
    output = D2 / "results" / "figuras"
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / "validacao_calendario.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    raw = pd.read_excel(DATA, sheet_name="Daily Production Data")
    raw["DATEPRD"] = pd.to_datetime(raw.DATEPRD)
    panels = [(well, calendario(raw, well)) for well in WELLS]
    workers = 4
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = [row for results in pool.map(run_well, panels) for row in results]
    cols = ["poco", "fracao_treino", "inicio_teste", "fim_teste", "origem", "data_alvo", "horizonte_dias",
            "modelo", "observado", "previsto", "rmse_trajetoria", "n_dias_observados"]
    preds = pd.DataFrame(rows, columns=cols)
    preds["data_alvo"] = pd.to_datetime(preds.data_alvo)
    output = D2 / "results" / "tabelas"
    output.mkdir(parents=True, exist_ok=True)
    summary = summarize(preds)
    summary.round(4).to_csv(output / "validacao_calendario.csv", index=False)
    precision = {c: 5 for c in ("observado", "previsto", "rmse_trajetoria")}
    preds.round(precision).to_csv(output / "previsoes_calendario.csv.gz", index=False,
                                 compression={"method": "gzip", "mtime": 0})
    pd.DataFrame([{"poco": well, "dias": len(d), "dias_observados": d[OIL].count(),
                   "dias_zero": d[OIL].eq(0).sum(), "inicio": d.index.min().date(),
                   "fim": d.index.max().date()} for well, d in panels]).to_csv(output / "cobertura_calendario.csv", index=False)
    plot(summary)
