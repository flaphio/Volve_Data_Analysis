"""Compare persistence, hyperbolic Arps and causal XGBoost on retained records."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from xgboost import XGBRegressor

from redes_revisao import prever_redes, treinar_redes


D2 = Path(__file__).resolve().parent
DATA = D2.parent / "dados" / "Volve production data.xlsx"
WELLS = ["F-1 C", "F-11 H", "F-12 H", "F-14 H", "F-15 D"]
HORIZONS = [1, 7, 15, 30, 45, 60]
TRAIN_FRACTIONS = (0.6, 0.7, 0.8)
OPS = ["ON_STREAM_HRS", "AVG_DOWNHOLE_PRESSURE", "AVG_DOWNHOLE_TEMPERATURE",
       "AVG_WHP_P", "AVG_CHOKE_SIZE_P"]
OIL = "BORE_OIL_VOL"


def arps(t, qi, decline, b):
    return qi / (1.0 + b * decline * t) ** (1.0 / b)


def preparar(base, well):
    dado = base.loc[base.WELL_BORE_CODE.eq(f"NO 15/9-{well}") & base[OIL].gt(0)]
    dado = dado.sort_values("DATEPRD").reset_index(drop=True)
    oil = dado[OIL]
    feats = pd.DataFrame({"registro": np.arange(len(dado))})
    for lag in (1, 7, 30):
        feats[f"lag_{lag}"] = oil.shift(lag)
    rolling = oil.shift(1).rolling(7)
    feats["mean_7"], feats["std_7"] = rolling.mean(), rolling.std()
    operacao = dado[OPS].ffill()
    feats[OPS] = operacao.shift(1)
    return feats, oil.to_numpy(), dado.DATEPRD.to_numpy(), operacao


def calcular(base, well, train_fraction):
    feats, oil, dates, operacao = preparar(base, well)
    # The first 30 records supply lag history. The last 20% of eligible rows are the test.
    cut = 30 + int((len(oil) - 30) * train_fraction)
    end = min(len(oil), cut + (len(oil) - 30 - int((len(oil) - 30) * 0.8)))
    if cut <= 30 or end == cut:
        raise ValueError(f"Insufficient history for {well}: {len(oil)} rows")
    model = XGBRegressor(n_estimators=150, learning_rate=0.05, max_depth=4,
                         random_state=42, n_jobs=2).fit(feats.iloc[30:cut], oil[30:cut])
    if well == "F-1 C":
        medianas = operacao.iloc[:cut].median().fillna(0.0)
        common_inputs = np.column_stack([oil, operacao.fillna(medianas).to_numpy()])
        redes = treinar_redes(common_inputs, cut)
    t = (dates - dates[0]) / np.timedelta64(1, "D")
    coeff, _ = curve_fit(arps, t[30:cut], oil[30:cut], p0=[oil[30], 0.002, 0.5],
                         bounds=([0, 0, 1e-6], [np.inf, 1.0, 1.0]))
    rows = []
    for horizon in HORIZONS:
        starts = np.arange(cut, end - horizon + 1, 5)
        if not len(starts):
            continue
        target = oil[starts[:, None] + np.arange(horizon)]
        persistent = np.broadcast_to(oil[starts - 1, None], target.shape)
        # A future target date is unavailable on the retained-record axis; advance by one day per step.
        physical = arps(t[starts - 1, None] + np.arange(1, horizon + 1), *coeff)
        operational = feats.iloc[starts][OPS].to_numpy()
        histories = oil[starts[:, None] + np.arange(-30, 0)].copy()
        predictions = []
        for step in range(horizon):
            values = np.column_stack([starts + step, histories[:, -1], histories[:, -7],
                histories[:, -30], histories[:, -7:].mean(axis=1), histories[:, -7:].std(axis=1, ddof=1), operational])
            pred = model.predict(pd.DataFrame(values, columns=feats.columns)).clip(min=0)
            histories = np.column_stack([histories[:, 1:], pred])
            predictions.append(pred)
        baseline = np.sqrt(((persistent - target) ** 2).mean(axis=1))
        block = max(2, int(np.ceil(horizon / 5)))
        n = len(starts)
        sample = None
        if n >= 3 * block:
            rng = np.random.default_rng(42)
            indices = rng.integers(0, n - block + 1, size=(2000, int(np.ceil(n / block))))
            sample = (indices[:, :, None] + np.arange(block)).reshape(2000, -1)[:, :n]
        previsoes = [("persistencia", persistent), ("arps_hiperbolico", physical),
                     ("xgboost_operacao_fixa", np.stack(predictions, axis=1))]
        if well == "F-1 C":
            previsoes.extend(prever_redes(*redes, starts, horizon))
        for label, pred in previsoes:
            error = pred - target
            rmse_origin = np.sqrt((error ** 2).mean(axis=1))
            paired = rmse_origin - baseline
            lo, hi = (np.quantile(paired[sample].mean(axis=1), [0.025, 0.975])
                      if sample is not None and label != "persistencia" else (np.nan, np.nan))
            rows.append({"poco": well, "horizonte_registros": horizon, "origens": len(starts),
                         "modelo": label, "fracao_treino": train_fraction,
                         "rmse_medio_por_origem": rmse_origin.mean(),
                         "mae_medio_por_origem": np.abs(error).mean(),
                         "delta_rmse_vs_persistencia": paired.mean(), "ic95_inf": lo, "ic95_sup": hi,
                         "primeira_data_teste": pd.Timestamp(dates[cut]).date(),
                         "ultima_data_teste": pd.Timestamp(dates[end - 1]).date()})
    return rows


if __name__ == "__main__":
    base = pd.read_excel(DATA, sheet_name="Daily Production Data")
    base["DATEPRD"] = pd.to_datetime(base.DATEPRD)
    resultados = pd.DataFrame([row for well in WELLS for fraction in TRAIN_FRACTIONS
                               for row in calcular(base, well, fraction)])
    resultados = resultados.round(3)
    tabela = D2 / "results" / "tabelas" / "revisao_persistencia.csv"
    resultados.to_csv(tabela, index=False)
