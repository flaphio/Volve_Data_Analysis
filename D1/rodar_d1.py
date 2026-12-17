"""Roda, do início ao fim, os notebooks locais do D1 e confere os números principais.

Uso, dentro da pasta D1:
    pip install -r requirements.txt
    python rodar_d1.py            # tudo (cerca de 40 min)
    python rodar_d1.py --conferir # só confere os números a partir das tabelas já geradas

Os notebooks 00 a 05a leem os logs WITSML no Databricks e não são executados aqui: o que eles
exportam já está em D1/dados/.
"""
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from pathlib import Path

import pandas as pd

D1 = Path(__file__).resolve().parent
NB = D1 / "notebooks"
TAB = D1 / "results" / "tabelas"
ORDEM = [
    ("10_usrop_reproducao",), ("05b_ddr_local",), ("06_base_modelagem",),
    ("07_exploratoria_regimes",), ("08_bourgoyne_young",), ("08b_tvd_litologia",),
    ("08c_by_litologia_lis",), ("09_ml_classico",), ("09b_busca_hiperparametros",),
    ("10b_usrop_modelos",), ("11_deep_learning",), ("11b_cnn1d",),
    ("11c_parada_antecipada", "..", "MLP"), ("11c_parada_antecipada", "..", "LSTM"),
    ("11c_parada_antecipada", "..", "CNN"), ("12_hibrido",), ("12b_escolha_do_modelo",),
    ("12c_hibridos_variantes",), ("12d_sensibilidade_slot_f15",),
    ("13_transferencia",), ("14_xai",), ("15_incerteza",),
]


def executar(nome, *args):
    if (NB / f"{nome}.py").exists():
        return subprocess.run([sys.executable, f"{nome}.py", *args], cwd=NB, capture_output=True, text=True, errors="replace")
    with TemporaryDirectory(prefix="d1-notebook-") as destino:
        cmd = [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--output-dir", destino,
               "--ExecutePreprocessor.timeout=3600", f"{nome}.ipynb"]
        return subprocess.run(cmd, cwd=NB, capture_output=True, text=True, errors="replace")


def mae(arquivo, conjunto, modelo):
    r = pd.read_csv(TAB / arquivo)
    r = r[(r.amostra == "sem ROP controlada") & (r.conjunto == conjunto) & (r.modelo == modelo)]
    return float(r.MAE.iloc[0])


def conferir():
    u = pd.read_csv(TAB / "usrop_all_for_one.csv").set_index("poco")
    cob = pd.read_csv(TAB / "incerteza_cobertura.csv").set_index(["conjunto", "metodo"]).cobertura
    usrop = pd.read_csv(TAB / "usrop_poco_contra_slot.csv", index_col=0)
    tr = pd.read_csv(TAB / "transferencia_bootstrap_por_fase.csv").set_index(["modelo", "k_m"])
    particao = pd.read_csv(TAB / "particao_d1.csv")
    slots_treino = set(particao.loc[particao.papel_d1.eq("treino"), "slot"])
    slots_teste = set(particao.loc[particao.papel_d1.ne("treino"), "slot"])
    escolha = pd.read_csv(TAB / "escolha_modelo_validacao.csv", index_col=0)
    sens = pd.read_csv(TAB / "sensibilidade_slot_f15.csv")
    sem_f15 = sens.loc[sens.escopo.eq("sem_F15")].set_index("conjunto")
    checks = [
        ("Slots de treino ausentes dos dois testes", slots_treino.isdisjoint(slots_teste)),
        ("Reprodução do USROP: Bingham no treino = 14,61", abs(u.loc["total", "MAE_BIN_treino"] - 14.61) < 0.02),
        ("Reprodução do USROP: GB perto do artigo (10,73 ± 0,3)", abs(u.loc["total", "MAE_GB"] - 10.73) < 0.3),
        ("B-Y por fase no novo regime = 8,39", abs(mae("comparacao_metricas.csv", "novo_regime", "BY_fase") - 8.39) < 0.02),
        ("B-Y por fase no teste comum = 10,44", abs(mae("comparacao_metricas.csv", "teste_comum", "BY_fase") - 10.44) < 0.02),
        ("Nenhum ML puro abaixo do B-Y no novo regime",
         all(mae("comparacao_metricas.csv", "novo_regime", m) > mae("comparacao_metricas.csv", "novo_regime", "BY_fase")
             for m in ["Ridge", "RF", "XGB", "MLP", "LSTM"])),
        ("Correção conforme cobre pelo menos 90% nos dois testes",
         cob[("teste_comum", "QR_XGB_conf")] >= 0.9 and cob[("novo_regime", "QR_XGB_conf")] >= 0.9),
        ("USROP sem vazamento: B-Y abaixo do XGBoost",
         usrop.loc["BY_fase_corr", "F-7 junto com o F-9"] < usrop.loc["XGB_todas", "F-7 junto com o F-9"]),
        ("Modelo escolhido na validação = XGBoost",
         escolha.index[escolha.escolha.eq("ML escolhido")].tolist() == ["XGB"] and escolha.validacao.idxmin() == "XGB"),
        ("Sem F-15, B-Y abaixo de XGBoost e do híbrido escolhido nos dois testes",
         len(sem_f15) == 2 and (sem_f15.BY_fase < sem_f15[["XGB", "H_XGB"]].min(axis=1)).all()),
        ("Transferência por fase: XGBoost com 400 m empata com o B-Y (IC 95% contém zero)",
         tr.loc[("XGB", 400), "IC95_inf"] < 0 < tr.loc[("XGB", 400), "IC95_sup"]),
    ]
    print()
    for nome, ok in checks:
        print(("ok    " if ok else "FALHOU") + "  " + nome)
    return all(ok for _, ok in checks)


if __name__ == "__main__":
    if "--conferir" not in sys.argv:
        for nome, *args in ORDEM:
            etapa = " ".join([nome, *args])
            t0 = time.time()
            print(f"Executando {etapa}...", flush=True)
            r = executar(nome, *args)
            print(f"{etapa:40s} {'ok' if r.returncode == 0 else 'ERRO'} ({time.time() - t0:.0f} s)", flush=True)
            if r.returncode != 0:
                print(r.stdout[-2000:] + r.stderr[-7000:])
                sys.exit(1)
        subprocess.run([sys.executable, "figuras_d1_artigo.py"], cwd=D1 / "docs", check=True)
    sys.exit(0 if conferir() else 1)
