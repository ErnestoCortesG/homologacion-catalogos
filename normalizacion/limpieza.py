import re
import unicodedata
import pandas as pd


_ABREVIATURAS = {
    r"\bTDI\b": "TURBO DIESEL",
    r"\bTSI\b": "TURBO",
    r"\bAT\b": "AUTOMATICO",
    r"\bMT\b": "MANUAL",
    r"\bSUV\b": "SUV",
    r"\bSED\b": "SEDAN",
    r"\bHB\b": "HATCHBACK",
}


def quitar_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def limpiar_texto(texto: str) -> str:
    """Limpieza básica antes de cualquier comparación."""
    if not isinstance(texto, str):
        texto = str(texto)
    texto = texto.strip()
    texto = re.sub(r",", " ", texto)                  # comas → espacio
    texto = re.sub(r"[.\'\"\-_/\\&]", "", texto)     # puntos, comillas, guiones, diagonales, & → nada
    texto = re.sub(r"\s+", " ", texto).strip()  # espacios dobles y extremos
    texto = re.sub(r"\b0+(\d+)\b", r"\1", texto)  # ceros iniciales: 04 → 4, 008 → 8
    return texto


def normalizar_texto(texto: str) -> str:
    texto = limpiar_texto(texto)
    texto = texto.upper()
    texto = quitar_acentos(texto)
    texto = re.sub(r"[^\w\s]", " ", texto)      # cualquier otro carácter especial
    for patron, reemplazo in _ABREVIATURAS.items():
        texto = re.sub(patron, reemplazo, texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def normalizar_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ["marca", "submarca", "version"]:
        if col in df.columns:
            df[f"{col}_norm"] = df[col].apply(normalizar_texto)
    if "anio" in df.columns:
        df["anio"] = pd.to_numeric(df["anio"], errors="coerce").astype("Int64")
    df["clave_match_texto"] = (
        df["marca_norm"] + " " + df["submarca_norm"] + " " + df["version_norm"]
    )
    anio_str = df["anio"].astype(str).where(df["anio"].notna(), "")
    df["clave_match"] = df["clave_match_texto"] + " " + anio_str
    return df
