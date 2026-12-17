# Databricks notebook source
# MAGIC %md
# MAGIC # 05c Trajetória, topos e litologia (Databricks) - substituído por 05d e 05e
# MAGIC Lê os objetos `trajectory`, `formationMarker` e `mudLog` do zip WITSML e grava em
# MAGIC `workspace.volve_rop.export`: `trajetoria.csv`, `topos.csv`, `litologia_mudlog.csv`.
# MAGIC Baixe os três para `D1/dados/` e rode `08b_tvd_litologia.py` localmente.

# COMMAND ----------

# MAGIC %run ./00_setup

# COMMAND ----------

# 1) o que existe no zip, por tipo de objeto
with zipfile.ZipFile(ZIP_PATH) as z:
    nomes = z.namelist()
wb_map = {}
for n in nomes:
    pt = n.split("/")
    if len(pt) >= 5 and pt[3] == "_wellboreInfo" and n.endswith(".xml"):
        wb_map[(pt[1], pt[2])] = pt[4].split(" (")[0].replace("_$47$_", "/")

tipo = lambda pt: pt[3].lstrip("_").lower()
inv = pd.Series([tipo(n.split("/")) for n in nomes if len(n.split("/")) == 5 and n.endswith(".xml")])
print(inv.value_counts().to_string())

# COMMAND ----------

# 2) leitura genérica: cada elemento-registro vira uma linha com os filhos simples
def para_m(v, u):
    u = (u or "").lower()
    return v * 0.3048 if u in ("ft", "ft_us", "usft") else v

def para_grau(v, u):
    return np.degrees(v) if (u or "").lower() == "rad" else v

def registros(z, arq, alvo):
    root = ET.parse(z.open(arq)).getroot()
    for el in root.iter():
        if tag(el) != alvo:
            continue
        r = {}
        for ch in el.iter():
            if ch is el or not (ch.text and ch.text.strip()):
                continue
            k = tag(ch)
            r.setdefault(k, ch.text.strip())
            r.setdefault(k + "_uom", ch.attrib.get("uom", ""))
        yield r

def extrair(tipo_obj, alvo):
    out = []
    with zipfile.ZipFile(ZIP_PATH) as z:
        for n in nomes:
            pt = n.split("/")
            if len(pt) == 5 and n.endswith(".xml") and tipo(pt) == tipo_obj.lower():
                for r in registros(z, n, alvo):
                    r.update(wellbore=wb_map.get((pt[1], pt[2]), pt[1]), pasta=pt[1], arquivo=pt[4])
                    out.append(r)
    return pd.DataFrame(out)

# COMMAND ----------

# 3) trajetória
tr = extrair("trajectory", "trajectoryStation")
for c in ["md", "tvd", "incl", "azi"]:
    tr[c] = pd.to_numeric(tr.get(c), errors="coerce")
tr["md"] = [para_m(v, u) for v, u in zip(tr.md, tr.get("md_uom", ""))]
tr["tvd"] = [para_m(v, u) for v, u in zip(tr.tvd, tr.get("tvd_uom", ""))]
tr["incl"] = [para_grau(v, u) for v, u in zip(tr.incl, tr.get("incl_uom", ""))]
tr["azi"] = [para_grau(v, u) for v, u in zip(tr.azi, tr.get("azi_uom", ""))]
tr = (tr[["wellbore", "pasta", "arquivo", "md", "tvd", "incl", "azi"]]
      .dropna(subset=["md", "incl"]).drop_duplicates(["wellbore", "md"]).sort_values(["wellbore", "md"]))
print(tr.groupby("wellbore").agg(estacoes=("md", "size"), md_max=("md", "max"), tvd_max=("tvd", "max")).to_string())

# COMMAND ----------

# 4) topos (formationMarker) e litologia de calha (mudLog)
fm = extrair("formationMarker", "formationMarker")
if len(fm):
    for c in ["mdTopSample", "tvdTopSample"]:
        fm[c] = pd.to_numeric(fm.get(c), errors="coerce")
        fm[c] = [para_m(v, u) for v, u in zip(fm[c], fm.get(c + "_uom", ""))]
    fm = fm.rename(columns={"mdTopSample": "md_topo", "tvdTopSample": "tvd_topo"})
    fm = fm[["wellbore", "name", "md_topo", "tvd_topo"] + [c for c in ["lithostratigraphic", "chronostratigraphic"] if c in fm]]
print(len(fm), "topos"); display(fm)

ml = extrair("mudLog", "geologyInterval")
if len(ml):
    for c in ["mdTop", "mdBottom", "lithPc"]:
        ml[c] = pd.to_numeric(ml.get(c), errors="coerce")
    for c in ["mdTop", "mdBottom"]:
        ml[c] = [para_m(v, u) for v, u in zip(ml[c], ml.get(c + "_uom", ""))]
    ml = ml[["wellbore", "mdTop", "mdBottom", "type", "lithPc"] + [c for c in ["description", "lithostratigraphic"] if c in ml]]
print(len(ml), "intervalos de mudLog"); display(ml.head(20))

# COMMAND ----------

# 5) fora do zip: arquivos com cara de topo/survey (só lista, para conferir)
import os
achados = []
for raiz, dirs, arqs in os.walk(RAIZ):
    dirs[:] = [d for d in dirs if d not in ("Seismic",)]
    for a in arqs:
        if re.search(r"pick|top|marker|survey|deviat|edm", a, re.I):
            achados.append(f"{raiz}/{a}")
print("\n".join(achados[:200]))

# COMMAND ----------

OUT = f"/Volumes/{CATALOGO}/{SCHEMA}/export"
tr.to_csv(f"{OUT}/trajetoria.csv", index=False)
fm.to_csv(f"{OUT}/topos.csv", index=False)
ml.to_csv(f"{OUT}/litologia_mudlog.csv", index=False)
display(dbutils.fs.ls(OUT))
