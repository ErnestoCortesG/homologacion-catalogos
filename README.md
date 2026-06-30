# Homologacion de Catalogos de Autos

Herramienta para homologar catálogos de vehículos de aseguradoras contra un catálogo base.
Alinea las claves de cada aseguradora a los registros del catálogo base donde coincidan,
y agrega al final los registros nuevos clasificados por tipo de novedad.
Genera un reporte gerencial HTML con Excel descargable embebido.

## Requisitos

- Python 3.11+
- Dependencias listadas en `requirements.txt`

```bash
pip install -r requirements.txt
```

## Estructura del proyecto

```
homologacion/
├── main.py                    # Orquestador principal
├── config.yaml                # Configuración de adaptadores por aseguradora
├── requirements.txt
├── README.md
├── CHANGELOG.md
├── data/
│   ├── homologacion.db        # Base SQLite generada al correr el proceso
│   ├── input/                 # Excel de entrada (catálogo base + aseguradoras)
│   └── output/
│       └── reporte_gerencial.html
├── ingesta/
│   └── lector.py              # Lectura de archivos Excel
├── normalizacion/
│   └── limpieza.py            # Limpieza y normalización de texto
├── matching/
│   └── motor.py               # Motor de matching escalonado
├── revision/
│   ├── analisis.py            # Constantes y colores de categorías
│   ├── consolidador.py        # Construcción del catálogo homologado final
│   └── validador.py           # Utilidades de revisión
├── db/
│   └── repositorio.py         # Persistencia en SQLite
└── reporte/
    └── generador.py           # Reporte gerencial HTML + Excel embebido
```

## Archivos de entrada

Colocar en `data/input/` los siguientes archivos Excel:

| Archivo              | Descripción                               |
|----------------------|-------------------------------------------|
| `catalogo_base.xlsx` | Catálogo de referencia (fuente de verdad) |
| `qualitas.xlsx`      | Catálogo Qualitas                         |
| `gnp.xlsx`           | Catálogo GNP                              |
| `axa.xlsx`           | Catálogo AXA                              |

Cada archivo debe tener las columnas definidas en `config.yaml` bajo la clave `columnas` de cada aseguradora.

**Tolerancia a archivos faltantes:** si el Excel de una aseguradora no existe, el proceso imprime un aviso y la omite. El catálogo base es obligatorio.

**Columnas extra en el Excel:** solo se leen las columnas declaradas en `config.yaml`; cualquier columna adicional se ignora.

## Ejecución

```bash
cd Python/homologacion
python main.py
```

Para usar un archivo de configuración alternativo:

```bash
python main.py mi_config.yaml
```

## Flujo del proceso

```
Ingesta → Normalización/Limpieza → Matching escalonado → Consolidación → DB → Reporte
```

1. **Ingesta** — lee los Excel mapeando columnas según `config.yaml`
2. **Normalización** — limpieza y estandarización de texto (ver sección abajo)
3. **Matching escalonado** — comparación jerárquica por registro (ver sección abajo)
4. **Consolidación** — construye el catálogo homologado final
5. **DB** — persiste resultados en SQLite (pregunta al inicio si limpiar o acumular)
6. **Reporte** — genera HTML con Plotly y Excel descargable embebido

## Limpieza y normalización de texto

Antes de cualquier comparación, cada campo de texto (marca, submarca, version) pasa por dos etapas:

### Etapa 1 — Limpieza (`limpiar_texto`)
| Carácter | Tratamiento |
|---|---|
| `,` | Se reemplaza por espacio |
| `. ' " - _ / \ &` | Se elimina (sin reemplazo) |
| Espacios extremos | Se eliminan |
| Espacios dobles | Se convierten en espacio simple |

Ejemplos: `SEDAN,2.0` → `SEDAN 20` · `CROSS-OVER` → `CROSSOVER` · `A.T.` → `AT` · `GLC-300,4MATIC` → `GLC300 4MATIC`

### Etapa 2 — Normalización (`normalizar_texto`)
- Convierte a mayúsculas
- Elimina acentos y diacríticos
- Expande abreviaturas comunes: `AT` → `AUTOMATICO`, `MT` → `MANUAL`, `TDI` → `TURBO DIESEL`, `HB` → `HATCHBACK`, etc.
- Elimina cualquier carácter especial restante

El resultado se almacena en las columnas `marca_norm`, `submarca_norm` y `version_norm`, que se incluyen en el Excel de salida como `Marca (normalizada)`, `Submarca (normalizada)` y `Version (normalizada)`.

## Lógica de matching escalonado

Para cada registro de la aseguradora se aplica la siguiente jerarquía de comparación:

```
1. Marca exacta (normalizada)     → no coincide → MARCA_NUEVA
2. Submarca exacta (normalizada)  → no coincide → SUBMARCA_NUEVA
3. Año exacto                     → no coincide → ANIO_NUEVO
4. Version fuzzy ≥ umbral (70)    → no alcanza  → VERSION_NUEVA
5. Todo coincide                  →              → EXISTENTE ✓
```

| Resultado | Acción |
|---|---|
| **EXISTENTE** | La clave de la aseguradora se coloca a la derecha del registro base correspondiente |
| **ANIO_NUEVO** | Se agrega el registro al final del catálogo con `Tipo = ANIO_NUEVO` |
| **VERSION_NUEVA** | Se agrega con `Tipo = VERSION_NUEVA` |
| **SUBMARCA_NUEVA** | Se agrega con `Tipo = SUBMARCA_NUEVA` |
| **MARCA_NUEVA** | Se agrega con `Tipo = MARCA_NUEVA` |

El umbral fuzzy (por defecto 70) es configurable en `config.yaml` bajo `matching.umbral_alto`.
La comparación fuzzy usa `token_sort_ratio` de rapidfuzz, que es insensible al orden de palabras.

## Base de datos — comportamiento entre corridas

Al iniciar, si `homologacion.db` ya contiene datos, el proceso pregunta:

```
[db] La base de datos ya contiene datos de corridas anteriores.
     ¿Deseas limpiarla antes de esta corrida? [s/N]:
```

- `s` — elimina las tablas y guarda solo los resultados actuales
- Enter — acumula; cada registro lleva `fecha_proceso` para trazabilidad

## Agregar una aseguradora nueva

Solo editar `config.yaml` bajo `aseguradoras`. No se requiere modificar código:

```yaml
aseguradoras:
  nueva_ase:
    nombre: Nueva Aseguradora
    ruta: data/input/nueva_ase.xlsx
    hoja: Hoja1
    columnas:
      clave: ID
      marca: MARCA
      submarca: SUBMARCA
      version: DESCRIPCION
      anio: MODELO
```

## Salidas

### Base de datos — `data/homologacion.db`

| Tabla                 | Contenido                                                              |
|-----------------------|------------------------------------------------------------------------|
| `resultados_matching` | Detalle registro a registro con score, clasificación y categoría       |
| `resumen_aseguradora` | Estadísticas de homologación por aseguradora (última corrida)          |

### Reporte HTML — `data/output/reporte_gerencial.html`

- KPIs: registros en base, registros de aseguradora, coincidencias, % base cubierta, total nuevos
- Bloques de color por tipo de novedad
- Gráfica de pastel: distribución por categoría
- Gráfica de cobertura del base por aseguradora
- Gráfica de barras apiladas: registros nuevos por tipo
- Tabla de resumen por aseguradora
- Vista previa del catálogo homologado (200 registros)
- Botón "Descargar Excel" embebido en base64

### Excel descargable — `catalogo_homologado.xlsx`

| Hoja                  | Contenido                                                              |
|-----------------------|------------------------------------------------------------------------|
| `Catalogo homologado` | Catálogo base completo + claves de aseguradora alineadas + registros nuevos al final con columna `Tipo`. Incluye columnas normalizadas. |
| `Resumen`             | Estadísticas por aseguradora                                           |
| `Base sin match`      | Registros del base sin clave de ninguna aseguradora                    |
| `ANIO_NUEVO`          | Registros nuevos por año no existente en base                          |
| `VERSION_NUEVA`       | Registros nuevos por versión no existente                              |
| `SUBMARCA_NUEVA`      | Registros nuevos por submarca no existente                             |
| `MARCA_NUEVA`         | Registros cuya marca no existe en el catálogo base                     |

Todas las hojas incluyen las columnas **`Marca (normalizada)`**, **`Submarca (normalizada)`** y **`Version (normalizada)`** con los valores después de limpieza y normalización. Las hojas de novedad solo se generan si tienen al menos un registro.
