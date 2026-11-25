"""Roda, do início ao fim, tudo o que pode rodar fora do Databricks e confere os resultados.

Uso:
    pip install -r requirements.txt
    python rodar_tudo.py            # tudo; o D1 sozinho leva cerca de 40 min
    python rodar_tudo.py --rapido   # D2 e D3 completos; do D1 só confere os números

O D1 é executado pelo próprio D1/rodar_d1.py. Os notebooks 00 a 05a do D1 e o 01 do D2 leem
os logs WITSML do volume da Equinor no Databricks e só rodam lá; este script lista esses
notebooks, mas não os executa.
"""
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent
DADOS = RAIZ / "dados" / "Volve production data.xlsx"

NOTEBOOKS = [
    "D2/notebooks/02_arps_exponencial_F-1C.ipynb",
    "D2/notebooks/03_reproducao_ng2022.ipynb",
    "D3/notebooks/02_crm_yousef2006.ipynb",
]
SO_DATABRICKS = [f"D1/notebooks/{n}.ipynb" for n in
                 ["00_setup", "01_catalogo_witsml", "01a_abrir_um_arquivo", "02_qualidade", "03_grade_profundidade",
                  "04_metadados_bha", "05_relatorios_diarios", "05a_exportar_para_local"]] + [
    "D2/notebooks/01_leitura_metafile_witsml.ipynb"]


def executar_d1(rapido):
    """D1 tem o próprio roteiro de execução e de conferência (D1/rodar_d1.py)."""
    cmd = [sys.executable, "rodar_d1.py"] + (["--conferir"] if rapido else [])
    return subprocess.run(cmd, cwd=RAIZ / "D1", capture_output=True, text=True)


def executar_notebook(rel):
    nb = RAIZ / rel
    cmd = [sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=1800", nb.name]
    r = subprocess.run(cmd, cwd=nb.parent, capture_output=True, text=True)
    if r.returncode == 0:
        limpar_saidas_pip(nb)
    return r


def limpar_saidas_pip(nb):
    """Tira do notebook salvo as mensagens de instalação do %pip, que dependem da máquina."""
    import nbformat
    doc = nbformat.read(nb, as_version=4)
    for c in doc.cells:
        if c.cell_type == "code" and c.source.lstrip().startswith("%pip"):
            c.outputs = []
            c.execution_count = None
    nbformat.write(doc, nb)


def executar_d3_inspecao():
    pasta = RAIZ / "D3/notebooks"
    entrada = "../../dados/Volve production data.xlsx\n../results\n\n"   # caminhos relativos a D3/notebooks
    r = subprocess.run([sys.executable, "01_inspecao_dados_producao.py"], cwd=pasta, input=entrada,
                       capture_output=True, text=True, env={"MPLBACKEND": "Agg", **dict(__import__("os").environ)})
    # o relatório grava caminhos absolutos; deixa relativos à raiz do repositório
    rel = RAIZ / "D3/results/relatorio_inspecao_volve/relatorio_inspecao.txt"
    if rel.exists():
        rel.write_text(rel.read_text(encoding="utf-8").replace(str(RAIZ) + "/", ""), encoding="utf-8")
    return r


def conferir():
    """Confere os números citados nos READMEs e na apresentação."""
    checks = []
    u = pd.read_csv(RAIZ / "D1/results/tabelas/usrop_all_for_one.csv").set_index("poco")
    checks.append(("D1 Bingham no treino = artigo (14,61)", abs(u.loc["total", "MAE_BIN_treino"] - 14.61) < 0.02))
    checks.append(("D1 Gradient Boosting perto do artigo (10,73 ± 0,3)", abs(u.loc["total", "MAE_GB"] - 10.73) < 0.3))
    checks.append(("D1 Bingham no poço de teste = 9,36", abs(u.loc["total", "MAE_BIN_teste"] - 9.36) < 0.02))
    c = pd.read_csv(RAIZ / "D2/results/tabelas/ng2022_caso_cego.csv").set_index("modelo")
    checks.append(("D2 linear só com gás supera SVR do artigo no caso cego",
                   c.loc["regressão linear só com o gás do dia", "R2_cego"] > c.loc["SVR, 9 entradas do artigo", "R2_cego"]))
    checks.append(("D2 Arps exponencial supera SVR e FNN só operacionais",
                   c.loc["Arps exponencial", "R2_cego"] > max(c.loc["SVR só operacionais", "R2_cego"],
                                                              c.loc["FNN só operacionais", "R2_cego"])))
    g = pd.read_csv(RAIZ / "D3/results/tabelas/crm_ganhos_mensal.csv", index_col=0)
    checks.append(("D3 restrição do CRM: soma dos ganhos por injetor ≤ 1", bool((g["soma"] <= 1 + 1e-6).all())))
    checks.append(("D3 F-4 mais ligado ao F-12", g.loc["15/9-F-4"].drop("soma").idxmax() == "15/9-F-12"))
    r = pd.read_csv(RAIZ / "D3/results/relatorio_inspecao_volve/resumo_por_poco.csv")
    checks.append(("D3 inspeção: 15.634 registros diários", int(r["registros"].sum()) == 15634))
    figs = ["D1/results/figuras/01_rop_profundidade.png", "D1/results/figuras/09_usrop_mae_por_poco.png",
            "D2/results/figuras/historico_oleo_F-1C.png", "D2/results/figuras/arps_exponencial_F-1C.png",
            "D2/results/figuras/ng2022_caso_cego_F-14.png", "D3/results/figuras/crm_ganhos_e_ajuste.png"]
    for f in figs:
        checks.append((f"figura {f}", (RAIZ / f).exists()))
    return checks


def main():
    falhas = 0
    rapido = "--rapido" in sys.argv
    print("== D1 (" + ("só conferência" if rapido else "execução completa, cerca de 40 min") + ")")
    t0 = time.time()
    r = executar_d1(rapido)
    falhas += r.returncode != 0
    print("\n".join("  " + l for l in r.stdout.strip().splitlines()))
    print(f"  {'ok   ' if r.returncode == 0 else 'FALHA'} D1/rodar_d1.py ({time.time() - t0:.0f} s)")
    if r.returncode != 0:
        print(r.stderr[-2000:])
    print("\n== Execução (D2 e D3)")
    for rel in NOTEBOOKS:
        t0 = time.time()
        r = executar_notebook(rel)
        ok = r.returncode == 0
        falhas += not ok
        print(f"  {'ok   ' if ok else 'FALHA'} {rel} ({time.time() - t0:.0f} s)")
        if not ok:
            print(r.stderr[-2000:])
    t0 = time.time()
    r = executar_d3_inspecao()
    ok = r.returncode == 0 and "Erro" not in r.stdout.split("ANÁLISE EXPLORATÓRIA")[-1][:50]
    falhas += not ok
    print(f"  {'ok   ' if ok else 'FALHA'} D3/notebooks/01_inspecao_dados_producao.py ({time.time() - t0:.0f} s)")
    print("\n== Só no Databricks (não executados aqui)")
    for rel in SO_DATABRICKS:
        print("  -", rel)
    print("\n== Conferência dos resultados")
    for nome, ok in conferir():
        falhas += not ok
        print(f"  {'ok   ' if ok else 'FALHA'} {nome}")
    print("\nTudo certo." if falhas == 0 else f"\n{falhas} falha(s).")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
