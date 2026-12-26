"""Contraste independiente de los resultados anuales y longitudinales."""
import argparse
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "output"
KEY = ["conglome", "vivienda", "hogar", "codperso"]


def compare(stem, keys, strings):
    csv = pd.read_csv(ROOT / "python" / (stem + ".csv"),
                      dtype={k: str for k in strings}, float_precision="round_trip")
    with warnings.catch_warnings():
        # Las etiquetas de algunas olas antiguas están en Latin-1.
        warnings.simplefilter("ignore", UnicodeWarning)
        dta = pd.read_stata(ROOT / "stata" / (stem + ".dta"),
                            convert_dates=False, convert_categoricals=False)
    if set(csv) != set(dta) or len(csv) != len(dta) or not len(csv):
        raise ValueError(f"{stem}: {len(csv)} vs {len(dta)} registros, columnas {set(csv)^set(dta)}")
    for table in (csv, dta):
        if table.duplicated(keys).any() or table[keys].isna().any().any():
            raise ValueError(f"{stem}: clave incompleta o repetida")
        table.sort_values(keys, inplace=True, ignore_index=True)
    for column in csv:
        if column in strings:
            np.testing.assert_array_equal(csv[column], dta[column], err_msg=stem + "/" + column)
        else:
            np.testing.assert_allclose(csv[column], dta[column], rtol=1e-11, atol=1e-9,
                                       equal_nan=True, err_msg=stem + "/" + column)
    print(f"{stem}: {len(csv):,} filas, {len(csv.columns)} columnas, OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("--target", choices=("annual", "panel", "all", "quarterly"), default="all")
    args = parser.parse_args()
    if not 2007 <= args.first <= args.last <= 2025 or (args.target == "panel" and args.first == args.last):
        parser.error("Intervalo sin datos")
    if args.target == "quarterly":
        for q in range(1, 5):
            compare(f"hogares_2025_T{q}", KEY[:3], KEY[:3] + ["mes", "ubigeo"])
        raise SystemExit()
    if args.target != "panel":
        for y in range(args.first, args.last + 1):
            for file in ["hogares", "survey", "personas"]:
                keys = KEY[:3] if file == "hogares" else KEY
                compare(f"{file}_{y}", keys, keys + ["ubigeo"])
    if args.target != "annual":
        for y in range(args.first, args.last):
            compare(f"panel_{y}_{y+1}", [k + "_o" for k in KEY], [])
