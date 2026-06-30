import pandas as pd
import yaml
from pathlib import Path


def cargar_config(ruta_config: str = "config.yaml") -> dict:
    with open(ruta_config, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def leer_catalogo_base(cfg: dict) -> pd.DataFrame:
    cfg_base = cfg["catalogo_base"]
    ruta = Path(cfg_base["ruta"])
    cols = cfg_base["columnas"]

    if not ruta.exists():
        raise FileNotFoundError(
            f"Catálogo base no encontrado: {ruta}\n"
            "Coloca el archivo en data/input/ antes de ejecutar."
        )

    df = pd.read_excel(ruta, sheet_name=cfg_base["hoja"])
    df = df.rename(columns={v: k for k, v in cols.items()})
    columnas_presentes = [c for c in cols.keys() if c in df.columns]
    df = df[columnas_presentes].copy()
    df["fuente"] = "base"
    return df


def leer_catalogo_aseguradora(nombre: str, cfg: dict) -> pd.DataFrame | None:
    cfg_ase = cfg["aseguradoras"][nombre]
    ruta = Path(cfg_ase["ruta"])
    cols = cfg_ase["columnas"]

    if not ruta.exists():
        print(f"[ingesta] AVISO: archivo no encontrado para '{nombre}': {ruta} — se omite.")
        return None

    df = pd.read_excel(ruta, sheet_name=cfg_ase["hoja"])
    df = df.rename(columns={v: k for k, v in cols.items()})
    columnas_presentes = [c for c in cols.keys() if c in df.columns]
    df = df[columnas_presentes].copy()
    df["fuente"] = cfg_ase["nombre"]
    return df


def leer_todas_aseguradoras(cfg: dict) -> dict[str, pd.DataFrame]:
    resultado = {}
    for nombre in cfg["aseguradoras"]:
        df = leer_catalogo_aseguradora(nombre, cfg)
        if df is not None:
            resultado[nombre] = df
    return resultado
