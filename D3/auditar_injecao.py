"""Distinguish structural blanks, missing days and measured zero injection."""
from pathlib import Path

import pandas as pd


D3 = Path(__file__).resolve().parent
DATA = D3.parent / "dados" / "Volve production data.xlsx"
WELL = "NPD_WELL_BORE_NAME"
RATE = "BORE_WI_VOL"


def auditar(base):
    inj = base.FLOW_KIND.astype("string").str.strip().str.casefold().eq("injection").fillna(False)
    grupos = [("tabela_completa", base), ("linhas_sem_rotulo_injecao", base[~inj]), ("linhas_injecao", base[inj])]
    linhas = [{"escopo": nome, "registros": len(g), "ausentes": g[RATE].isna().sum(),
               "zeros_medidos": g[RATE].eq(0).sum(), "positivos": g[RATE].gt(0).sum(),
               "dias_calendario": None, "dias_sem_registro": None} for nome, g in grupos]
    for well, records in base.loc[inj].groupby(WELL):
        by_date = records.groupby("DATEPRD")[RATE].sum(min_count=1)
        days = (by_date.index.max() - by_date.index.min()).days + 1
        linhas.append({"escopo": well, "registros": len(records), "ausentes": records[RATE].isna().sum(),
                       "zeros_medidos": records[RATE].eq(0).sum(), "positivos": records[RATE].gt(0).sum(),
                       "dias_calendario": days, "dias_sem_registro": days - len(by_date)})
    return pd.DataFrame(linhas).convert_dtypes()


if __name__ == "__main__":
    base = pd.read_excel(DATA, sheet_name="Daily Production Data")
    base["DATEPRD"] = pd.to_datetime(base.DATEPRD)
    tabela = D3 / "results" / "tabelas" / "auditoria_injecao.csv"
    tabela.parent.mkdir(parents=True, exist_ok=True)
    auditar(base).to_csv(tabela, index=False)
