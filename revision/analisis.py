"""
Clasifica cada registro de aseguradora como:
  EXISTENTE      — mismo marca + submarca + version + anio que el catálogo base
  ANIO_NUEVO     — mismo marca + submarca + version, pero año diferente
  VERSION_NUEVA  — mismo marca + submarca, pero version diferente
  SUBMARCA_NUEVA — misma marca, pero submarca diferente
  MARCA_NUEVA    — la marca no existe en el catálogo base

La clasificación se hace sobre los campos normalizados (_norm) para ser
consistente con el matching fuzzy, pero usando comparación exacta por nivel.
"""

import pandas as pd


_CATEGORIA_ORDEN = [
    "EXISTENTE",
    "ANIO_NUEVO",
    "VERSION_NUEVA",
    "SUBMARCA_NUEVA",
    "MARCA_NUEVA",
]

_COLORES_CATEGORIA = {
    "EXISTENTE":      "#28a745",
    "ANIO_NUEVO":     "#17a2b8",
    "VERSION_NUEVA":  "#ffc107",
    "SUBMARCA_NUEVA": "#fd7e14",
    "MARCA_NUEVA":    "#dc3545",
}


def _sets_base(df_base: pd.DataFrame) -> dict:
    return {
        "marcas":    set(df_base["marca_norm"]),
        "submarcas": set(zip(df_base["marca_norm"], df_base["submarca_norm"])),
        "versiones": set(zip(df_base["marca_norm"], df_base["submarca_norm"], df_base["version_norm"])),
        "completos": set(zip(df_base["marca_norm"], df_base["submarca_norm"], df_base["version_norm"],
                             df_base["anio"].astype(str))),
    }


def _clasificar_fila(row: pd.Series, sets: dict) -> str:
    m  = row.get("marca_norm", "")
    s  = row.get("submarca_norm", "")
    v  = row.get("version_norm", "")
    a  = str(row.get("anio", ""))

    if (m, s, v, a) in sets["completos"]:  return "EXISTENTE"
    if (m, s, v)    in sets["versiones"]:  return "ANIO_NUEVO"
    if (m, s)       in sets["submarcas"]:  return "VERSION_NUEVA"
    if m             in sets["marcas"]:    return "SUBMARCA_NUEVA"
    return "MARCA_NUEVA"


def clasificar_novedades(
    df_ase: pd.DataFrame,
    df_base: pd.DataFrame,
    umbral_alto: float = 90,
) -> pd.DataFrame:
    """
    Agrega columna 'categoria_novedad' a df_ase.

    - Si score >= umbral_alto: EXISTENTE (coincidencia fuzzy confirmada)
    - Si no: comparación estructural exacta para determinar qué tipo de novedad es
    """
    sets = _sets_base(df_base)
    df = df_ase.copy()

    def _clasificar(row):
        if row.get("score", 0) >= umbral_alto:
            return "EXISTENTE"
        return _clasificar_fila(row, sets)

    df["categoria_novedad"] = df.apply(_clasificar, axis=1)
    return df


def resumen_novedades_por_aseguradora(df: pd.DataFrame) -> pd.DataFrame:
    """DataFrame con conteos y porcentajes de cada categoría por aseguradora."""
    filas = []
    for ase, grupo in df.groupby("aseguradora"):
        total = len(grupo)
        conteos = grupo["categoria_novedad"].value_counts()
        fila = {"aseguradora": ase, "total": total}
        for cat in _CATEGORIA_ORDEN:
            n = int(conteos.get(cat, 0))
            fila[cat.lower()] = n
            fila[f"pct_{cat.lower()}"] = round(n / total * 100, 1) if total else 0
        filas.append(fila)
    return pd.DataFrame(filas)


def resumen_novedades_global(df: pd.DataFrame) -> dict:
    """Totales globales (todas las aseguradoras juntas)."""
    total = len(df)
    conteos = df["categoria_novedad"].value_counts()
    resultado = {"total": total}
    for cat in _CATEGORIA_ORDEN:
        n = int(conteos.get(cat, 0))
        resultado[cat.lower()] = n
        resultado[f"pct_{cat.lower()}"] = round(n / total * 100, 1) if total else 0
    return resultado
