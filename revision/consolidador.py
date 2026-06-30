"""
Construye el catálogo homologado final:

  1. Toma el catálogo base como punto de partida.
  2. Para cada aseguradora, alinea sus claves a los registros base donde
     la comparación estructural exacta (normalizada) sea EXISTENTE.
  3. Los registros de la aseguradora que no son EXISTENTE se AGREGAN al final
     con una columna 'Tipo' que indica por qué se incorporan:
       ANIO_NUEVO      — misma marca+submarca+version, año distinto
       VERSION_NUEVA   — misma marca+submarca, version distinta
       SUBMARCA_NUEVA  — misma marca, submarca distinta
       MARCA_NUEVA     — marca no existe en el catálogo base
"""

import pandas as pd


def construir_catalogo_final(
    df_base_raw: pd.DataFrame,
    df_base_norm: pd.DataFrame,
    df_resultados: pd.DataFrame,
) -> pd.DataFrame:
    """
    Retorna un DataFrame con:
      - Todas las filas del catálogo base (con columnas 'Clave <Ase>' donde aplique)
      - Filas nuevas al final para los registros sin coincidencia exacta
      - Columna 'Tipo' en blanco para base, y con categoría para filas nuevas
    """
    # Partir del base normalizado para que los campos _norm estén disponibles
    df_salida = df_base_norm.copy()
    df_salida["Tipo"] = ""

    for aseguradora, grupo in df_resultados.groupby("aseguradora"):
        col_clave = f"Clave {aseguradora}"

        # ── Registros EXISTENTES: alinear clave de aseguradora al registro base ──
        existentes = (
            grupo[grupo["categoria_novedad"] == "EXISTENTE"]
            .sort_values("score", ascending=False)
            .drop_duplicates(subset=["clave_base_match"])
        )

        mapa = existentes.set_index("clave_base_match")["clave"]
        df_salida[col_clave] = df_salida["clave"].map(mapa)

        # ── Registros NO EXISTENTES: agregar al final ──
        no_existentes = grupo[grupo["categoria_novedad"] != "EXISTENTE"].copy()
        if no_existentes.empty:
            continue

        filas_nuevas = pd.DataFrame({
            "clave":         pd.NA,
            "marca":         no_existentes["marca"].values,
            "submarca":      no_existentes["submarca"].values,
            "version":       no_existentes["version"].values,
            "anio":          no_existentes["anio"].values,
            "marca_norm":    no_existentes["marca_norm"].values,
            "submarca_norm": no_existentes["submarca_norm"].values,
            "version_norm":  no_existentes["version_norm"].values,
            col_clave:       no_existentes["clave"].values,
            "Tipo":          no_existentes["categoria_novedad"].values,
        })

        df_salida = pd.concat([df_salida, filas_nuevas], ignore_index=True)

    return df_salida


def resumen_consolidacion(
    df_base_raw: pd.DataFrame,
    df_resultados: pd.DataFrame,
) -> pd.DataFrame:
    """Estadísticas por aseguradora sobre el resultado de la homologación."""
    filas = []
    total_base = len(df_base_raw)

    for aseguradora, grupo in df_resultados.groupby("aseguradora"):
        conteos = grupo["categoria_novedad"].value_counts()
        existentes = int(conteos.get("EXISTENTE", 0))
        filas.append({
            "Aseguradora":         aseguradora,
            "Registros aseguradora": len(grupo),
            "Registros base":      total_base,
            "Coincidencias exactas": existentes,
            "% base cubierta":     round(existentes / total_base * 100, 1) if total_base else 0,
            "Año nuevo":           int(conteos.get("ANIO_NUEVO", 0)),
            "Version nueva":       int(conteos.get("VERSION_NUEVA", 0)),
            "Submarca nueva":      int(conteos.get("SUBMARCA_NUEVA", 0)),
            "Marca nueva":         int(conteos.get("MARCA_NUEVA", 0)),
        })
    return pd.DataFrame(filas)
