"""
Motor de matching escalonado:

  1. Marca exacta (normalizada)    → si no hay: MARCA_NUEVA
  2. Submarca exacta (normalizada) → si no hay: SUBMARCA_NUEVA
  3. Año exacto                    → si no hay: ANIO_NUEVO
  4. Version fuzzy >= umbral       → si no hay: VERSION_NUEVA
  5. Todo coincide                 → EXISTENTE → asignar clave de aseguradora
"""

import pandas as pd
from rapidfuzz import process, fuzz


_CATEGORIAS = ["EXISTENTE", "ANIO_NUEVO", "VERSION_NUEVA", "SUBMARCA_NUEVA", "MARCA_NUEVA"]


def _clasificar_registro(
    row: pd.Series,
    grupos_marca: dict,
    umbral: float,
) -> dict:
    """Clasifica un registro de aseguradora contra el catálogo base."""
    marca    = row.get("marca_norm", "")
    submarca = row.get("submarca_norm", "")
    version  = row.get("version_norm", "")
    anio     = str(row.get("anio", ""))

    resultado = {
        "clave_base_match": None,
        "version_base_match": None,
        "score": 0.0,
        "categoria_novedad": None,
    }

    # ── Paso 1: Marca ──────────────────────────────────────────────────────────
    cand_marca = grupos_marca.get(marca)
    if cand_marca is None or cand_marca.empty:
        resultado["categoria_novedad"] = "MARCA_NUEVA"
        return resultado

    # ── Paso 2: Submarca ───────────────────────────────────────────────────────
    cand_sub = cand_marca[cand_marca["submarca_norm"] == submarca]
    if cand_sub.empty:
        resultado["categoria_novedad"] = "SUBMARCA_NUEVA"
        return resultado

    # ── Paso 3: Año exacto ─────────────────────────────────────────────────────
    cand_anio = cand_sub[cand_sub["anio"].astype(str) == anio]
    if cand_anio.empty:
        resultado["categoria_novedad"] = "ANIO_NUEVO"
        return resultado

    # ── Paso 4: Version fuzzy ──────────────────────────────────────────────────
    choices     = cand_anio["version_norm"].tolist()
    claves_base = cand_anio["clave"].tolist()

    matches = process.extract(version, choices, scorer=fuzz.token_sort_ratio, limit=1)
    if not matches:
        resultado["categoria_novedad"] = "VERSION_NUEVA"
        return resultado

    mejor_version, mejor_score, mejor_idx = matches[0]
    resultado["score"]              = round(mejor_score, 2)
    resultado["version_base_match"] = mejor_version
    resultado["clave_base_match"]   = claves_base[mejor_idx]

    if mejor_score < umbral:
        resultado["categoria_novedad"] = "VERSION_NUEVA"
        return resultado

    # ── Paso 5: Coincidencia completa ──────────────────────────────────────────
    resultado["categoria_novedad"] = "EXISTENTE"
    return resultado


def procesar_aseguradora(
    nombre: str,
    df_ase: pd.DataFrame,
    df_base: pd.DataFrame,
    cfg: dict,
) -> pd.DataFrame:
    umbral = cfg["matching"]["umbral_alto"]

    # Pre-agrupar base por marca para búsqueda rápida
    grupos_marca = {marca: grp for marca, grp in df_base.groupby("marca_norm")}

    filas = []
    total = len(df_ase)

    for i, (_, row) in enumerate(df_ase.iterrows(), 1):
        if i % 500 == 0 or i == total:
            print(f"    {i}/{total} registros procesados...")

        resultado = _clasificar_registro(row, grupos_marca, umbral)
        filas.append({**row.to_dict(), **resultado})

    df = pd.DataFrame(filas)
    df["aseguradora"] = nombre
    return df
