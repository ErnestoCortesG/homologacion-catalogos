import sqlite3
from pathlib import Path
import pandas as pd


def get_connection(cfg: dict) -> sqlite3.Connection:
    ruta = Path(cfg["db"]["ruta"])
    ruta.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(ruta)


def _preguntar_limpiar(cfg: dict) -> bool:
    ruta = Path(cfg["db"]["ruta"])
    if not ruta.exists():
        return False
    respuesta = input(
        "\n[db] La base de datos ya contiene datos de corridas anteriores.\n"
        "     ¿Deseas limpiarla antes de esta corrida? [s/N]: "
    ).strip().lower()
    return respuesta == "s"


def inicializar_db(cfg: dict, limpiar: bool = False) -> None:
    con = get_connection(cfg)
    cur = con.cursor()
    if limpiar:
        cur.executescript("""
            DROP TABLE IF EXISTS resultados_matching;
            DROP TABLE IF EXISTS resumen_aseguradora;
        """)
        print("[db] Base de datos limpiada.")
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS resultados_matching (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aseguradora TEXT,
            clave TEXT,
            marca TEXT,
            submarca TEXT,
            version TEXT,
            anio INTEGER,
            clave_base_match TEXT,
            texto_match TEXT,
            score REAL,
            clasificacion TEXT,
            candidatos TEXT,
            categoria_novedad TEXT,
            fecha_proceso TEXT DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS resumen_aseguradora (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aseguradora TEXT,
            total_registros INTEGER,
            alto INTEGER,
            medio INTEGER,
            bajo INTEGER,
            sin_match INTEGER,
            pct_alto REAL,
            pct_cubierto REAL,
            fecha_proceso TEXT DEFAULT (date('now'))
        );
    """)
    con.commit()
    con.close()


def guardar_resultados(df: pd.DataFrame, cfg: dict) -> None:
    con = get_connection(cfg)
    cols = [
        "aseguradora", "clave", "marca", "submarca", "version", "anio",
        "clave_base_match", "texto_match", "score", "clasificacion", "candidatos",
        "categoria_novedad",
    ]
    df_guardar = df[[c for c in cols if c in df.columns]]
    df_guardar.to_sql("resultados_matching", con, if_exists="append", index=False)
    con.close()


def guardar_resumen(df_resumen: pd.DataFrame, cfg: dict) -> None:
    con = get_connection(cfg)
    df_resumen.to_sql("resumen_aseguradora", con, if_exists="replace", index=False)
    con.close()



def leer_resultados(cfg: dict) -> pd.DataFrame:
    con = get_connection(cfg)
    df = pd.read_sql("SELECT * FROM resultados_matching", con)
    con.close()
    return df


def leer_resumen(cfg: dict) -> pd.DataFrame:
    con = get_connection(cfg)
    df = pd.read_sql("SELECT * FROM resumen_aseguradora", con)
    con.close()
    return df
