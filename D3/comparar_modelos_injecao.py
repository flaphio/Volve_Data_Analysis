"""Compare injection-only, one-step liquid forecasts with common dates and features."""
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from torch import nn
from xgboost import XGBRegressor

from auditar_injecao import DATA, D3
from sensibilidade_crm import INJECTORS, matrizes


LAGS = [1, 7, 14, 30, 60, 90]


class LSTM(nn.Module):
    def __init__(self):
        super().__init__()
        self.sequence = nn.LSTM(len(INJECTORS), 32, batch_first=True)
        self.output = nn.Linear(32, 1)

    def forward(self, x):
        seq, _ = self.sequence(x)
        return self.output(seq[:, -1]).ravel()


def treinar_lstm(x, y, split):
    torch.manual_seed(42)
    features = torch.as_tensor(x.reshape(len(x), len(LAGS), len(INJECTORS))[:, ::-1].copy(), dtype=torch.float32)
    mu, sigma = y[:split].mean(), y[:split].std()
    target = torch.as_tensor((y - mu) / sigma, dtype=torch.float32)
    model = LSTM()
    opt = torch.optim.Adam(model.parameters(), lr=0.002)
    loss = nn.MSELoss()
    for _ in range(60):
        for idx in torch.randperm(split).split(64):
            opt.zero_grad()
            loss(model(features[idx]), target[idx]).backward()
            opt.step()
    with torch.no_grad():
        return model.eval()(features[split:]).numpy() * sigma + mu


def comparar(inj, prod):
    lagged = pd.concat([inj.shift(k).add_suffix(f"_lag{k}") for k in LAGS], axis=1)
    for well in prod.columns:
        table = lagged.join(prod[well].rename("liquido")).dropna()
        split = int(0.7 * len(table))
        if split < 60 or len(table) - split < 15:
            continue
        features = table.drop(columns="liquido")
        x = StandardScaler().fit(features.iloc[:split]).transform(features)
        y = table.liquido.to_numpy()
        models = {"ridge": Ridge(alpha=1.0),
                  "histgradientboosting": HistGradientBoostingRegressor(random_state=42),
                  "xgboost": XGBRegressor(n_estimators=150, max_depth=3, learning_rate=0.05,
                                          n_jobs=2, random_state=42)}
        forecast = {k: m.fit(x[:split], y[:split]).predict(x[split:]) for k, m in models.items()}
        forecast["lstm"] = treinar_lstm(x, y, split)
        for model, pred in forecast.items():
            observed = y[split:]
            error = np.maximum(pred, 0) - observed
            sst = np.square(observed - observed.mean()).sum()
            yield {"produtor": well, "modelo": model, "treino_n": split, "teste_n": len(observed),
                   "inicio_teste": table.index[split].date(), "rmse": np.sqrt(np.mean(error ** 2)),
                   "mae": np.mean(np.abs(error)), "r2": 1 - np.square(error).sum() / sst if sst else np.nan}


if __name__ == "__main__":
    torch.set_num_threads(2)
    raw = pd.read_excel(DATA, sheet_name="Daily Production Data")
    raw["DATEPRD"] = pd.to_datetime(raw.DATEPRD)
    injection, production, _ = matrizes(raw, "D")
    result = pd.DataFrame(comparar(injection, production)).round(6)
    result.to_csv(D3 / "results" / "tabelas" / "comparacao_modelos_injecao.csv", index=False)
