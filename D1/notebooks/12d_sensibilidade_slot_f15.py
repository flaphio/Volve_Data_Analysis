"""Measure test MAE with and without the slot shared by the two test sets."""
from pathlib import Path

import pandas as pd


D1 = Path(__file__).resolve().parents[1]
DADOS = D1 / "dados"
CHAVES = ["wellbore", "prof"]
MODELOS = ["BY_fase", "XGB", "H_XGB", "H_Ridge"]
fisico = pd.read_csv(DADOS / "pred_by.csv.gz", usecols=CHAVES + [
    "slot", "papel_d1", "rop_controlada", "ROP", "BY_fase",
])
ml = pd.read_csv(DADOS / "pred_ml.csv.gz", usecols=CHAVES + ["XGB"])
hibrido = pd.read_csv(DADOS / "pred_hibrido.csv.gz", usecols=CHAVES + ["H_XGB", "H_Ridge"])
dados = fisico.merge(ml, on=CHAVES, validate="one_to_one").merge(hibrido, on=CHAVES, validate="one_to_one")
if len(dados) != len(fisico):
    raise ValueError("Há bins sem predição de ML ou do híbrido.")

linhas = []
for conjunto in ("teste_comum", "novo_regime"):
    teste = dados.loc[dados.papel_d1.eq(conjunto) & ~dados.rop_controlada]
    for escopo, amostra in (("todos", teste), ("sem_F15", teste.loc[teste.slot.ne("F-15")])):
        if amostra.empty or amostra[MODELOS + ["ROP"]].isna().any().any():
            raise ValueError(f"Sem dados completos em {conjunto}/{escopo}.")
        mae = amostra[MODELOS].sub(amostra.ROP, axis=0).abs().mean().round(4)
        linhas.append({"conjunto": conjunto, "escopo": escopo, "n": len(amostra), **mae.to_dict()})

pd.DataFrame(linhas).to_csv(D1 / "results" / "tabelas" / "sensibilidade_slot_f15.csv", index=False)
