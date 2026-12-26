"""Pares consecutivos. La llave de una persona puede cambiar entre entrevistas."""
import csv
import pandas as pd
from annual import ROOT, OUT, KEY, checked, locate, read_columns, save

with (ROOT / "spec/links.csv").open(encoding="utf-8-sig") as stream:
    links = {int(row["year"]): row for row in csv.DictReader(stream)}
fields = ("anio mes mes_ref sexo edad estado status estado4 formal independiente cuenta patron "
          "familiar libre asalariado dep ingreso salud horas estudia peso he_estrato he_upm area "
          "division agro departamento").split()
pairkeys = [k + suffix for suffix in ("_o", "_d") for k in KEY]


def release(root, end):
    tag = f"{end-4}-{end}"
    folder = next((p for p in [root / f"PANEL {tag}", root / tag] if p.is_dir()),
                  ROOT / "data/raw/panel" / tag)
    name = f"enaho01-{tag}-200-panel.dta" if end >= 2024 else f"enaho01a-{tag}-300-panel.dta"
    return locate(folder, name)


def roster(root, year, end, flag, weight=None):
    ids = ["con", "viv", "hog", "codp"] if end == 2011 else KEY
    columns = [f"{name}_{y%100:02d}" for y in [year, year+1] for name in ids]
    names = dict(zip(columns, pairkeys))
    if flag != "none":
        names[flag] = "included"
    if weight:
        names[weight] = "peso"
    df = read_columns(release(root, end), list(names)).rename(columns=names)
    if "included" in df:
        df = df.loc[df.pop("included").eq(1)].copy()
    if weight:
        df = df.loc[df.peso.between(1e-10, 1e10)].copy()
        df['peso'] = df.peso.astype('float64')
    for k in pairkeys:
        df[k] = pd.to_numeric(df[k].astype("string").str.strip().replace("", pd.NA))
    df = df.loc[df[pairkeys].gt(0).fillna(False).all(axis=1)].copy()
    df[pairkeys] = df[pairkeys].astype("int64")
    return checked(df, pairkeys, f"panel {year}, edición {end}")


def panel(root, spec):
    year = int(spec["year"])
    weight_release, link_release = int(spec["weight_release"]), int(spec["link_release"])
    df = roster(root, year, weight_release, spec["flag_weight"], spec["weight"])
    # El panel 2020–24 incorpora enlaces, pero no el factor de cada par.
    if weight_release != link_release:
        matches = roster(root, year, link_release, spec["flag_link"])
        df = df.merge(matches, on=pairkeys, how="inner", validate="1:1")
    for suffix, current in [("_o", year), ("_d", year+1)]:
        sample = pd.read_csv(OUT / f"personas_{current}.csv", usecols=KEY + fields,
                             float_precision="round_trip", dtype={k: "int64" for k in KEY})
        df = df.merge(sample.add_suffix(suffix), on=[k + suffix for k in KEY],
                      how="inner", validate="1:1")
    valid = df.sexo_o.eq(df.sexo_d) & df.edad_d.sub(df.edad_o).between(0, 2)
    df = df.loc[valid].rename(columns={"he_estrato_o": "he_estrato", "he_upm_o": "he_upm"})
    save(df, f"panel_{year}_{year+1}", pairkeys[:4])
