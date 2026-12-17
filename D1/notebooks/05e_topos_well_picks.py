# Databricks notebook source
import re

import pandas as pd


PICKS = (
    "/Volumes/equinor_asa_volve_data_village/public/volve/"
    "Geophysical_Interpretations/Wells/Well_picks_Volve_v1.dat"
)
EXPORT = "/Volumes/workspace/volve_rop/export"


def ler_picks(caminho):
    nomes = ["wellbore_fonte", "nome", "obs", "qlf", "mdTopSample", "tvdTopSample"]
    registros = []
    with open(caminho, encoding="utf-8-sig") as entrada:
        bloco, faixas = None, []
        for numero, linha in enumerate(entrada, start=1):
            texto = linha.strip()
            if not texto or texto.startswith("#"):
                continue
            if texto.startswith("Well name") and "Surface name" in texto:
                continue
            if texto.startswith("Well "):
                bloco, faixas = texto[5:].strip(), []
                continue
            if re.fullmatch(r"[- ]+", texto):
                faixas = [m.span() for m in re.finditer(r"-+", linha)]
                continue
            if bloco is None or len(faixas) < len(nomes):
                raise ValueError(f"Formato de well picks inesperado na linha {numero}.")
            valores = [linha[inicio:fim].strip() for inicio, fim in faixas[:len(nomes)]]
            if valores[0] != bloco or not valores[1]:
                raise ValueError(f"Wellbore ou marcador inesperado na linha {numero}.")
            registros.append([*valores, numero])

    if not registros:
        raise ValueError(f"Sem registros de well picks em {caminho}.")
    picks = pd.DataFrame(registros, columns=[*nomes, "linha_fonte"])
    for campo in ["obs", "mdTopSample", "tvdTopSample"]:
        picks[campo] = pd.to_numeric(picks[campo].replace("", None), errors="raise")
    return picks


def chave_wellbore(nome):
    nome = str(nome).strip().upper().removeprefix("NO ").removesuffix(" - MAIN WELLBORE")
    return re.sub(r"[\s-]+", "", nome)


def preparar_topos(picks, grade):
    cobertura = grade.groupby("wellbore")["prof"].agg(
        bins_rop="size", md_rop_min="min", md_rop_max="max"
    )
    nomes = cobertura.index.to_series().map(chave_wellbore)
    ambiguos = nomes.duplicated(keep=False)
    if ambiguos.any():
        print("Nomes da grade que exigem correspondência manual")
        print(nomes[ambiguos].to_string())
    chave_para_rop = {chave: nome for nome, chave in nomes[~ambiguos].items()}

    picks = picks.copy()
    picks["wellbore"] = picks["wellbore_fonte"].map(chave_wellbore).map(chave_para_rop)
    tipo_formacao = picks["nome"].str.fullmatch(r".+ Fm\. (?:VOLVE )?Top", case=False)
    candidatos = picks.loc[
        tipo_formacao & picks["qlf"].eq("") & picks["mdTopSample"].notna()
    ]
    topos = candidatos.dropna(subset=["wellbore"]).sort_values(
        ["wellbore", "mdTopSample", "obs"], ignore_index=True
    )
    cobertura["picks_do_wellbore"] = picks.groupby("wellbore").size()
    cobertura["topos_candidatos"] = topos.groupby("wellbore").size()
    dentro = topos["mdTopSample"].between(
        topos["wellbore"].map(cobertura["md_rop_min"]),
        topos["wellbore"].map(cobertura["md_rop_max"]),
    )
    cobertura["topos_dentro_da_faixa_rop"] = topos.loc[dentro].groupby("wellbore").size()
    colunas_contagem = ["picks_do_wellbore", "topos_candidatos", "topos_dentro_da_faixa_rop"]
    for coluna in colunas_contagem:
        cobertura[coluna] = cobertura[coluna].fillna(0).astype(int)
    colunas_csv = [
        "wellbore", "nome", "mdTopSample", "tvdTopSample", "obs", "wellbore_fonte", "linha_fonte"
    ]
    return topos[colunas_csv], cobertura


picks_volve = ler_picks(PICKS)
try:
    grade_rop = pd.read_csv(f"{EXPORT}/rop_md_05m.csv", usecols=["wellbore", "prof"])
except FileNotFoundError:
    grade_rop = spark.table("workspace.volve_rop.rop_md_05m").select("wellbore", "prof").toPandas()

topos_volve, cobertura_topos_volve = preparar_topos(picks_volve, grade_rop)
print(f"Picks da fonte: {len(picks_volve)} em {picks_volve.wellbore_fonte.nunique()} wellbores.")
print(f"Candidatos na grade de ROP: {len(topos_volve)} em {topos_volve.wellbore.nunique()} wellbores.")
print(cobertura_topos_volve.to_string())
if topos_volve.empty:
    raise ValueError("Nenhum topo de formação com MD e nome correspondente à grade de ROP.")
topos_volve.to_csv(f"{EXPORT}/topos.csv", index=False)
print(f"Arquivo gravado: {EXPORT}/topos.csv")
