"""Executa localmente o notebook do D2 (sem Databricks) e guarda o estado em estado_d2.pkl para gerar_figuras.py.
Uso, a partir desta pasta: python rodar_notebook_local.py   (cerca de 1 minuto em CPU)"""
import json, pickle, types, pathlib
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
nb = json.load(open(RAIZ / "D2" / "notebooks" / "01_previsao_producao_F-1C.ipynb", encoding="utf-8"))
src = "".join(nb["cells"][0]["source"]).replace("%pip install -q openpyxl xgboost tslearn shap torch", "")
src = src.replace('"/Volumes/equinor_asa_volve_data_village/public/volve/Production_data/Volve production data.xlsx"',
                  repr(str(RAIZ / "dados" / "Volve production data.xlsx")))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.show = lambda *a, **k: plt.close("all")
g = {"display": lambda x, *a, **k: print(x.to_string() if hasattr(x, "to_string") else x), "__name__": "__main__"}
exec(compile(src, "d2_notebook", "exec"), g)
ok = {}
for k, v in g.items():
    if k.startswith("_") or isinstance(v, (types.ModuleType, types.FunctionType, type)): continue
    try: pickle.dumps(v); ok[k] = v
    except Exception: pass
pickle.dump(ok, open(AQUI / "estado_d2.pkl", "wb")); print("estado salvo:", len(ok), "objetos")
