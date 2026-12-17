# Databricks notebook source
# MAGIC %pip install "pymupdf>=1.24.11"

# COMMAND ----------

from pathlib import Path
import re

import numpy as np
import pandas as pd
import pymupdf


VOLUME = Path("/Volumes/equinor_asa_volve_data_village/public/volve")
EXPORT = Path("/Volumes/workspace/volve_rop/export")
PDFS_ADICIONAIS = {}  # Exemplo: {"15/9-F-14": "/Volumes/.../ficha.pdf"}
FONTE_NPD = (
    "https://www.sodir.no/globalassets/1-sodir/regelverk/forskrifter/en/"
    "b_og_b_digital_rapportering_e.pdf#page=43"
)
PARTICAO = {
    "159F4": "treino", "159F5": "treino", "159F7": "treino",
    "159F9": "treino", "159F9A": "treino", "159F10": "treino", "159F12": "treino",
    "159F14": "teste comum", "159F15": "teste comum",
    "159F15A": "teste comum", "159F15S": "teste comum",
}

# Blue Book, pp. 43–44. Código completo = litologia × 10 + cimento + modificador / 100.
LITOLOGIAS = {
    10: "Conglomerado", 11: "Conglomerado sustentado pelos grãos", 12: "Conglomerado lamoso",
    13: "Conglomerado lamoso e arenoso", 14: "Conglomerado arenoso", 15: "Arenito conglomerático",
    16: "Arenito conglomerático lamoso", 20: "Brecha sedimentar", 30: "Arenito",
    31: "Arenito argiloso", 32: "Arenito lamoso", 33: "Arenito siltoso",
    40: "Siltito", 41: "Siltito arenoso", 45: "Siltito fossilífero",
    50: "Lamito", 51: "Lamito arenoso", 52: "Lamito conglomerático", 55: "Lamito físsil",
    60: "Argilito", 61: "Argilito arenoso", 62: "Argilito siltoso",
    65: "Folhelho", 66: "Folhelho siltoso", 70: "Calcário", 72: "Calcário dolomítico",
    74: "Dolomito", 76: "Dolomito calcário", 78: "Giz", 80: "Marga",
    85: "Gipsita", 86: "Anidrita", 87: "Gipsita ou anidrita indiferenciada", 88: "Halita",
    89: "Sal", 90: "Carvão", 91: "Carvão marrom", 92: "Rocha vulcânica",
    93: "Rocha intrusiva", 94: "Rocha plutônica félsica", 95: "Rocha plutônica máfica",
    96: "Diques e soleiras", 97: "Rocha metamórfica",
}
CIMENTOS = {
    0: "Sem cimento codificado", 1: "Calcita", 2: "Dolomita ou anquerita", 3: "Siderita",
    4: "Quartzo", 5: "Caulinita", 6: "Ilita", 7: "Esmectita", 8: "Clorita",
}
MODIFICADORES = {
    0: "Sem modificador codificado", 10: "Concreções", 11: "Concreções de calcita",
    12: "Concreções de dolomita", 13: "Concreções de siderita", 14: "Ooide ou pisólito",
    15: "Tufito", 16: "Betuminoso", 17: "Glauconita", 18: "Pseudomorfo de halita",
    19: "Pirita", 20: "Siderita", 21: "Mica", 22: "Caulinita", 23: "Carbonáceo",
    24: "Chamosita", 25: "Fosforita", 26: "Argiláceo", 27: "Calcário", 28: "Sílex",
    29: "Sulfato", 30: "Arenáceo", 31: "Bioclástico", 32: "Giz", 33: "Ferruginoso",
    34: "Fósseis", 35: "Restos vegetais", 36: "Linhito", 37: "Feldspato", 38: "Físsil",
    39: "Siltoso", 40: "Dolomita",
}
PADRAO_POCO = re.compile(r"\b15\s*[/_-]\s*9\s*[-_]\s*F[ _-]*\d{1,2}(?:[ _-]*[A-Z]\d?)?(?![A-Z0-9])", re.I)
CABECALHO_POCO = re.compile(r"^\s*(?:well\b(?:\s*name\b)?|information\s+file)\s*[:=]?\s*", re.I)
MENCAO_NPD = re.compile(r"\b(?:NPD|NOD|Norwegian Petroleum Directorate|Norwegian Offshore Directorate)\b", re.I)
EVIDENCIA_CODIGO = re.compile(r"\b(?:cod(?:e|es|ing|ed|ification)|blue\s*book)\b", re.I)
LINHA_LITH = re.compile(r"^\s*(?:(?:curve|channel|mnemonic)\s*[:=]?\s*)?LITH\b", re.I)
NEGACAO = re.compile(r"\b(?:not|no|different from|doesn't)\b", re.I)


def chave_poco(nome):
    nome = str(nome).strip().upper().removeprefix("NO ").removesuffix(" - MAIN WELLBORE")
    return re.sub(r"[^A-Z0-9]", "", nome)


def evidencias_na_pagina(texto):
    linhas = [" ".join(linha.split()) for linha in texto.splitlines() if linha.strip()]
    for i, linha in enumerate(linhas):
        if LINHA_LITH.match(linha) is None:
            continue
        seguinte = linhas[i + 1] if i + 1 < len(linhas) else ""
        # Aceita a célula da descrição em uma linha separada, quando ela começa com NPD/NOD.
        texto_linha = f"{linha} {seguinte}" if MENCAO_NPD.match(seguinte) else linha
        if MENCAO_NPD.search(texto_linha) and EVIDENCIA_CODIGO.search(texto_linha) and not NEGACAO.search(texto_linha):
            yield texto_linha


def pdfs_do_poco(nome, arquivos_entrada, volume):
    pastas = {Path(arquivo).parent for arquivo in arquivos_entrada if pd.notna(arquivo)}
    pasta_poco = nome.removeprefix("NO ").removesuffix(" - Main Wellbore").replace("/", "_", 1)
    pastas.update((
        volume / "Well_logs" / "01.MUD_LOG" / pasta_poco,
        volume / "Well_logs_pr_WELL" / pasta_poco / "01.MUD_LOG",
    ))
    if nome in PDFS_ADICIONAIS:
        yield Path(PDFS_ADICIONAIS[nome])

    pdfs = set()
    for pasta in sorted(pastas):
        if pasta.is_dir():
            pdfs.update(c for c in pasta.iterdir() if c.suffix.casefold() == ".pdf")

    def prioridade(pdf):
        nome_pdf = pdf.stem.upper()
        if "INF" in nome_pdf or "NOMENCLATURE" in nome_pdf:
            ordem = 0
        elif "REPORT" in nome_pdf:
            ordem = 1
        else:
            ordem = 2
        return ordem, "Well_logs_pr_WELL" in pdf.parts, str(pdf)

    yield from sorted(pdfs, key=prioridade)


def verificar_pdfs(nome_poco, pdfs):
    esperado = chave_poco(nome_poco)
    tentativas = []
    revisao = None
    ocr_erro = None
    for pdf in pdfs:
        try:
            with pymupdf.open(pdf) as doc:
                nomes = set()
                achados = []
                paginas_sem_texto = 0
                ficha = "INF" in pdf.stem.upper() or "NOMENCLATURE" in pdf.stem.upper()
                for num, pag in enumerate(doc, start=1):
                    texto = pag.get_text(sort=True)
                    metodo = "texto PDF"
                    # Usa OCR nas fichas curtas quando necessário e disponível no ambiente.
                    if ficha and len(texto.strip()) < 60 and ocr_erro is None:
                        try:
                            tp = pag.get_textpage_ocr(language="eng", dpi=160, full=True)
                            texto = pag.get_text(sort=True, textpage=tp)
                            metodo = "OCR"
                        except (RuntimeError, ValueError, OSError) as erro:
                            ocr_erro = str(erro)
                    if len(texto.strip()) < 25:
                        paginas_sem_texto += 1
                    if num <= 3:
                        for linha in texto.splitlines():
                            cabecalho = CABECALHO_POCO.match(linha)
                            if cabecalho:
                                nomes.update(chave_poco(n) for n in PADRAO_POCO.findall(linha[cabecalho.end():]))
                    achados.extend((num, trecho, metodo) for trecho in evidencias_na_pagina(texto))
                    if num >= 3 and achados and nomes == {esperado}:
                        break

                if achados:
                    pagina, trecho, metodo = achados[0]
                    if nomes == {esperado}:
                        return "NPD confirmado", str(pdf), pagina, trecho, metodo, ""
                    motivo = f"Poço no cabeçalho: {', '.join(sorted(nomes)) or 'ilegível ou ausente'}"
                    revisao = ("Revisar identificação do poço", str(pdf), pagina, trecho, metodo, motivo)
                else:
                    tentativas.append(f"{pdf.name}: {paginas_sem_texto} página(s) sem texto suficiente")
        except (OSError, RuntimeError, ValueError) as erro:
            tentativas.append(f"{pdf}: {erro}")

    if revisao:
        return revisao
    if ocr_erro:
        tentativas.append(f"OCR indisponível: {ocr_erro}")
    detalhe = " | ".join(tentativas) or "Nenhum PDF localizado nas pastas do poço."
    return "Conferência manual necessária", None, None, None, None, detalhe


def decodificar(dados, auditoria):
    tabela = dados.merge(auditoria, on="wellbore_lis", how="left", validate="many_to_one")
    numero = pd.to_numeric(tabela["lith_codigo"], errors="coerce")
    centesimos = numero.mul(100).round()
    formato_valido = numero.between(0, 999.99) & numero.mul(100).sub(centesimos).abs().le(0.02)
    escala = centesimos.where(formato_valido & tabela["confirmacao_npd"].eq("NPD confirmado")).astype("Int64")
    tabela["codigo_litologia_principal"] = escala // 1000
    tabela["codigo_cimento"] = escala // 100 % 10
    tabela["codigo_modificador"] = escala % 100
    tabela["litologia_npd"] = tabela["codigo_litologia_principal"].map(LITOLOGIAS)
    tabela["cimento_npd"] = tabela["codigo_cimento"].map(CIMENTOS)
    tabela["modificador_npd"] = tabela["codigo_modificador"].map(MODIFICADORES)
    tabela["status_codigo"] = np.select(
        [escala.isna(), escala.eq(0).fillna(False).to_numpy(dtype=bool), tabela["litologia_npd"].isna(),
         tabela[["cimento_npd", "modificador_npd"]].isna().any(axis=1)],
        ["Pendente de documento ou formato inválido", "Sem litologia codificada",
         "Litologia principal fora da tabela", "Litologia principal válida, detalhe fora da tabela"],
        default="Decodificado",
    )
    tabela["fonte_tabela_npd"] = FONTE_NPD
    return tabela


def cobertura_por_md(tabela, grade):
    grade = grade.copy()
    grade["poco_chave"] = grade["wellbore"].map(chave_poco)
    grade["particao"] = grade["poco_chave"].map(PARTICAO)
    grade = grade.dropna(subset=["particao", "prof"])

    dados = tabela.assign(poco_chave=tabela["wellbore_lis"].map(chave_poco))
    identificadas = dados.dropna(subset=["litologia_npd"])
    # Um único tipo principal por wellbore e MD. Tipos concorrentes ficam sem classe associada.
    por_md = identificadas.groupby(["poco_chave", "md_m"], as_index=False).agg(
        tipos_npd=("litologia_npd", "nunique"),
    )
    grade = grade.merge(
        por_md.rename(columns={"md_m": "prof"}), on=["poco_chave", "prof"],
        how="left", validate="many_to_one",
    )
    grade["bin_com_classe"] = grade["tipos_npd"].eq(1)
    grade["bin_com_conflito"] = grade["tipos_npd"].gt(1)
    resumo = grade.groupby(["particao", "wellbore"], as_index=False).agg(
        bins_rop=("prof", "size"), bins_com_classe=("bin_com_classe", "sum"),
        bins_com_conflito=("bin_com_conflito", "sum"),
    )
    totais = resumo.groupby("particao", as_index=False)[["bins_rop", "bins_com_classe", "bins_com_conflito"]].sum()
    totais["wellbore"] = "TOTAL"
    resumo = pd.concat([resumo, totais], ignore_index=True)
    resumo["cobertura_pct"] = (100 * resumo["bins_com_classe"] / resumo["bins_rop"]).round(2)
    return resumo


bruto = pd.read_csv(EXPORT / "litologia_lis_volve.csv", dtype={"wellbore_lis": "string"})
colunas = ["wellbore_lis", "md_m", "lith_codigo", "arquivo_fonte"]
if bruto.empty or not set(colunas).issubset(bruto.columns) or bruto["wellbore_lis"].isna().any():
    raise ValueError("Verifique o CSV de entrada litologia_lis_volve.csv e suas quatro colunas de origem.")

registros = []
for poco, grupo in bruto.groupby("wellbore_lis", sort=True):
    resultado = verificar_pdfs(poco, pdfs_do_poco(poco, grupo["arquivo_fonte"].unique(), VOLUME))
    registros.append((poco, *resultado))
auditoria = pd.DataFrame(registros, columns=[
    "wellbore_lis", "confirmacao_npd", "pdf_evidencia", "pagina_pdf", "trecho_pdf", "metodo", "observacao",
])
tabela = decodificar(bruto, auditoria)

try:
    grade = pd.read_csv(EXPORT / "rop_md_05m.csv", usecols=["wellbore", "prof"])
except FileNotFoundError:
    grade = spark.table("workspace.volve_rop.rop_md_05m").select("wellbore", "prof").toPandas()
cobertura = cobertura_por_md(tabela, grade)

auditoria.to_csv(EXPORT / "auditoria_lith_npd_volve.csv", index=False)
tabela.to_csv(EXPORT / "litologia_lis_npd_volve.csv", index=False)
cobertura.to_csv(EXPORT / "cobertura_lith_npd_volve.csv", index=False)

display(auditoria)
display(tabela.groupby(["wellbore_lis", "status_codigo"], as_index=False).size())
display(cobertura)
print(f"Poços com evidência documental NPD: {auditoria['confirmacao_npd'].eq('NPD confirmado').sum()}/{len(auditoria)}")
print(f"Resultados gravados em {EXPORT}")
