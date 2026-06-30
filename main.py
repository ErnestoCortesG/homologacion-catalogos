"""
Orquestador principal del proceso de homologacion de catalogos de autos.

Flujo:
  1. Ingesta       -> lee catálogo base y catálogos de aseguradoras desde Excel
  2. Normalizacion -> estandariza texto (mayúsculas, sin acentos, abreviaturas + año)
  3. Matching      -> comparación escalonada por registro:
                        a) Marca exacta           -> si no: MARCA_NUEVA
                        b) Submarca exacta         -> si no: SUBMARCA_NUEVA
                        c) Año exacto              -> si no: ANIO_NUEVO
                        d) Version fuzzy >= umbral -> si no: VERSION_NUEVA
                        e) Todo coincide           -> EXISTENTE (asigna clave)
  4. Consolidacion -> catálogo base + claves alineadas + registros nuevos al final
  5. DB            -> persiste resultados en SQLite
  6. Reporte       -> genera HTML gerencial con Plotly y Excel descargable
"""

import sys
from datetime import date

import pandas as pd

from ingesta.lector import cargar_config, leer_catalogo_base, leer_todas_aseguradoras
from normalizacion.limpieza import normalizar_df
from matching.motor import procesar_aseguradora
from revision.consolidador import construir_catalogo_final, resumen_consolidacion
from db.repositorio import inicializar_db, guardar_resultados, guardar_resumen, _preguntar_limpiar
from reporte.generador import generar_reporte


def main(config_path: str = "config.yaml") -> None:
    print("[main] Cargando configuracion...")
    cfg = cargar_config(config_path)

    limpiar = _preguntar_limpiar(cfg)

    # 1. Ingesta
    print("[ingesta] Leyendo catalogo base...")
    df_base_raw = leer_catalogo_base(cfg)

    print("[ingesta] Leyendo catalogos de aseguradoras...")
    catalogos_ase = leer_todas_aseguradoras(cfg)

    if not catalogos_ase:
        print("[main] No hay catalogos de aseguradoras disponibles. Revisa data/input/.")
        return

    # 2. Normalizacion
    print("[normalizacion] Normalizando catalogo base...")
    df_base_norm = normalizar_df(df_base_raw)

    print("[normalizacion] Normalizando catalogos de aseguradoras...")
    catalogos_norm = {nombre: normalizar_df(df) for nombre, df in catalogos_ase.items()}

    # 3. Matching
    print("[matching] Ejecutando matching fuzzy...")
    resultados = []
    for nombre, df_ase in catalogos_norm.items():
        print(f"  -> {nombre} ({len(df_ase)} registros)")
        df_resultado = procesar_aseguradora(nombre, df_ase, df_base_norm, cfg)
        resultados.append(df_resultado)

    df_todos = pd.concat(resultados, ignore_index=True)

    # 4. Resumen de clasificacion (ya viene del motor)
    conteos = df_todos["categoria_novedad"].value_counts()
    print("[clasificacion] Resultado:")
    for cat, n in conteos.items():
        print(f"  {cat}: {n}")

    # 5. Consolidacion: construir catalogo homologado final
    print("[consolidacion] Construyendo catalogo homologado...")
    df_catalogo = construir_catalogo_final(df_base_raw, df_base_norm, df_todos)
    df_resumen = resumen_consolidacion(df_base_raw, df_todos)
    print(df_resumen.to_string(index=False))

    # 6. DB
    print("[db] Inicializando base de datos...")
    inicializar_db(cfg, limpiar=limpiar)
    guardar_resultados(df_todos, cfg)
    guardar_resumen(df_resumen, cfg)
    print("[db] Resultados guardados.")

    # 7. Reporte
    print("[reporte] Generando reporte gerencial...")
    hoy = date.today().strftime("%d/%m/%Y")
    generar_reporte(df_catalogo, df_resumen, df_todos, cfg, fecha=hoy)

    print("[main] Proceso finalizado exitosamente.")


if __name__ == "__main__":
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
    main(config_path)
