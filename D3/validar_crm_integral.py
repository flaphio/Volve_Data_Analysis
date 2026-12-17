"""Calendar-based CRM and prediction on operating days, with a known-truth benchmark."""

from pathlib import Path
from itertools import product

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear, minimize
from scipy.signal import lfilter
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import DMatrix, XGBRegressor

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "dados" / "Volve production data.xlsx"
WELL_COLUMN = "NPD_WELL_BORE_NAME"
INJECTORS = ("15/9-F-4", "15/9-F-5")
WELLS = ("15/9-F-1 C", "15/9-F-11", "15/9-F-12", "15/9-F-14", "15/9-F-15 D")
TAUS = np.array([0.25, 0.5, 1, 2, 4, 7, 14, 28, 56, 112, 224, 448, 730])
SEEDS = (17, 42, 2026)
BLOCK = 28
SCALE = 1000
BASIC = ["last_rate", "mean7", "mean28", "days_since_rate", "hours_previous",
         "bhp_previous", "choke_previous", "whp_previous", "age"]
GROUPS = [[f"{name}_{scale}" for scale in ("lag1", "memory7", "memory28", "memory112")]
          for name in ("F-4", "F-5")]
INJ_FEATURES = GROUPS[0] + GROUPS[1]
RESIDUAL = ["last_minus_mean7", "last_minus_mean28", "prior_change", "bhp_change",
            "choke_change", "hours_previous", "days_since_rate"]
BOOT = 200


def causal_filter(values, tau):
    """At index t, use only the input at t-1 and the earlier state."""
    decay = np.exp(-1 / tau)
    scaled = -np.expm1(-1 / tau)
    values = np.asarray(values)
    prior = np.concatenate([np.zeros_like(values[:1]), values[:-1]], axis=0)
    return lfilter([scaled], [1., -decay], prior, axis=0)


def panel(raw, wells):
    raw = raw.copy()
    raw["DATEPRD"] = pd.to_datetime(raw.DATEPRD)
    cal = pd.date_range(raw.DATEPRD.min(), raw.DATEPRD.max(), freq="D")
    kind = raw.FLOW_KIND.str.lower()
    inject = raw[kind.eq("injection") & raw[WELL_COLUMN].isin(INJECTORS)]
    injection = inject.pivot(index="DATEPRD", columns=WELL_COLUMN, values="BORE_WI_VOL").reindex(
        index=cal, columns=INJECTORS)
    injection = injection.where(injection.ge(0))
    diagnostics = []
    for i, name in enumerate(INJECTORS):
        recorded = inject[inject[WELL_COLUMN].eq(name)]
        d = injection[name]
        diagnostics.append({"poco": name, "tipo": "injetor", "registros": len(recorded),
                            "volume_ausente": recorded.BORE_WI_VOL.isna().sum(),
                            "dias_observados": d.notna().sum(), "zeros_medidos": d.eq(0).sum(),
                            "dias_25h": recorded.ON_STREAM_HRS.eq(25).sum()})
    keep = injection.notna().astype(float).shift(1).rolling(30, min_periods=30).mean().ge(.75).all(axis=1)
    producers = {}
    for name in wells:
        original = raw[kind.eq("production") & raw[WELL_COLUMN].eq(name)].set_index("DATEPRD")
        if original.index.has_duplicates:
            raise ValueError(f"Duplicate daily production records for {name}")
        x = original.reindex(cal)
        h = x.ON_STREAM_HRS
        volume = x.BORE_OIL_VOL + x.BORE_WAT_VOL
        active = h.between(1, 25) & volume.ge(0)
        rate = (24 * volume / h.where(active)).where(active)
        observed = rate.notna()
        before = rate.shift(1)
        last_date = pd.Series(cal, index=cal).where(observed).shift(1).ffill()
        p = x.AVG_DOWNHOLE_PRESSURE.where(active & x.AVG_DOWNHOLE_PRESSURE.gt(0))
        p_previous = p.shift(1).ffill()
        choke = x.AVG_CHOKE_SIZE_P.where(active & x.AVG_CHOKE_SIZE_P.ge(0)).shift(1).ffill()
        whp = x.AVG_WHP_P.where(active & x.AVG_WHP_P.gt(0)).shift(1).ffill()
        initial = rate.first_valid_index()
        idx_days = (cal - initial).days.to_numpy().clip(0, None)
        x = pd.DataFrame({
            "q": rate, "hours": h, "last_rate": before.ffill(),
            "mean7": before.rolling(7, min_periods=1).mean().fillna(before.ffill()),
            "mean28": before.rolling(28, min_periods=1).mean().fillna(before.ffill()),
            "days_since_rate": (pd.Series(cal, index=cal) - last_date).dt.days,
            "hours_previous": h.where(h.between(0, 25)).shift(1).ffill(),
            "bhp_previous": p_previous, "choke_previous": choke, "whp_previous": whp,
            "age": idx_days, "pressure_change": -p.diff().fillna(0.),
            "last_obs_idx": pd.Series(np.arange(len(cal)), index=cal).where(observed).shift(1).ffill(),
            "prev_closed": h.shift(1).eq(0),
            "eligible": keep & observed & before.ffill().notna(),
        }, index=cal)
        producers[name] = x
        diagnostics.append({"poco": name, "tipo": "produtor", "registros": len(original),
                            "dias_observados": observed.sum(), "dias_parada": h.eq(0).sum(),
                            "dias_menos_1h": h.between(0, 1, inclusive="neither").sum(),
                            "dias_1a12h": h.between(1, 12, inclusive="left").sum(),
                            "dias_25h": h.eq(25).sum(), "dias_bhp_valida": p.notna().sum()})
    return cal, injection, producers, pd.DataFrame(diagnostics)


def histories(injection, producers, scenario):
    if scenario == "causal":
        prior_median = injection.expanding().median().shift(1)
        volumes = injection.ffill(limit=7).fillna(prior_median).fillna(0)
    elif scenario == "limite_inferior":
        volumes = injection.fillna(0)
    else:
        raise ValueError(scenario)

    water = volumes.to_numpy()
    states = [causal_filter(water, tau) for tau in TAUS]
    features = np.column_stack([
        state[:, i] for i in range(2)
        for state in [causal_filter(water, tau) for tau in (.25, 7, 28, 112)]
    ])
    crm = {
        well: np.stack([np.column_stack([
            np.ones(len(x)), np.exp(-x.age.to_numpy() / 365.),
            causal_filter(x.pressure_change.to_numpy(), tau) * 30. / SCALE,
            state / SCALE
        ]) for tau, state in zip(TAUS, states)])
        for well, x in producers.items()
    }
    return crm, pd.DataFrame(features, index=injection.index, columns=INJ_FEATURES)


def linear_bounds(n):
    return (np.r_[0, 0, 0, np.zeros(n - 3)],
            np.r_[np.inf, np.inf, np.inf, np.ones(n - 3)])


def profiled(design, y, train, with_injection):
    width = 5 if with_injection else 3
    x = design[:, train, :width]
    y = y[train] / SCALE
    fits = [lsq_linear(matrix, y, bounds=linear_bounds(width), tol=1e-8).x for matrix in x]
    rmses = np.array([np.sqrt(np.mean((matrix @ b - y)**2)) for matrix, b in zip(x, fits)])
    best = int(np.argmin(rmses))
    near = TAUS[rmses <= rmses[best] * 1.01 + 1e-12]
    return best, fits[best], float(near.min()), float(near.max())


def fit_gains(wells, xs, targets, weights=None):
    """Keep the total gain assigned to the evaluated producers at most one per injector."""
    count = len(wells)
    if weights is None:
        weights = {w: np.ones(len(targets[w])) for w in wells}
    pair = [(xs[w], targets[w], weights[w]) for w in wells]
    normalized = [weights[w] / max(weights[w].sum(), 1) / max(targets[w].var(), .01) / count
                  for w in wells]
    trials = [lsq_linear(x * np.sqrt(wt[:, None]), y * np.sqrt(wt),
                         bounds=linear_bounds(5), tol=1e-7).x
              for (x, y, _), wt in zip(pair, normalized)]
    start = np.array(trials)
    if (start[:, 3:].sum(axis=0) <= 1).all():
        return start
    start[:, 3:] /= np.maximum(start[:, 3:].sum(axis=0), 1)

    def loss(params):
        matrix = params.reshape(count, 5)
        errors = [x @ b - y for (x, y, _), b in zip(pair, matrix)]
        return sum(np.dot(w, e * e) for w, e in zip(normalized, errors)), np.concatenate(
            [2 * xx.T @ (w * e) for (xx, _, _), w, e in zip(pair, normalized, errors)]
        )

    restrict = np.zeros((2, count, 5))
    restrict[0, :, 3] = 1
    restrict[1, :, 4] = 1
    restrict = restrict.reshape(2, -1)
    bounds = [(0., None)] * 3 + [(0., 1.)] * 2
    r = minimize(loss, start.ravel(), jac=True, bounds=bounds * count,
                 constraints=[{"type": "ineq", "fun": lambda p: 1 - restrict @ p,
                               "jac": lambda p: -restrict}], method="SLSQP",
                 options={"maxiter": 150, "ftol": 1e-9})
    if not r.success or (restrict @ r.x > 1 + 1e-6).any():
        raise RuntimeError(f"Joint CRM fit failed: {r.message}")
    return r.x.reshape(count, 5)


def bootstrap_gains(wells, xs, ys, dates, rng):
    first = min(d.min() for d in dates.values())
    ids = {w: ((dates[w] - first).days // BLOCK).to_numpy() for w in wells}
    n = max(max(i) for i in ids.values()) + 1
    sims = []
    for draw in rng.multinomial(n, np.full(n, 1 / n), size=BOOT):
        weights = {w: draw[ids[w]] for w in wells}
        if min(weights[w].sum() for w in wells) > 0:
            try:
                sims.append(fit_gains(wells, xs, ys, weights)[:, 3:])
            except RuntimeError:
                continue
    return np.asarray(sims)


def paired_upper(diff, dates, rng):
    ids = ((dates - dates.min()).days // BLOCK).to_numpy()
    blocks = np.unique(ids)
    if len(blocks) < 4:
        return np.nan
    group = ids == blocks[:, None]
    boot = rng.multinomial(len(blocks), np.full(len(blocks), 1 / len(blocks)), size=2000)
    return np.quantile(boot @ (group @ diff) / (boot @ group.sum(axis=1)), .975)


def dominant(gains, minimum=0.0):
    if max(gains) <= minimum or np.isclose(gains[0], gains[1], atol=1e-7, rtol=1e-4):
        return "indeterminado"
    return ("F-4", "F-5")[int(gains[1] > gains[0])]


def explain(model, full, test_index, test, y, p, lo, hi, seed):
    per_feature = model.get_booster().predict(DMatrix(test), pred_contribs=True)
    np.testing.assert_allclose(per_feature.sum(axis=1), p, atol=.025, rtol=2e-5)
    columns = test.columns.tolist()
    arrays = [np.abs(per_feature[:, [columns.index(c) for c in group]].sum(axis=1)) for group in GROUPS]
    shap = [a.mean() for a in arrays]
    horizon = hi - lo
    shifts = np.arange(BLOCK, horizon - BLOCK + 1, BLOCK)
    rng = np.random.default_rng(seed)
    shifts = rng.permutation(shifts)[:16]
    permute = []
    abs_base = np.abs(p.clip(0, None) - y).mean()
    for group in GROUPS:
        changes = []
        moved = test.copy()
        for offset in shifts:
            moved.loc[:, group] = full.iloc[lo + (test_index - lo + offset) % horizon][group].to_numpy()
            changes.append(np.abs(model.predict(moved).clip(0, None) - y).mean() - abs_base)
        permute.append(float(np.mean(changes)) if changes else np.nan)
    return {"shap_f4": shap[0], "shap_f5": shap[1], "shap_top": dominant(shap),
            "perm_f4": permute[0], "perm_f5": permute[1], "perm_top": dominant(permute)}


def adjustment(rates, prior, design, tr, te):
    """Select how much to adjust persistence in the last fifth of training."""
    cut = int(len(tr) * .8)
    inner, valid = tr[:cut], tr[cut:]
    scales = np.array([0., .15, .4, .7, 1.])
    model = make_pipeline(StandardScaler(), Ridge(alpha=30.))
    delta = rates - prior
    model.fit(design.iloc[inner], delta[inner])
    estimate = model.predict(design.iloc[valid])
    loss = np.mean(np.abs(prior[valid, None] + estimate[:, None] * scales - rates[valid, None]), axis=0)
    strength = scales[np.argmin(loss)]
    model.fit(design.iloc[tr], delta[tr])
    return prior[te] + strength * model.predict(design.iloc[te])


def evaluate(raw, wells, fractions, scenarios, *, synthetic=False):
    cal, injection, producers, coverage = panel(raw, wells)
    metrics, crm_rows, ranks, windows = [], [], [], []
    cuts = [round(len(cal) * x) for x in fractions] + [len(cal)]
    for scenario, min_hours in scenarios:
        matrices, features = histories(injection, producers, scenario)
        for number, (lo, hi) in enumerate(zip(cuts[:-1], cuts[1:]), 1):
            rng = np.random.default_rng(7_320 + number)
            date_train, date_test = {}, {}
            for w, t in producers.items():
                valid = np.flatnonzero((t.eligible & t.hours.ge(min_hours)).to_numpy())
                train = valid[valid < lo]
                test = valid[(valid >= lo) & (valid < hi)]
                windows.append({"janela": number, "poco": w, "politica": scenario, "min_horas": min_hours,
                                "inicio_teste": cal[lo].date(), "fim_teste": cal[hi-1].date(),
                                "n_treino": len(train), "n_teste": len(test),
                                "elegivel": len(train) >= 120 and len(test) >= 45})
                if len(train) >= 120 and len(test) >= 45:
                    date_train[w], date_test[w] = train, test
            eligible = list(date_train)
            if not eligible:
                continue
            models, xs, ys, dates = {}, {}, {}, {}
            for w in eligible:
                t = producers[w]
                y = t.q.to_numpy()
                tr = date_train[w]
                m = matrices[w]
                m_best, m_coefs, tau_low, tau_high = profiled(m, y, tr, True)
                ref_best, ref_coefs, *_ = profiled(m, y, tr, False)
                xs[w], ys[w], dates[w] = m[m_best, tr], y[tr] / SCALE, cal[tr]
                models[w] = m_best, m_coefs, ref_best, ref_coefs, tau_low, tau_high
            fit = fit_gains(eligible, xs, ys)
            draws = (bootstrap_gains(eligible, xs, ys, dates, rng)
                     if not synthetic and scenario == "causal" and min_hours == 1 else np.empty((0, len(eligible), 2)))
            for j, w in enumerate(eligible):
                t = producers[w]
                tr, te = date_train[w], date_test[w]
                m_best, _, ref_best, co_no, tau_low, tau_high = models[w]
                m = matrices[w]
                y_train, y = t.q.iloc[tr].to_numpy(), t.q.iloc[te].to_numpy()
                persist = t.last_rate.iloc[te].to_numpy()
                free = (m[m_best, te] @ fit[j]) * SCALE
                control = (m[ref_best, te, :3] @ co_no) * SCALE
                x = t[BASIC].join(features)
                x = x.fillna(x.iloc[tr].median()).fillna(0)
                ydiff = np.abs(free.clip(0, None) - y) - np.abs(control.clip(0, None) - y)
                g = fit[j, 3:]
                diffs = draws[:, j, 0] - draws[:, j, 1]
                gi = np.quantile(diffs, [.025, .975]) if len(diffs) >= .8 * BOOT else [np.nan, np.nan]
                elo, ehi = len(tr), len(te)
                base = {"politica": scenario, "min_horas": min_hours, "janela": number, "poco": w,
                        "n_treino": elo, "n_teste": ehi}
                crm_rows.append({**base, "tau": TAUS[m_best], "tau_proximo_min": tau_low,
                                 "tau_proximo_max": tau_high, "ganho_f4": g[0], "ganho_f5": g[1],
                                 "crm_top": dominant(g), "ganho_delta_inf": gi[0], "ganho_delta_sup": gi[1],
                                 "boot_validos": len(diffs), "crm_injecao_ic_sup": paired_upper(ydiff, cal[te], rng)})
                model_predictions = [("persistencia", -1, persist, None),
                                     ("crm_integral", -1, free, control), ("crm_sem_injecao", -1, control, None)]
                for enabled in (False, True):
                    cols = BASIC + (INJ_FEATURES if enabled else [])
                    r = make_pipeline(StandardScaler(), Ridge(alpha=10.)).fit(x.iloc[tr][cols], y_train)
                    ridge = r.predict(x.iloc[te][cols])
                    if not enabled:
                        ridge_no = ridge
                    model_predictions.append(("ridge_inj" if enabled else "ridge_sem_injecao", -1, ridge,
                                              ridge_no if enabled else None))
                if not synthetic:
                    last_idx = t.last_obs_idx.iloc[te].astype(int).to_numpy()
                    crm_ar = persist + free - (m[m_best, last_idx] @ fit[j]) * SCALE
                    crm_ar_no = persist + control - (m[ref_best, last_idx, :3] @ co_no) * SCALE
                    model_predictions.extend([("crm_ancorado", -1, crm_ar, crm_ar_no),
                                              ("crm_ancorado_sem_injecao", -1, crm_ar_no, None)])
                    last = t.last_rate
                    rbase = pd.DataFrame({
                        "last_minus_mean7": last - t.mean7, "last_minus_mean28": last - t.mean28,
                        "prior_change": last.diff(), "bhp_change": t.bhp_previous.diff(),
                        "choke_change": t.choke_previous.diff(), "hours_previous": t.hours_previous,
                        "days_since_rate": t.days_since_rate,
                    }, index=t.index).fillna(0)
                    residual_features = features.diff().fillna(0)
                    residual_no = adjustment(t.q.to_numpy(), last.to_numpy(), rbase[RESIDUAL], tr, te)
                    residual_inj = adjustment(t.q.to_numpy(), last.to_numpy(), rbase.join(residual_features), tr, te)
                    model_predictions.extend([("ridge_residual", -1, residual_inj, residual_no),
                                              ("ridge_residual_sem_injecao", -1, residual_no, None)])
                for seed in SEEDS:
                    p_no = None
                    for enabled in (False, True):
                        cols = BASIC + (INJ_FEATURES if enabled else [])
                        kw = dict(n_estimators=150, max_depth=3, learning_rate=.05,
                                  subsample=.8, colsample_bytree=.85, random_state=seed, n_jobs=1)
                        m_x = XGBRegressor(**kw).fit(x.iloc[tr][cols], y_train)
                        p = m_x.predict(x.iloc[te][cols])
                        if enabled:
                            at = explain(m_x, x, te, x.iloc[te][cols], y, p, lo, hi, seed)
                            ranks.append({**base, "semente_modelo": seed, **at})
                        model_predictions.append(("xgb_inj" if enabled else "xgb_sem_injecao", seed, p, p_no))
                        p_no = p if not enabled else p_no
                mean_y = np.mean(y)
                sst = np.dot(y - mean_y, y - mean_y)
                ep = abs(persist - y)
                for name, seed, p, no in model_predictions:
                    errors = p.clip(0, None) - y
                    d = np.abs(errors) - ep
                    dn = np.abs(errors) - np.abs(no.clip(0, None) - y) if no is not None else None
                    metrics.append({**base, "modelo": name, "semente": seed,
                                    "n_pos_lacuna": int(t.days_since_rate.iloc[te].gt(1).sum()),
                                    "n_pos_parada_medida": int(t.prev_closed.iloc[te].sum()),
                                    "mae": np.abs(errors).mean(), "rmse": np.sqrt(np.mean(errors**2)),
                                    "r2": 1 - np.dot(errors, errors) / sst if sst else np.nan,
                                    "delta_persist": d.mean(), "persist_ic_sup": paired_upper(d, cal[te], rng),
                                    "delta_sem_injecao": dn.mean() if dn is not None else np.nan,
                                    "inj_ic_sup": paired_upper(dn, cal[te], rng) if dn is not None else np.nan})
            print(f"{scenario}/{min_hours:g} h, W{number}: {len(eligible)} producers", flush=True)
    return tuple(pd.DataFrame(x) for x in (metrics, crm_rows, ranks, windows)) + (coverage,)


def known_case(case, seed):
    """Generate independent reservoir responses by daily analytic integration."""
    rng = np.random.default_rng(seed)
    n = 940
    cal = pd.date_range("2010-01-01", periods=n, freq="D")
    wells = ("SYN-P1", "SYN-P2")
    gains = np.array([[.40, .08], [.12, .43]])
    taus = [14., 28.]
    samples = lfilter([1], [1, -.65], rng.normal(size=(n, 2)), axis=0)
    if case == "correlacionados":
        samples[:, 1] = .94 * samples[:, 0] + .34 * samples[:, 1]
    volumes = (1400 + samples * np.array([240, 240 if case != "amplitudes_desiguais" else 960])).clip(0)
    records = []
    for i, w in enumerate(INJECTORS):
        vol = volumes[:, i].copy()
        missing = rng.choice(np.arange(35, n), 27, replace=False)
        vol[missing] = np.nan
        records.append(pd.DataFrame({"DATEPRD": cal, WELL_COLUMN: w, "FLOW_KIND": "injection",
                                     "ON_STREAM_HRS": 24., "BORE_WI_VOL": vol}))
    for i, w in enumerate(wells):
        p = 170 + 8 * rng.normal(size=n)
        coefficients, tau = gains[i], taus[i]
        retained = np.exp(-1. / tau)
        old = 0.
        q = np.zeros(n)
        for t in range(n):
            if t > 1:
                forcing = coefficients @ volumes[t - 1] + 12 * (p[t - 2] - p[t - 1])
                old = old * retained + (1 - retained) * forcing
            q[t] = old + 120 + 270 * np.exp(-t / 365.) + rng.normal(scale=8)
        hours = np.full(n, 24.)
        hours[rng.choice(np.arange(35, n), 57, replace=False)] = 8.
        hours[rng.choice(np.arange(35, n), 24, replace=False)] = 0.
        records.append(pd.DataFrame({"DATEPRD": cal, WELL_COLUMN: w, "FLOW_KIND": "production",
                                     "ON_STREAM_HRS": hours, "BORE_OIL_VOL": .65 * q * hours / 24,
                                     "BORE_WAT_VOL": .35 * q * hours / 24, "AVG_DOWNHOLE_PRESSURE": p,
                                     "AVG_WHP_P": 25., "AVG_CHOKE_SIZE_P": 18.}))
    truth = pd.DataFrame({"poco": wells, "tau_real": taus, "ganho_real_f4": gains[:, 0],
                          "ganho_real_f5": gains[:, 1], "top_real": [dominant(g) for g in gains]})
    return pd.concat(records, ignore_index=True), wells, truth


def synthetic_tests():
    estimates, explanations = [], []
    for case, seed in product(("independentes", "correlacionados", "amplitudes_desiguais"), (101, 202, 303)):
        raw, wells, truth = known_case(case, seed)
        metrics, fits, ranks, _, _ = evaluate(raw, wells, (.6, .8), [("causal", 1)], synthetic=True)
        perf = metrics[metrics.modelo.eq("crm_integral")][["janela", "poco", "r2", "delta_persist",
                                                           "persist_ic_sup", "delta_sem_injecao", "inj_ic_sup"]]
        crm = fits.merge(truth, on="poco").merge(perf, on=["janela", "poco"])
        crm["cenario"], crm["semente_dados"] = case, seed
        ranks = ranks.merge(truth, on="poco")
        ranks["cenario"], ranks["semente_dados"] = case, seed
        estimates.append(crm)
        explanations.append(ranks)
    return pd.concat(estimates, ignore_index=True), pd.concat(explanations, ignore_index=True)


def plot(metrics, synthetic, xai, filename):
    case = metrics[metrics.politica.eq("causal") & metrics.min_horas.eq(1)]
    field = case[case.modelo.eq("crm_ancorado")].sort_values(["janela", "poco"])
    demonstrated = field.r2.gt(0) & field.persist_ic_sup.lt(0) & field.inj_ic_sup.lt(0)
    cf = synthetic.assign(crm=lambda x: x.crm_top.eq(x.top_real)).groupby("cenario").crm.mean()
    xa = xai.assign(shap=lambda x: x.shap_top.eq(x.top_real),
                    permutation=lambda x: x.perm_top.eq(x.top_real)).groupby("cenario")[["shap", "permutation"]].mean()
    fig, axes = plt.subplots(1, 2, figsize=(12.1, 5.2), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    y = np.arange(len(field))
    ax.axvline(0, color="#7a848d", lw=.8)
    ax.scatter(field.delta_persist[~demonstrated], y[~demonstrated], color="#53728b", s=24)
    ax.scatter(field.delta_persist[demonstrated], y[demonstrated], color="#ae5c2b", marker="D",
               label="Positive R² and gain against both controls", s=32)
    ax.scatter(field.persist_ic_sup, y, color="#53728b", marker="|", s=75,
               label="Upper endpoint of paired 95% interval")
    for j, delta, upper in zip(y, field.delta_persist, field.persist_ic_sup):
        if np.isfinite(upper):
            ax.plot([delta, upper], [j, j], lw=.8, color="#7896ad", zorder=0)
    ax.set_yticks(y, [f"{w.removeprefix('15/9-')} / W{i}" for w, i in zip(field.poco, field.janela)], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Anchored CRM minus persistence MAE (m³/d)")
    ax.set_title("Volve: next-day forecast on operating days")
    ax.legend(loc="lower right", fontsize=7)
    ax.grid(axis="x", alpha=.2)
    ax = axes[1]
    summary = pd.concat([cf, xa], axis=1)
    ypos = np.arange(len(summary))
    for j, (key, label, color) in enumerate(zip(summary.columns, ("CRM", "TreeSHAP", "Block permutation"),
                                               ("#315581", "#7799bf", "#d29a44"))):
        ax.barh(ypos + (j - 1) * .23, 100 * summary[key], height=.21, color=color, label=label)
    ax.set_yticks(ypos, ["Unequal amplitudes", "Correlated", "Independent"])
    ax.set_xlim(0, 104)
    ax.set_xlabel("Correct dominant injector (%)")
    ax.set_title("Synthetic tests with known gains")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(axis="x", alpha=.2)
    fig.tight_layout()
    fig.savefig(filename, dpi=300)
    plt.close(fig)


def main():
    impulse = causal_filter(np.array([100., 0., 0., 0.]), 7.)
    weight = 1 - np.exp(-1 / 7.)
    np.testing.assert_allclose(impulse, [0, 100 * weight, 100 * weight * (1 - weight),
                                         100 * weight * (1 - weight)**2])
    raw = pd.read_excel(DATA, sheet_name="Daily Production Data")
    m, c, r, w, o = evaluate(raw, WELLS, (.55, .665, .78, .89),
                             [("causal", 1), ("limite_inferior", 1), ("causal", 12)])
    s, x = synthetic_tests()
    table = HERE / "results" / "tabelas"
    image = HERE / "results" / "figuras"
    table.mkdir(parents=True, exist_ok=True)
    image.mkdir(parents=True, exist_ok=True)
    outputs = {"metricas": m, "ganhos": c, "xai": r, "janelas": w, "operacao": o, "sintetico": s, "sintetico_xai": x}
    for key, frame in outputs.items():
        frame.round(7).to_csv(table / f"crm_integral_{key}.csv", index=False)
    plot(m, s, x, image / "crm_integral_validacao.png")


if __name__ == "__main__":
    main()
