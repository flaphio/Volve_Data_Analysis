"""11c Parada antecipada para MLP, LSTM e CNN 1D (teste de sensibilidade pedido na auditoria SPE do D1).
Mesmo protocolo dos notebooks 11 e 11b, com uma mudança: o número de épocas não é fixo. Em cada ajuste
(treino inteiro, ou treino sem o slot de fora), o slot com mais bins do conjunto de ajuste fica de fora só
para monitorar o MAE, e guarda-se o estado da melhor época (paciência 5, até 80 épocas na MLP e 40 nas outras).
Os testes nunca entram na escolha. Resultado (16/12/2026): a melhor época foi 1 a 5 na maior parte dos ajustes;
MAE na validação 24,50 (MLP), 38,82 (CNN 1D) e 16,43 m/h (LSTM), sem mudar a escolha do XGBoost (15,88).
Uso, dentro de D1/notebooks:  python 11c_parada_antecipada.py .. MLP LSTM CNN
Saídas: dados/pred_<modelo>_es_ckpt.csv.gz e results/tabelas/es_ckpt_epocas_<modelo>.csv e es_ckpt_metricas_<MODELO>.csv."""
from pathlib import Path
import sys, time
import numpy as np, pandas as pd, torch
from torch import nn
D1 = Path(sys.argv[1]); DADOS, TAB = D1 / "dados", D1 / "results" / "tabelas"
ORDEM = ["treino", "teste_comum", "novo_regime"]; torch.set_num_threads(2)
by = pd.read_csv(DADOS / "pred_by.csv.gz")
base = pd.read_csv(DADOS / "base_d1.csv.gz")[["wellbore", "prof", "WOB", "RPM_broca", "TQ", "FLOW", "bit_in"]]
df = by.merge(base, on=["wellbore", "prof"], how="left").sort_values(["wellbore", "prof"]).reset_index(drop=True)
df.loc[df.poco == "F-9", "TQ"] = np.nan
df["rop_controlada"] = df.rop_controlada.astype(bool)
ENT = ["prof", "WOB", "RPM_broca", "TQ", "FLOW", "ECD_uso", "bit_in", "pp_emw"]
eh_treino = ((df.papel_d1 == "treino") & ~df.rop_controlada).to_numpy()
L = 40
novo = (df.wellbore != df.wellbore.shift()) | (df.prof.diff() > 1.0)
trecho = novo.cumsum(); pos = df.groupby(trecho).cumcount().to_numpy(); i = np.arange(len(df))
JANELA = np.stack([np.maximum(i - (L - 1 - o), i - pos) for o in range(L)], axis=1)
SLOT = df.slot.to_numpy()

class MLP(nn.Module):
    def __init__(s, n):
        super().__init__(); s.f = nn.Sequential(nn.Linear(n, 64), nn.ReLU(), nn.Dropout(0.1), nn.Linear(64, 64), nn.ReLU(), nn.Dropout(0.1), nn.Linear(64, 1))
    def forward(s, x): return s.f(x[:, -1, :]).squeeze(-1)
class LSTM(nn.Module):
    def __init__(s, n):
        super().__init__(); s.lstm = nn.LSTM(n, 32, batch_first=True); s.f = nn.Sequential(nn.Dropout(0.1), nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))
    def forward(s, x): h, _ = s.lstm(x); return s.f(h[:, -1, :]).squeeze(-1)
class CNN1D(nn.Module):
    def __init__(s, n):
        super().__init__()
        s.conv = nn.Sequential(nn.Conv1d(n, 32, 5, padding=2), nn.ReLU(), nn.Conv1d(32, 32, 5, padding=4, dilation=2), nn.ReLU())
        s.f = nn.Sequential(nn.Dropout(0.1), nn.Linear(64, 16), nn.ReLU(), nn.Linear(16, 1))
    def forward(s, x):
        h = s.conv(x.transpose(1, 2)); return s.f(torch.cat([h.mean(-1), h[:, :, -1]], 1)).squeeze(-1)
CLASSE = {"MLP": MLP, "LSTM": LSTM, "CNN": CNN1D}
MAXEP = {"MLP": 80, "LSTM": 40, "CNN": 40}; PACIENCIA = 5
y_all = torch.tensor(np.log(df.ROP.to_numpy(np.float32)))

def preparar(idx):
    med = df.loc[idx, ENT].median(); Xf = df[ENT].fillna(med)
    mu, sd = Xf.loc[idx].mean(), Xf.loc[idx].std()
    return torch.tensor(((Xf - mu) / sd).to_numpy(np.float32))

def jan(nome): return JANELA[:, -1:] if nome == "MLP" else JANELA

def prever(m, Xn, J, idx, nome):
    m.eval()
    with torch.no_grad():
        out = np.concatenate([m(Xn[J[b]]).numpy() for b in np.array_split(np.asarray(idx), max(1, len(idx) // 4096))])
    p = np.exp(out)
    return np.clip(p, 0.5, 150.0) if nome == "CNN" else p

def epoca(m, opt, Xn, J, tr):
    perda = nn.L1Loss(); m.train()
    for b in np.array_split(np.random.permutation(tr), max(1, len(tr) // 256)):
        opt.zero_grad(); l = perda(m(Xn[J[b]]), y_all[b]); l.backward(); opt.step()

def treinar_prever(nome, idx_ajuste, idx_prev, semente, log, contexto):
    """Parada antecipada com restauração do melhor estado: um slot do conjunto de ajuste (o de mais bins)
    fica de fora só para monitorar o MAE; guarda-se o estado da melhor época (paciência 5)."""
    import copy
    slots = pd.Series(SLOT[idx_ajuste]).value_counts(); sv = slots.index[0]
    tr = idx_ajuste[SLOT[idx_ajuste] != sv]; va = idx_ajuste[SLOT[idx_ajuste] == sv]
    va = va[~df.rop_controlada.to_numpy()[va]]
    torch.manual_seed(semente); np.random.seed(semente)
    Xn = preparar(tr); J = jan(nome); m = CLASSE[nome](len(ENT))
    opt = torch.optim.Adam(m.parameters(), lr=1e-3, weight_decay=1e-4)
    rop = df.ROP.to_numpy()[va]; melhor, ep_m, sem, estado = np.inf, 0, 0, None
    for ep in range(1, MAXEP[nome] + 1):
        epoca(m, opt, Xn, J, tr)
        mae = np.abs(prever(m, Xn, J, va, nome) - rop).mean()
        if mae < melhor - 1e-4: melhor, ep_m, sem, estado = mae, ep, 0, copy.deepcopy(m.state_dict())
        else:
            sem += 1
            if sem >= PACIENCIA: break
    m.load_state_dict(estado)
    log.append({"modelo": nome, "ajuste": contexto, "semente": semente, "slot_monitor": sv, "epoca": ep_m, "mae_monitor": round(melhor, 2)})
    return prever(m, Xn, J, idx_prev, nome)

SEM = [0, 1, 2]; idx_tr = np.where(eh_treino)[0]; t0 = time.time(); log = []
todos = np.arange(len(df))
for nome in sys.argv[2:] or ["MLP", "LSTM", "CNN"]:
    P = np.stack([treinar_prever(nome, idx_tr, todos, s, log, "treino inteiro") for s in SEM])
    df[nome], df[nome + "_dp"] = P.mean(0), P.std(0); df[nome + "_oof"] = df[nome]
    for s in df.loc[idx_tr, "slot"].unique():
        fora = np.where((df.papel_d1 == "treino") & (df.slot == s))[0]
        dentro = idx_tr[SLOT[idx_tr] != s]
        df.loc[fora, nome + "_oof"] = np.mean([treinar_prever(nome, dentro, fora, sd, log, f"sem {s}") for sd in SEM], 0)
    print(f"{nome} pronto em {time.time() - t0:.0f} s", flush=True)
    df[["wellbore", "prof"] + [c for c in df.columns if c.split("_")[0] in ("MLP", "LSTM", "CNN") and c.split("_")[0] in sys.argv[2:] + ["MLP","LSTM","CNN"] and c in [nome, nome+"_dp", nome+"_oof"]]].to_csv(DADOS / f"pred_{nome.lower()}_es_ckpt.csv.gz", index=False)
    pd.DataFrame(log).to_csv(TAB / f"es_ckpt_epocas_{nome.lower()}.csv", index=False)
linhas = []
for nome in sys.argv[2:] or ["MLP", "LSTM", "CNN"]:
    for papel in ORDEM:
        g = df[(df.papel_d1 == papel) & ~df.rop_controlada]
        p = g[nome + "_oof" if papel == "treino" else nome]; e = np.abs(g.ROP - p)
        linhas.append({"modelo": nome, "conjunto": papel, "MAE": e.mean(), "RMSE": np.sqrt((e ** 2).mean()), "n": len(g)})
r = pd.DataFrame(linhas); r.to_csv(TAB / f"es_ckpt_metricas_{'_'.join(sys.argv[2:]) or 'todos'}.csv", index=False)
print(r.pivot_table(index="modelo", columns="conjunto", values="MAE")[ORDEM].round(2).to_string())
