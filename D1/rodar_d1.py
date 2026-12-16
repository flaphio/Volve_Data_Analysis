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
import time
from pathlib import Path

import pandas as pd

D1 = Path(__file__).resolve().parent
NB = D1 / "notebooks"
TAB = D1 / "results" / "tabelas"
ORDEM = ["10_usrop_reproducao", "05b_ddr_local", "06_base_modelagem", "07_exploratoria_regimes",
         "08_bourgoyne_young", "09_ml_classico", "09b_busca_hiperparametros", "10b_usrop_modelos",
         "11_deep_learning", "11b_cnn1d", "12_hibrido", "12b_escolha_do_modelo", "12c_hibridos_variantes", "13_transferencia", "14_xai", "15_incerteza"]


def executar(nome):
    if (NB / f"{nome}.py").exists():
        return subprocess.run([sys.executable, f"{nome}.py"], cwd=NB, capture_output=True, text=True)
    cmd = [sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=3600", f"{nome}.ipynb"]
    return subprocess.run(cmd, cwd=NB, capture_output=True, text=True)


def mae(arquivo, conjunto, modelo):
    r = pd.read_csv(TAB / arquivo)
    r = r[(r.amostra == "sem ROP controlada") & (r.conjunto == conjunto) & (r.modelo == modelo)]
    return float(r.MAE.iloc[0])


def conferir():
    u = pd.read_csv(TAB / "usrop_all_for_one.csv").set_index("poco")
    cob = pd.read_csv(TAB / "incerteza_cobertura.csv").set_index(["conjunto", "metodo"]).cobertura
    usrop = pd.read_csv(TAB / "usrop_poco_contra_slot.csv", index_col=0)
    tr = pd.read_csv(TAB / "transferencia_bootstrap_por_fase.csv").set_index(["modelo", "k_m"])
    checks = [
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
         pd.read_csv(TAB / "escolha_modelo_validacao.csv", index_col=0).escolha.eq("ML escolhido").idxmax() == "XGB"),
        ("Transferência por fase: XGBoost com 400 m empata com o B-Y (IC 95% contém zero)",
         tr.loc[("XGB", 400), "IC95_inf"] < 0 < tr.loc[("XGB", 400), "IC95_sup"]),
    ]
    print()
    for nome, ok in checks:
        print(("ok    " if ok else "FALHOU") + "  " + nome)
    return all(ok for _, ok in checks)


if __name__ == "__main__":
    if "--conferir" not in sys.argv:
        for nome in ORDEM:
            t0 = time.time()
            r = executar(nome)
            print(f"{nome:28s} {'ok' if r.returncode == 0 else 'ERRO'} ({time.time() - t0:.0f} s)")
            if r.returncode != 0:
                print(r.stderr[-3000:])
                sys.exit(1)
    if "--conferir" not in sys.argv:
        subprocess.run([sys.executable, "figuras_d1.py"], cwd=D1 / "docs")
    sys.exit(0 if conferir() else 1)
