import pandas as pd


def resumen_por_aseguradora(df: pd.DataFrame) -> pd.DataFrame:
    grupos = df.groupby("aseguradora")
    filas = []
    for nombre, grupo in grupos:
        total = len(grupo)
        conteos = grupo["clasificacion"].value_counts()
        filas.append({
            "aseguradora": nombre,
            "total_registros": total,
            "alto": conteos.get("ALTO", 0),
            "medio": conteos.get("MEDIO", 0),
            "bajo": conteos.get("BAJO", 0),
            "sin_match": conteos.get("SIN_MATCH", 0),
            "pct_alto": round(conteos.get("ALTO", 0) / total * 100, 1),
            "pct_cubierto": round(
                (conteos.get("ALTO", 0) + conteos.get("MEDIO", 0)) / total * 100, 1
            ),
        })
    return pd.DataFrame(filas)


def registros_sin_match(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["clasificacion"] == "SIN_MATCH"].copy()


def registros_revision_manual(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["clasificacion"].isin(["MEDIO", "BAJO"])].copy()
