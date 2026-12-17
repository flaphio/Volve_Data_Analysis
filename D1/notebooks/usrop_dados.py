"""Locate the seven published USROP CSVs in a clone or a local copy."""
from pathlib import Path
import re
import subprocess


def localizar_usrop(destino, *, baixar=False):
    destino = Path(destino)
    for pasta in (destino / "Code", destino):
        arquivos = sorted(pasta.glob("USROP_A*.csv"))
        indices = [re.match(r"USROP_A\s*(\d)\b", f.name) for f in arquivos]
        if len(indices) == 7 and all(indices) and {int(m[1]) for m in indices} == set(range(7)):
            return arquivos

    if baixar and (not destino.exists() or not any(destino.iterdir())):
        destino.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/AndrzejTunkiel/USROP.git", str(destino)],
            check=True,
        )
        return localizar_usrop(destino)

    raise FileNotFoundError(f"São necessários os sete CSVs USROP_A (0–6) em {destino} ou em sua subpasta Code.")
