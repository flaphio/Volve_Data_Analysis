# Databricks notebook source
# MAGIC %pip install dlisio==1.0.5

# COMMAND ----------

from pathlib import Path
import re

from dlisio import lis
import numpy as np
import pandas as pd


ORIGEM = "/Volumes/equinor_asa_volve_data_village/public/volve/Well_logs/01.MUD_LOG"
EXPORT = "/Volumes/workspace/volve_rop/export"
POCOS = ["F-4", "F-5", "F-7", "F-10", "F-12", "F-14", "F-15", "F-15 A"]
PARA_METROS = {"m": 1.0, "ft": 0.3048, "feet": 0.3048}
COLUNAS = ["wellbore_lis", "md_m", "lith_codigo", "arquivo_fonte"]


def chave_poco(nome):
    nome = nome.strip().upper().removeprefix("NO ").removesuffix(" - MAIN WELLBORE")
    return re.sub(r"[\s-]+", "", nome)


def extrair_lith(caminho, poco_esperado):
    partes, nomes = [], set()
    with lis.load(str(caminho)) as arquivos:
        for arquivo in arquivos:
            for registro in arquivo.wellsite_data():
                if registro.isstructured():
                    for linha in registro.table():
                        if {"MNEM", "VALU"}.issubset(linha.dtype.names):
                            if str(linha["MNEM"].component).strip() == "WN":
                                nome = str(linha["VALU"].component).strip()
                                if nome:
                                    nomes.add(nome)

            for spec in arquivo.data_format_specs():
                canais = {c.mnemonic.strip().upper(): c for c in spec.specs}
                if not {"DEPT", "LITH"}.issubset(canais):
                    continue
                unidade = canais["DEPT"].units.strip().casefold()
                if unidade not in PARA_METROS:
                    raise ValueError(f"Unidade DEPT não reconhecida em {caminho}: {unidade!r}")
                curvas = lis.curves(arquivo, spec)
                if not len(curvas):  # DFSR redundante pode não ter linhas associadas.
                    continue
                nomes_curvas = {coluna.strip().upper(): coluna for coluna in curvas.dtype.names}
                md = curvas[nomes_curvas["DEPT"]].astype(float)
                lith = curvas[nomes_curvas["LITH"]].astype(float)
                validos = np.isfinite(md) & np.isfinite(lith)
                if spec.absent_value is not None:
                    validos &= (md != spec.absent_value) & (lith != spec.absent_value)
                partes.append(pd.DataFrame({
                    "md_m": md[validos] * PARA_METROS[unidade],
                    "lith_codigo": np.round(lith[validos], 4),
                }))

    if not nomes or any(chave_poco(nome) != chave_poco(poco_esperado) for nome in nomes):
        raise ValueError(f"Cabeçalho do poço não confere em {caminho}: {sorted(nomes)}")
    if not partes:
        return pd.DataFrame(columns=COLUNAS)
    dados = pd.concat(partes, ignore_index=True).drop_duplicates()
    dados["wellbore_lis"] = sorted(nomes)[0]
    dados["arquivo_fonte"] = str(caminho)
    return dados[COLUNAS].sort_values("md_m", ignore_index=True)


def ler_pocos(origem):
    partes, falhas = [], []
    for poco in POCOS:
        caminho = Path(origem) / f"15_9-{poco}" / "MUD_LOG_1.LIS"
        try:
            dados = extrair_lith(caminho, f"15/9-{poco}")
        except (OSError, RuntimeError, ValueError) as erro:
            falhas.append((poco, str(erro)))
            continue
        if dados.empty:
            falhas.append((poco, "Sem amostras válidas no canal LITH."))
        else:
            partes.append(dados)
    for poco, motivo in falhas:
        print(f"{poco} — {motivo}")
    if not partes:
        raise ValueError("Nenhuma amostra LITH válida nos arquivos consultados.")
    return pd.concat(partes, ignore_index=True)


def resumir_cobertura(lith, grade):
    grade = grade.assign(chave=grade["wellbore"].map(chave_poco))
    linhas = []
    for poco, registros in lith.groupby("wellbore_lis"):
        bins = grade.loc[grade["chave"].eq(chave_poco(poco)), "prof"]
        n_pares = int(bins.isin(registros["md_m"]).sum())
        linhas.append({
            "wellbore_lis": poco,
            "amostras_lith": len(registros),
            "md_lith_min_m": registros["md_m"].min(),
            "md_lith_max_m": registros["md_m"].max(),
            "bins_rop": len(bins),
            "bins_com_md_exata": n_pares,
            "bins_com_md_exata_pct": round(100 * n_pares / len(bins), 2) if len(bins) else None,
        })
    return pd.DataFrame(linhas)


litologia_lis = ler_pocos(ORIGEM)
try:
    grade = pd.read_csv(f"{EXPORT}/rop_md_05m.csv", usecols=["wellbore", "prof"])
except FileNotFoundError:
    grade = spark.table("workspace.volve_rop.rop_md_05m").select("wellbore", "prof").toPandas()

cobertura_lis = resumir_cobertura(litologia_lis, grade)
display(cobertura_lis)
saida = f"{EXPORT}/litologia_lis_volve.csv"
litologia_lis.to_csv(saida, index=False)
print(f"CSV gravado em {saida}")
