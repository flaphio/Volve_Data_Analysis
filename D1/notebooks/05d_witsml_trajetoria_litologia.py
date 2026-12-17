# Databricks notebook source
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd


VOLUME = "/Volumes/equinor_asa_volve_data_village/public/volve"
ZIP_PATH = (
    f"{VOLUME}/WITSML Realtime drilling data/"
    "Volve - Real Time drilling data 13.05.2018.zip"
)
EXPORT = "/Volumes/workspace/volve_rop/export"

SAIDAS = {
    "trajectory": ("trajetoria.csv", ["wellbore", "md", "tvd", "incl", "azi"], "md"),
    "formationMarker": (
        "topos.csv", ["wellbore", "nome", "mdTopSample", "tvdTopSample"], "mdTopSample"
    ),
    "mudLog": (
        "litologia_mudlog.csv",
        ["wellbore", "mdTop", "mdBottom", "lithology", "lithPc", "tipo_amostra"],
        "mdTop",
    ),
}
PASTAS_OBJETOS = {tipo.casefold(): tipo for tipo in SAIDAS}
PROFUNDIDADE = {"m": 1.0, "ft": 0.3048, "ft[us]": 1200 / 3937}
ANGULO = {"dega": 1.0, "deg": 1.0, "°": 1.0, "rad": 180 / 3.141592653589793}
PERCENTUAL = {"%": 1.0, "%[v/v]": 1.0, "": 1.0}
TERMOS = ("pick", "top", "marker", "survey", "deviation", "edm")


def texto(elemento, campo):
    return (elemento.findtext(campo) or "").strip() or None


def ler_xml(zip_aberto, arquivo):
    with zip_aberto.open(arquivo) as entrada:
        raiz = ET.parse(entrada).getroot()
    for elemento in raiz.iter():
        elemento.tag = elemento.tag.rsplit("}", 1)[-1]
    return raiz


def nomes_wellbore_info(zip_aberto, arquivo, avisos_xml):
    nome_arquivo = arquivo.filename.replace("\\", "/").rsplit("/", 1)[-1]
    nome_arquivo = nome_arquivo.rsplit(".", 1)[0].split(" (", 1)[0]
    nome_arquivo = nome_arquivo.replace("_$47$_", "/").strip()

    try:
        raiz = ler_xml(zip_aberto, arquivo)
    except (ET.ParseError, zipfile.BadZipFile, LookupError) as erro:
        avisos_xml.append((arquivo.filename, str(erro)))
        return {nome_arquivo} if "/" in nome_arquivo else set()

    nomes = {texto(wellbore, "name") for wellbore in raiz.iter("wellbore")}
    nomes.discard(None)
    if not nomes:
        nomes = {
            elemento.text.strip()
            for elemento in raiz.iter("nameWellbore")
            if elemento.text and elemento.text.strip()
        }

    # A grade rop_md_05m usa o nome codificado no arquivo _wellboreInfo.
    if "/" in nome_arquivo and len(nomes) <= 1:
        return {nome_arquivo}
    return nomes


def medida(elemento, campo, fatores, avisos_medidas, arquivo):
    no = elemento.find(campo)
    if no is None or not no.text or not no.text.strip():
        return None
    unidade = (no.get("uom") or "").strip().casefold()
    fator = fatores.get(unidade)
    if fator is None:
        motivo = f"unidade sem conversão: {unidade or '(ausente)'}"
    else:
        try:
            valor = float(no.text) * fator
            if float("-inf") < valor < float("inf"):
                return valor
        except ValueError:
            pass
        motivo = "valor numérico inválido"

    chave = (campo, motivo)
    quantidade, exemplo = avisos_medidas.get(chave, (0, arquivo))
    avisos_medidas[chave] = (quantidade + 1, exemplo)
    return None


def nome_formacao(marcador):
    nome = texto(marcador, "nameFormation")
    if nome:
        return nome
    for tipo in ("formation", ""):
        for unidade in marcador.findall("lithostratigraphic"):
            if (unidade.get("kind") or "").strip().casefold() == tipo:
                if unidade.text and unidade.text.strip():
                    return unidade.text.strip()
    return texto(marcador, "name")


def linhas_objeto(objeto, tipo, wellbore, avisos_medidas, arquivo):
    def valor(elemento, campo, fatores=PROFUNDIDADE):
        return medida(elemento, campo, fatores, avisos_medidas, arquivo)

    if tipo == "trajectory":
        for estacao in objeto.iter("trajectoryStation"):
            yield (
                wellbore, valor(estacao, "md"), valor(estacao, "tvd"),
                valor(estacao, "incl", ANGULO), valor(estacao, "azi", ANGULO),
            )
    elif tipo == "formationMarker":
        yield (
            wellbore, nome_formacao(objeto), valor(objeto, "mdTopSample"),
            valor(objeto, "tvdTopSample"),
        )
    else:
        for intervalo in objeto.iter("geologyInterval"):
            topo = valor(intervalo, "mdTop")
            base = valor(intervalo, "mdBottom")
            amostra = texto(intervalo, "typeLithology")
            litologias = intervalo.findall("lithology")
            for litologia in litologias:
                yield (
                    wellbore, topo, base, texto(litologia, "type"),
                    valor(litologia, "lithPc", PERCENTUAL), amostra,
                )
            if not litologias:
                yield wellbore, topo, base, None, None, amostra


def listar_alternativas(volume, listar_diretorio):
    caminhos = set()
    pendentes = [volume]
    while pendentes:
        pasta = pendentes.pop()
        try:
            itens = listar_diretorio(pasta)
        except Exception as erro:
            print(f"Falha ao listar {pasta} — {erro}")
            continue
        for item in itens:
            nome = item.name.rstrip("/").casefold()
            caminho = item.path.removeprefix("dbfs:")
            if item.isDir():
                if nome != "seismic":
                    pendentes.append(caminho)
            elif any(termo in nome for termo in TERMOS):
                caminhos.add(caminho)
    return sorted(caminhos)


def executar_extracao(zip_path, volume, export, listar_diretorio):
    alvos = {tipo: [] for tipo in SAIDAS}
    metadados = {}
    linhas = {tipo: [] for tipo in SAIDAS}
    avisos_xml = []
    avisos_medidas = {}

    with zipfile.ZipFile(zip_path) as zip_aberto:
        for arquivo in zip_aberto.infolist():
            partes = arquivo.filename.replace("\\", "/").split("/")
            if arquivo.is_dir() or len(partes) < 5 or not partes[-1].lower().endswith(".xml"):
                continue
            chave = tuple(partes[:-2])
            pasta = partes[-2].casefold()
            if pasta == "_wellboreinfo":
                metadados.setdefault(chave, []).append(arquivo)
            elif pasta in PASTAS_OBJETOS:
                alvos[PASTAS_OBJETOS[pasta]].append((chave, arquivo))

        contagem = {tipo: len(arquivos) for tipo, arquivos in alvos.items()}
        print("Arquivos XML no ZIP")
        for tipo, total in contagem.items():
            print(f"  {tipo}: {total:,}")

        nomes_por_chave = {}
        for tipo, arquivos in alvos.items():
            for chave, arquivo in arquivos:
                if chave not in nomes_por_chave:
                    nomes = set()
                    for info in metadados.get(chave, []):
                        nomes.update(nomes_wellbore_info(zip_aberto, info, avisos_xml))
                    nomes_por_chave[chave] = nomes

                try:
                    raiz = ler_xml(zip_aberto, arquivo)
                except (ET.ParseError, zipfile.BadZipFile, LookupError) as erro:
                    avisos_xml.append((arquivo.filename, str(erro)))
                    continue

                objetos = list(raiz.iter(tipo))
                if not objetos:
                    avisos_xml.append((arquivo.filename, f"sem elemento XML {tipo}"))
                nomes = nomes_por_chave[chave]
                for objeto in objetos:
                    nome_xml = texto(objeto, "nameWellbore")
                    wellbore = next(iter(nomes)) if len(nomes) == 1 else nome_xml
                    if not wellbore:
                        avisos_xml.append((arquivo.filename, "wellbore sem nome identificável"))
                    linhas[tipo].extend(
                        linhas_objeto(objeto, tipo, wellbore, avisos_medidas, arquivo.filename)
                    )

    tabelas = {}
    for tipo, (_, colunas, profundidade) in SAIDAS.items():
        tabela = pd.DataFrame(linhas[tipo], columns=colunas).drop_duplicates()
        tabelas[tipo] = tabela.sort_values(["wellbore", profundidade], ignore_index=True)

    trajetoria = tabelas["trajectory"]
    estacoes = trajetoria.dropna(subset=["wellbore", "md"])
    com_geometria = estacoes["tvd"].notna() | estacoes[["incl", "azi"]].notna().all(axis=1)
    utilizaveis = {
        "trajectory": estacoes.loc[com_geometria],
        "formationMarker": tabelas["formationMarker"].dropna(subset=["wellbore", "nome", "mdTopSample"]),
        "mudLog": tabelas["mudLog"].dropna(subset=["wellbore", "mdTop", "mdBottom", "lithology", "lithPc"]),
    }

    print("\nCSVs exportados")
    for tipo, (nome, _, _) in SAIDAS.items():
        tabela = tabelas[tipo]
        caminho = f"{export}/{nome}"
        tabela.to_csv(caminho, index=False, encoding="utf-8")
        print(f"  {caminho} — {len(tabela):,} linhas; {len(utilizaveis[tipo]):,} com os campos para análise")

    cobertura = pd.concat(
        {
            **{tipo: df.groupby("wellbore").size() for tipo, df in utilizaveis.items()},
            "estacoes_com_tvd": estacoes.dropna(subset=["tvd"]).groupby("wellbore").size(),
        },
        axis=1,
    ).fillna(0).astype(int).sort_index()
    print("\nCobertura por wellbore")
    print(cobertura.to_string() if not cobertura.empty else "  Sem linhas utilizáveis.")

    if avisos_xml:
        print("\nOcorrências de leitura ou identificação")
        for arquivo, motivo in dict.fromkeys(avisos_xml):
            print(f"  {arquivo} — {motivo}")
    if avisos_medidas:
        print("\nMedidas exportadas em branco")
        for (campo, motivo), (quantidade, exemplo) in sorted(avisos_medidas.items()):
            print(f"  {campo} — {motivo}, {quantidade:,} ocorrência(s). Exemplo: {exemplo}")

    faltantes = [tipo for tipo, df in utilizaveis.items() if df.empty]
    if faltantes:
        print(f"\nBusca no volume fora de Seismic para: {', '.join(faltantes)}")
        candidatos = listar_alternativas(volume, listar_diretorio)
        print("\n".join(candidatos) if candidatos else "  Nenhum nome de arquivo correspondente.")

    return tabelas


tabelas_witsml = executar_extracao(ZIP_PATH, VOLUME, EXPORT, dbutils.fs.ls)
