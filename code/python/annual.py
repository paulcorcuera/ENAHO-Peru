"""Reconstruye el padrón de la ENAHO y la muestra laboral a precios corrientes."""
from pathlib import Path
import os
import warnings

import numpy as np
import pandas as pd
from pandas.io.stata import StataReader

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/python"
HH = ["conglome", "vivienda", "hogar"]
KEY = HH + ["codperso"]
MODULES = {}
for line in (ROOT / "spec/variables.txt").read_text(encoding="utf-8").splitlines():
    module, *fields = line.split()
    MODULES[module] = fields


def require(ok, message):
    if not ok:
        raise ValueError(message)


def locate(folder, filename):
    """Los ZIP del INEI pueden tener una o más carpetas internas."""
    if (folder / filename).is_file():
        return folder / filename
    candidates = [f for f in folder.rglob("*") if f.name.lower() == filename.lower()
                  and "__MACOSX" not in f.parts]
    if len(candidates) != 1:
        raise FileNotFoundError(f"{folder}: se esperaba una copia de {filename}, hay {len(candidates)}")
    return candidates[0]


def read_columns(path, fields):
    """Lee por bloques. Las etiquetas de versiones antiguas mezclan Latin-1 y UTF-8."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UnicodeWarning)
        with StataReader(path) as reader:
            names = {v.lower(): v for v in reader.variable_labels()}
        if callable(fields):
            fields = fields(names)
        missing = set(fields) - names.keys()
        require(not missing, f"{path.name}: faltan {sorted(missing)}")
        with pd.read_stata(path, columns=[names[v] for v in fields], chunksize=12000,
                           convert_categoricals=False, convert_dates=False) as reader:
            df = pd.concat(reader, ignore_index=True)
    df.columns = df.columns.str.lower()
    return df


def checked(df, key, source):
    require(len(df) and not df[key].isna().any().any() and not df.duplicated(key).any(),
            f"Clave incompleta o repetida en {source}: {key}")
    return df


def module_data(root, year, mod):
    folder = root / f"raw_{year}"
    if not folder.is_dir():
        folder = root / str(year)
    key = HH if mod == "sumaria" else KEY
    if mod == "sumaria":
        name = f"sumaria-{year}.dta"
    else:
        name = f"enaho01{'' if mod == '200' else 'a'}-{year}-{mod}.dta"
    cols = key + MODULES[mod]
    if mod == "400" and year >= 2012:
        cols += ["p419a" + i for i in "123458"]
    if mod == "500":
        cols += ["p550"] if year < 2020 else [f"p550_{j}" for j in range(1, 8)]
        if year in (2020, 2021):
            cols += ["tipocuestionario", "p538a_1", "p538a_3"]
        if year >= 2024:
            cols += ["p558e1_9", "p510a1"]
        else:
            cols += ["ocupinf", "emplpsec"]
    df = read_columns(locate(folder, name), cols)
    for col in cols:
        if col in key or col == "ubigeo":
            df[col] = df[col].astype("string").str.strip()
            require(df[col].str.fullmatch(r"[0-9]+").fillna(False).all(), f"{name}: {col}")
        else:
            df[col] = pd.to_numeric(df[col], errors="raise").astype("float64")
    if mod == "500":
        # La tabulación laboral usa la revisión del módulo de empleo, incluso si
        # difiere del padrón de miembros o de la entrevista de educación.
        df = df.rename(columns={v: v + "_500" for v in ("estrato", "p207", "p301a")})
    return checked(df.copy(), key, name)


def save(df, stem, key):
    checked(df, key, stem)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{stem}.csv"
    temp = path.with_suffix(".part")
    df.sort_values(key).to_csv(temp, index=False, encoding="utf-8", lineterminator="\n",
                               chunksize=10000)
    os.replace(temp, path)
    print(f"{stem}: {len(df):,} filas", flush=True)


def informality(d):
    """Reconstrucción desde 2024. El módulo de empleo ya no incluye ambos códigos."""
    farm = d.p506r4.between(111, 990)
    state = d.p506r4.isin([8411, 8412, 8413, 8421, 8422, 8423, 8430])
    large = (d.p512b.between(31, 9999) | d.p512b.isna()) & ~d.p507.isin([2, 6])
    family = d.p507.isin([5, 7])
    company = (d.p510.isin([1, 2, 3]) | d.p510a1.eq(1) | (~farm & large)) & ~family
    company |= state | (d.p507.eq(7) & d.p510.eq(2))
    unit = pd.Series(np.select([d.p507.eq(6), company, farm, d.p510a1.isin([1, 2]),
                                d.p510a1.eq(3)], [3, 1, 2, 1, 2], default=np.nan), index=d.index)
    unit = unit.mask(unit.eq(1) & family & d.p512b.lt(6), 2)
    insured = d[["p419a" + n for n in "123458"]].eq(1).any(axis=1)
    status = np.select([family | unit.eq(2), d.p507.isin([1, 2]) & unit.eq(1),
                        d.p507.isin([3, 4, 6])], [1, 2, 1 + insured.astype(int)], default=np.nan)
    d["ocupinf"] = np.where(d.ocu500.eq(1), status, np.nan)
    d["emplpsec"] = np.select([d.ocupinf.eq(1) & unit.eq(2), d.ocupinf.eq(1) & unit.isin([1, 3])],
                              [1, 2], default=np.nan)


def activity(d, year):
    """Clasificación por preguntas de actividad. No reemplaza el código original ocu500."""
    work = d[["p501", "p502", "p503"] + [f"p504{i}" for i in range(1, 12)]]
    works, none = work.eq(1).any(axis=1), work.eq(2).all(axis=1)
    if year < 2020:
        searches, passive = d.p550.between(1, 6), d.p550.eq(7)
    else:
        searches = np.logical_or.reduce([d[f"p550_{j}"].eq(j) for j in range(1, 7)])
        passive = d.p550_7.eq(7) & ~searches
    unpaid = d.p507.isin([5, 7])
    employed = works & (d.p507.isin([1, 2, 3, 4, 6]) | (unpaid & d.i513t.between(15, 168)))
    consider = none | (works & unpaid & d.i513t.lt(15))
    ready = d.p547.eq(1) & d.p548.eq(1)
    later = d.p545.eq(2) & d.p546.between(3, 8)
    jobless = ((d.p545.eq(1) & searches) | (d.p545.eq(2) & d.p546.isin([1, 2]))
               | (later & ready & (d.p549.eq(10) | (d.p549.eq(11) & searches))))
    inactive = ((d.p545.eq(1) & passive)
                | (later & (d.p547.eq(2) | (d.p547.eq(1) & d.p548.eq(2))
                   | (ready & (d.p549.between(1, 9) | d.p549.eq(12) | (d.p549.eq(11) & passive))))))
    return np.select([employed, consider & jobless, consider & inactive], [1, 2, 3], default=np.nan)


def labor(roster, year):
    """Personas residentes de 14 a 120 años con factor laboral válido."""
    d = roster.loc[roster.resident.eq(1) & roster.p208a.between(14, 120)
                   & roster.fac500a.between(1e-10, 1e10)].copy()
    require(d.mes.between(1, 12).all() and d.estrato_500.between(1, 8).all()
            and d.dominio.notna().all(), f"{year}: periodo o diseño incompleto")
    d["mes_ref"] = 12 * (year - 1960) + d.mes - 2
    d["trimestre"] = np.ceil(d.mes / 3)
    d["peso"] = d.fac500a
    d["he_estrato"] = d.groupby(["dominio", "estrato_500"], sort=True).ngroup() + 1
    d["he_upm"] = d.groupby(["he_estrato", "conglome"], sort=True).ngroup() + 1
    d["sexo"], d["edad"] = d.p207_500, d.p208a
    d["departamento"] = d.ubigeo.str[:2].astype(int)
    d["area"] = d.estrato_500.ge(6).astype(int)
    d["status"] = activity(d, year)
    employed = d.status.eq(1)
    known = d.status.notna()
    d["ocupado"] = employed.astype(int).where(known)
    d["activo"] = d.status.isin([1, 2]).astype(int).where(known)
    d["desocupado"] = d.status.eq(2).astype(int).where(known)
    d["formal"] = d.ocupinf.eq(2).astype(int).where(employed & d.ocupinf.isin([1, 2]))
    d["informal"] = 1 - d.formal
    d["acceso"] = d.formal.where(employed, 0).where(known)
    d["dep"] = (d.p507.isin([3, 4, 5, 6]) | (d.p507.eq(7) & (d.p5046.eq(1) | d.p50410.eq(1)))).astype(int)
    d["libre"] = (d.p507.eq(5) | (d.p507.eq(7) & d.p50410.eq(1) & d.p5046.ne(1))).astype(int)
    d["familiar"] = d.libre
    d["cuenta"] = d.p507.eq(2).astype(int)
    d["patron"] = d.p507.eq(1).astype(int)
    d["independiente"] = d.cuenta + d.patron
    d["asalariado"] = (d.dep.eq(1) & d.libre.eq(0)).astype(int)
    d["otro"] = (d.dep.eq(0) & d.independiente.eq(0)).astype(int)
    d["estado"] = np.select([employed & d.asalariado.eq(1) & d.formal.eq(1),
                             employed & d.asalariado.eq(1) & d.formal.eq(0),
                             employed & d.independiente.eq(1), employed & d.familiar.eq(1),
                             d.status.eq(2), d.status.eq(3)], [1, 2, 3, 4, 5, 6], default=np.nan)
    d["estado4"] = np.select([d.dep.eq(1) & d.formal.eq(1), d.dep.eq(1) & d.formal.eq(0),
                              employed & d.independiente.eq(1), d.status.eq(3)],
                             [1, 2, 3, 4], default=np.nan)
    d["division"] = np.floor(d.p506r4 / 100).where(employed)
    d["ocupacion"] = np.floor(d.p505r4 / 100).where(employed)
    d["nivel"] = d.p301a_500
    d["tamano"] = d.p512a.where(d.p512a.between(1, 5))
    d["sectorinf"] = d.emplpsec.eq(1).astype(int).where(d.emplpsec.isin([1, 2]))
    d["estudia"] = d.p307.eq(1).astype(int).where(d.p307.isin([1, 2])).mask(d.p306.eq(2), 0)
    d["agro"] = d.division.isin([1, 2]).astype(int).where(d.division.between(1, 99))
    d["edad_grupo"] = np.searchsorted([18, 25, 35, 45, 55, 65], d.edad, side="right") + 1
    d["educacion"] = pd.cut(d.nivel, [0, 4, 6, 8, 11], labels=False) + 1
    groups = [(1, 3), (5, 9), (10, 33), (35, 39), (41, 43), (45, 47), (49, 99)]
    d["rama"] = np.select([d.division.between(a, b) for a, b in groups], list(range(1, 8)), default=np.nan)
    frequency = d.p523.map({1: 260 / 12, 2: 52 / 12, 3: 2, 4: 1})
    cash = d.p524a1.where(d.p524a1.between(0, 99998)) * frequency
    earnings = cash.where(d.asalariado.eq(1))
    earnings = earnings.mask(d.independiente.eq(1), d.p530a.where(d.p530a.abs() < 99999))
    d["ingreso"] = earnings.mask(d.libre.eq(1), 0).where(employed)
    d["horas_pri"] = d.i513t.where(d.i513t.between(0, 168))
    hours = d.i513t + d.i518.mask(d.p514.eq(2), 0)
    d["horas"] = hours.where(d.p514.isin([1, 2]) & hours.between(0, 168))
    d["desea"] = d.p521.eq(1).astype(int).where(d.p521.isin([1, 2]))
    d["disponible"] = d.p521a.eq(1).astype(int).where(d.p521a.isin([1, 2]))
    d["afiliado"] = d.p558a5.eq(0).astype(int).where(d.p558a5.isin([0, 5]))
    delay = (year - d.p558b2) * 12 + d.mes - d.p558b1
    valid = d.p558b2.between(1900, year) & d.p558b1.between(1, 12) & (delay >= 0) & d.p558b3.ne(1)
    d["cotiza"] = delay.between(0, 1).astype(int).where(valid).mask(d.afiliado.eq(0), 0)
    d["regular"] = (d.p507.isin([3, 4]) & d.p510.isin([5, 6]) &
                    d.p512a.isin([4, 5]) & d.p511a.isin([1, 2, 3, 7])).astype(int)
    d["snp"] = (d.p558a2.eq(2) & d.p558a1.ne(1)).astype(int)
    health = d[[f"p419{i}" for i in range(1, 9)]]
    d["salud"] = health.eq(1).any(axis=1).astype(int).where(health.notna().all(axis=1))
    d["pobre"] = d.pobreza.isin([1, 2]).astype(int).where(d.pobreza.between(1, 3))
    require(d.departamento.between(1, 25).all() and d.peso.gt(0).all(), f"{year}: dominio inválido")
    return d


def annual(root, year):
    roster = module_data(root, year, "200")
    roster["anio"] = year
    roster["resident"] = ((roster.p204.eq(1) & roster.p205.eq(2)) |
                          (roster.p204.eq(2) & roster.p206.eq(1))).astype(int)
    residents = roster[roster.resident.eq(1)].copy()
    residents["menor6"] = residents.p208a.between(0, 5).astype(int)
    children = residents.groupby(HH, as_index=False).menor6.max()
    summary = module_data(root, year, "sumaria").merge(children, how="left", on=HH, validate="1:1")
    summary["anio"] = year
    save(summary, f"hogares_{year}", HH)
    for mod, label in [("300", "education"), ("400", "health"), ("500", "labor"), ("sumaria", "summary")]:
        key = HH if mod == "sumaria" else KEY
        other = (summary.drop(columns=["anio", "ubigeo", "dominio", "estrato"])
                 if mod == "sumaria" else module_data(root, year, mod))
        roster = roster.merge(other, on=key, how="outer", validate="m:1" if mod == "sumaria" else "1:1",
                              indicator=True)
        require(not roster._merge.eq("right_only").any(), f"{year}: {mod} sin padrón")
        roster["merge_" + label] = np.where(roster.pop("_merge").eq("both"), 3, 1)
    if year >= 2024:
        informality(roster)
    save(roster, f"survey_{year}", KEY)
    sample = labor(roster, year)
    save(sample, f"personas_{year}", KEY)


