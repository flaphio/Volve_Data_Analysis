"""Roda, do início ao fim, tudo o que pode rodar fora do Databricks e confere os resultados.

Uso:
    pip install -r requirements.txt
    python rodar_tudo.py            # tudo; o D1 sozinho leva cerca de 40 min
    python rodar_tudo.py --rapido   # só confere os resultados disponíveis
    python rodar_tudo.py --d2-d3    # roda as análises de fechamento de D2 e D3

O D1 é executado pelo próprio D1/rodar_d1.py. Os notebooks 00 a 05a do D1 leem os logs WITSML do
volume da Equinor no Databricks. As análises de fechamento de D2 e D3 usam a planilha do GitHub.
"""
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent
ANALISES_D23 = ["D2/validar_calendario.py", "D3/auditar_injecao.py", "D3/sensibilidade_crm.py",
                "D3/comparar_modelos_injecao.py", "D3/validar_conectividade.py", "D3/validar_crm_integral.py"]
SO_DATABRICKS = [f"D1/notebooks/{n}.ipynb" for n in
                 ["00_setup", "01_catalogo_witsml", "01a_abrir_um_arquivo", "02_qualidade", "03_grade_profundidade",
                  "04_metadados_bha", "05_relatorios_diarios", "05a_exportar_para_local"]] + [
    "D2/notebooks/01_previsao_producao_F-1C.ipynb", "D3/02_d17_execucao_completa.ipynb"]


def executar_d1(rapido):
    """D1 tem o próprio roteiro de execução e de conferência (D1/rodar_d1.py)."""
    cmd = [sys.executable, "rodar_d1.py"] + (["--conferir"] if rapido else [])
    return subprocess.run(cmd, cwd=RAIZ / "D1", capture_output=True, text=True)


def conferir_d23():
    d2 = RAIZ / "D2/results/tabelas"
    scores = pd.read_csv(d2 / "validacao_calendario.csv")
    preds = pd.read_csv(d2 / "previsoes_calendario.csv.gz", parse_dates=["origem", "data_alvo", "fim_teste"])
    horizons = (preds.data_alvo - preds.origem).dt.days
    paired = preds.groupby(["poco", "fracao_treino", "origem", "horizonte_dias"]).agg(
        modelos=("modelo", "nunique"), alvos=("observado", "nunique"))
    d3 = RAIZ / "D3/results/tabelas"
    coverage = pd.read_csv(d3 / "auditoria_injecao.csv").set_index("escopo")
    models = pd.read_csv(d3 / "validacao_crm_temporal.csv")
    ranks = pd.read_csv(d3 / "validacao_crm_shap.csv")
    fitted = ranks.loc[ranks.status.ne("amostra_insuficiente")]
    integral = pd.read_csv(d3 / "crm_integral_metricas.csv")
    benchmark = pd.read_csv(d3 / "crm_integral_sintetico.csv")
    xai = pd.read_csv(d3 / "crm_integral_xai.csv")
    return [
        ("D3: quatro janelas, três sementes e mesmos alvos na avaliação integral",
         integral.janela.nunique() == 4 and xai.semente_modelo.nunique() == 3
         and integral.groupby(["politica", "min_horas", "janela", "poco"]).n_teste.nunique().eq(1).all()),
        ("D3: ganhos do simulador publicados com a verdade conhecida",
         len(benchmark) == 36 and benchmark[["tau_real", "ganho_real_f4", "ganho_real_f5"]].notna().all().all()),
        ("D2: cinco poços, três janelas, seis horizontes e oito modelos", len(scores) == 5 * 3 * 6 * 8),
        ("D2: horizontes em calendário e dentro da janela", horizons.eq(preds.horizonte_dias).all()
         and preds.data_alvo.le(preds.fim_teste).all()),
        ("D2: mesmos alvos entre modelos, incluindo zeros medidos", paired.modelos.eq(8).all()
         and paired.alvos.eq(1).all() and bool(preds.observado.eq(0).any())),
        ("D3: ausentes e zeros mantidos em categorias distintas", coverage.loc["linhas_injecao", "ausentes"] == 782
         and coverage.loc["linhas_injecao", "zeros_medidos"] == 287),
        ("D3: cinco preparações preditivas por recorte elegível", len(fitted) > 0 and len(models) == 5 * len(fitted)
         and models.groupby(["janela", "produtor"]).n_teste.nunique().eq(1).all()),
        ("D3: intervalos de ganho com reamostragem válida", fitted.boot_ganhos_validos.ge(160).all()
         and fitted[["f4_inf", "f4_sup", "f5_inf", "f5_sup"]].notna().all().all()),
    ]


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
    figs = ["D1/results/figuras/01_rop_profundidade.png", "D1/results/figuras/09_usrop_mae_por_poco.png",
            "D2/results/figuras/historico_oleo_F-1C.png", "D2/results/figuras/arps_exponencial_F-1C.png",
            "D2/results/figuras/ng2022_caso_cego_F-14.png"]
    for f in figs:
        checks.append((f"figura {f}", (RAIZ / f).exists()))
    return checks


def main():
    falhas = 0
    rapido = "--rapido" in sys.argv
    so_d23 = "--d2-d3" in sys.argv
    if not so_d23:
        print("== D1 (" + ("só conferência" if rapido else "execução completa, cerca de 40 min") + ")", flush=True)
        t0 = time.time()
        r = executar_d1(rapido)
        falhas += r.returncode != 0
        print("\n".join("  " + l for l in r.stdout.strip().splitlines()))
        print(f"  {'ok   ' if r.returncode == 0 else 'FALHA'} D1/rodar_d1.py ({time.time() - t0:.0f} s)")
        if r.returncode != 0:
            print(r.stderr[-2000:])
    if not rapido:
        print("\n== Execução local (D2 e D3)", flush=True)
        for rel in ANALISES_D23:
            print(rel, flush=True)
            subprocess.run([sys.executable, str(RAIZ / rel)], cwd=RAIZ, check=True)
    print("\n== Só no Databricks (não executados aqui)")
    for rel in SO_DATABRICKS:
        print("  -", rel)
    print("\n== Conferência dos resultados")
    resultados = conferir_d23() + ([] if so_d23 else conferir())
    for nome, ok in resultados:
        falhas += not ok
        print(f"  {'ok   ' if ok else 'FALHA'} {nome}")
    print("\nTudo certo." if falhas == 0 else f"\n{falhas} falha(s).")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
