"""11b CNN 1D em profundidade: mesmo protocolo da LSTM do notebook 11.

- Entrada: as mesmas 8 variáveis dos últimos 20 m (40 bins) do mesmo trecho contínuo, sem a ROP passada.
- Rede: duas convoluções 1D (32 filtros, núcleo 5, a segunda com dilatação 2), média global na janela
  junto com o bin atual, e uma camada densa. Alvo ln(ROP), perda L1, Adam, 25 épocas fixas.
- Predição limitada a 0,5-150 m/h, a faixa dos filtros físicos da base: sem isso a ReLU extrapola e
  algumas janelas passam de 1.000 m/h em slots de fora (F-12, F-10).
- Ensemble de 3 sementes; treino inteiro para os testes e um slot de fora por vez dentro do treino.

Saídas: dados/pred_cnn.csv.gz e results/tabelas/cnn_metricas.csv.
Uso, dentro de D1/notebooks: python 11b_cnn1d.py   (cerca de 5 min em 2 núcleos)
"""
from pathlib import Path
import time
import numpy as np
import pandas as pd
import torch
from torch import nn

D1 = Path(__file__).resolve().parent.parent
DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
ORDEM = ["treino", "teste_comum", "novo_regime"]
torch.set_num_threads(2)

by = pd.read_csv(DADOS / "pred_by.csv.gz")
base = pd.read_csv(DADOS / "base_d1.csv.gz")[["wellbore", "prof", "WOB", "RPM_broca", "TQ", "FLOW", "bit_in"]]
df = by.merge(base, on=["wellbore", "prof"], how="left").sort_values(["wellbore", "prof"]).reset_index(drop=True)
df.loc[df.poco == "F-9", "TQ"] = np.nan
df["rop_controlada"] = df.rop_controlada.astype(bool)
ENT = ["prof", "WOB", "RPM_broca", "TQ", "FLOW", "ECD_uso", "bit_in", "pp_emw"]
eh_treino = ((df.papel_d1 == "treino") & ~df.rop_controlada).to_numpy()

L = 40   # mesma janela da LSTM
novo = (df.wellbore != df.wellbore.shift()) | (df.prof.diff() > 1.0)
trecho = novo.cumsum()
pos = df.groupby(trecho).cumcount().to_numpy()
i = np.arange(len(df))
JANELA = np.stack([np.maximum(i - (L - 1 - o), i - pos) for o in range(L)], axis=1)


class CNN1D(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.conv = nn.Sequential(nn.Conv1d(n, 32, 5, padding=2), nn.ReLU(),
                                  nn.Conv1d(32, 32, 5, padding=4, dilation=2), nn.ReLU())
        self.f = nn.Sequential(nn.Dropout(0.1), nn.Linear(64, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, x):                      # x: (lote, 40, 8)
        h = self.conv(x.transpose(1, 2))        # (lote, 32, 40)
        z = torch.cat([h.mean(-1), h[:, :, -1]], dim=1)   # média da janela e posição atual
        return self.f(z).squeeze(-1)


def preparar(idx_treino):
    med = df.loc[idx_treino, ENT].median()
    Xf = df[ENT].fillna(med)
    mu, sd = Xf.loc[idx_treino].mean(), Xf.loc[idx_treino].std()
    return torch.tensor(((Xf - mu) / sd).to_numpy(np.float32))


def treinar_prever(idx_treino, idx_prev, semente, epocas=25):
    torch.manual_seed(semente); np.random.seed(semente)
    Xn = preparar(idx_treino)
    y = torch.tensor(np.log(df.ROP.to_numpy(np.float32)))
    m = CNN1D(len(ENT))
    opt = torch.optim.Adam(m.parameters(), lr=1e-3, weight_decay=1e-4)
    perda = nn.L1Loss()
    tr = np.asarray(idx_treino)
    for _ in range(epocas):
        m.train()
        for b in np.array_split(np.random.permutation(tr), max(1, len(tr) // 256)):
            opt.zero_grad(); l = perda(m(Xn[JANELA[b]]), y[b]); l.backward(); opt.step()
    m.eval()
    with torch.no_grad():
        out = np.concatenate([m(Xn[JANELA[b]]).numpy()
                              for b in np.array_split(np.asarray(idx_prev), max(1, len(idx_prev) // 4096))])
    # a ReLU extrapola sem limite e exp() amplifica; limita à faixa física usada na base (0,5 a 150 m/h)
    return np.clip(np.exp(out), 0.5, 150.0)


SEMENTES = [0, 1, 2]
idx_tr = np.where(eh_treino)[0]
t0 = time.time()
P = np.stack([treinar_prever(idx_tr, i, s) for s in SEMENTES])
df["CNN"], df["CNN_dp"] = P.mean(0), P.std(0)
df["CNN_oof"] = df["CNN"]
for s in df.loc[idx_tr, "slot"].unique():
    fora = np.where((df.papel_d1 == "treino") & (df.slot == s))[0]
    dentro = idx_tr[df.loc[idx_tr, "slot"].to_numpy() != s]
    df.loc[fora, "CNN_oof"] = np.mean([treinar_prever(dentro, fora, sd) for sd in SEMENTES], axis=0)
    print(f"slot {s} pronto ({time.time() - t0:.0f} s)")
df[["wellbore", "prof", "CNN", "CNN_dp", "CNN_oof"]].to_csv(DADOS / "pred_cnn.csv.gz", index=False)

linhas = []
for amostra, g0 in [("sem ROP controlada", df[~df.rop_controlada]), ("todos", df)]:
    for papel in ORDEM:
        g = g0[g0.papel_d1 == papel]
        p = g["CNN_oof" if papel == "treino" else "CNN"]
        e = np.abs(g.ROP - p)
        linhas.append({"amostra": amostra, "conjunto": papel, "modelo": "CNN1D", "MAE": e.mean(),
                       "RMSE": np.sqrt((e ** 2).mean()), "MAPE": 100 * (e / g.ROP).mean(),
                       "WMAPE": 100 * e.sum() / g.ROP.sum(), "n": len(g)})
res = pd.DataFrame(linhas)
res.to_csv(TAB / "cnn_metricas.csv", index=False)
print(res.round(2).to_string(index=False))
