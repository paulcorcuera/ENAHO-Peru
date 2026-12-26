"""Vivienda 2025. Una fila por hogar y trimestre, incluida la no respuesta."""
from annual import locate, read_columns, require, save


def quarterly(root):
    key = ["conglome", "vivienda", "hogar"]
    for q in range(1, 5):
        path = locate(root / f"trimestral/2025/t{q}", "enaho01-2025-100.dta")
        d = read_columns(path, key + "mes ubigeo dominio estrato result factor".split())
        d["anio"] = 2025
        d["trimestre"] = q
        d["factor"] = d.factor.astype(float)
        require(d.mes.astype(int).between(3*q-2, 3*q).all(), f"Mes fuera del trimestre {q}")
        require(d.loc[d.result.isin([1, 2]), "factor"].gt(0).all(), f"Factor trimestral {q}")
        save(d, f"hogares_2025_T{q}", key)
