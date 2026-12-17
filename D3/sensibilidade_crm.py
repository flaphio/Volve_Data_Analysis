"""Chronological CRM sensitivity to resolution, coverage and the lower tau bound."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter

from auditar_injecao import D3, DATA, RATE, WELL


INJECTORS = ["15/9-F-4", "15/9-F-5"]
COVERAGE = 0.8


def matrizes(raw, freq):
    kind = raw.FLOW_KIND.astype("string").str.strip().str.lower()
    injection = raw.loc[kind.eq("injection") & raw[WELL].isin(INJECTORS)]
    qinj = injection.groupby(["DATEPRD", WELL])[RATE].sum(min_count=1).unstack()
    production = raw.loc[kind.eq("production")].assign(
        qliq=lambda d: d.BORE_OIL_VOL + d.BORE_WAT_VOL,
    )
    qprod = production.groupby(["DATEPRD", WELL]).qliq.sum(min_count=1).unstack()
    idx = pd.date_range(min(qinj.index.min(), qprod.index.min()),
                        max(qinj.index.max(), qprod.index.max()), freq="D")
    inj = qinj.reindex(idx)[INJECTORS]
    prod = qprod.reindex(idx)
    if freq == "D":
        return inj, prod, 1.0

    # Average only observed daily rates. Discard periods below the same coverage threshold.
    def agregar(d):
        bins = d.resample(freq)
        count_expected = bins.size()
        return bins.mean().where(bins.count().div(count_expected, axis=0) >= COVERAGE)

    return agregar(inj), agregar(prod), 7.0 if freq == "W-SUN" else 30.4375


def ajustar(inj, prod, dt, tau_min):
    x = inj.to_numpy(float)
    y = prod.to_numpy(float)
    valid = inj.notna().all(axis=1).to_numpy()
    split = int(0.7 * len(inj))
    fit = np.arange(len(inj)) < split
    available = np.isfinite(y) & valid[:, None]
    keep = (available & fit[:, None]).sum(axis=0) >= 12
    y = y[:, keep]
    available = available[:, keep]
    wells = prod.columns[keep]
    if len(wells) == 0:
        raise ValueError("CRM: historical periods with adequate concurrent coverage are insufficient.")
    segments = np.split(np.flatnonzero(valid), np.where(np.diff(np.flatnonzero(valid)) > 1)[0] + 1)
    segments = [z for z in segments if len(z)]
    train = available & fit[:, None]
    scale = np.nanstd(np.where(train, y, np.nan), axis=0)
    scale[scale == 0.0] = 1.0
    size = len(wells)

    def predict(params):
        g = params[:2 * size].reshape(2, size)
        tau = params[2 * size:3 * size]
        b = params[3 * size:] * scale
        output = np.full(y.shape, np.nan)
        for j, value in enumerate(tau):
            alpha = np.exp(-dt / value)
            for indices in segments:
                rates = x[indices]
                z = lfilter([1.0 - alpha], [1.0, -alpha], rates, axis=0,
                            zi=alpha * rates[[0]])[0]
                output[indices, j] = b[j] + z @ g[:, j]
        return output

    def objective(params):
        return np.mean(((predict(params) - y) / scale)[train] ** 2)

    def constraint(params):
        return 1.0 - params[:2 * size].reshape(2, size).sum(axis=1)

    initial_base = np.nanmean(np.where(train, y, np.nan), axis=0) / scale
    bounds = [(0.0, 1.0)] * (2 * size) + [(tau_min, 730.0)] * size + [(None, None)] * size
    fitted = []
    for tau0 in (1.0, 7.0, 30.0, 90.0, 180.0):
        initial = np.r_[np.full(2 * size, 0.05), np.full(size, max(tau0, tau_min)), initial_base]
        result = minimize(objective, initial, method="SLSQP", bounds=bounds,
                          constraints=[{"type": "ineq", "fun": constraint}],
                          options={"maxiter": 400, "ftol": 1e-8})
        if result.success and np.min(constraint(result.x)) >= -1e-6:
            fitted.append(result)
    if not fitted:
        raise RuntimeError("CRM: no converged and feasible fit.")
    params = min(fitted, key=lambda a: a.fun).x
    predicted = predict(params)
    test = available & ~fit[:, None]
    for j, well in enumerate(wells):
        mask = test[:, j]
        yy = y[mask, j]
        errors = yy - predicted[mask, j]
        covariance = np.sum((yy - yy.mean()) ** 2) if len(yy) else 0
        yield {"produtor": well, "obs_treino": int(train[:, j].sum()), "obs_teste": int(mask.sum()),
               "tau_dias": params[2 * size + j], "ganho_f4": params[j], "ganho_f5": params[size + j],
               "rmse_teste": np.sqrt(np.mean(errors ** 2)) if len(yy) else np.nan,
               "r2_teste": 1 - np.sum(errors ** 2) / covariance if covariance > 0 else np.nan}


if __name__ == "__main__":
    data = pd.read_excel(DATA, sheet_name="Daily Production Data")
    data["DATEPRD"] = pd.to_datetime(data.DATEPRD)
    rows = []
    for freq, label in (("D", "diaria"), ("W-SUN", "semanal"), ("ME", "mensal")):
        inj, prod, dt = matrizes(data, freq)
        for lower in (0.25, 1.0):
            rows += [{"resolucao": label, "tau_min_dias": lower, **r} for r in ajustar(inj, prod, dt, lower)]
    output = D3 / "results" / "tabelas" / "sensibilidade_crm.csv"
    pd.DataFrame(rows).round(6).to_csv(output, index=False)
