# Changelog

Todos los cambios relevantes de este proyecto se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es/1.0.0/).

---

## [2.6.0] - 2026-06-25

### Agregado — Dashboard interactivo
- **Barra de filtros** con 5 selectores reactivos: Aseguradora, Tipo de novedad, Marca, Submarca y Año. Todos los controles se sincronizan entre sí y con los clicks en gráficas.
- **Bloques de novedad clicables**: hacer clic en un tipo (ANIO_NUEVO, VERSION_NUEVA, etc.) activa el filtro de categoría; doble clic lo limpia.
- **Pie chart dinámico**: se re-renderiza con los datos filtrados; hacer clic en un sector activa el filtro de categoría correspondiente.
- **Top 15 marcas** (barras horizontales, reactivo): hacer clic en una barra filtra por esa marca.
- **Distribución por año** (barras apiladas por tipo, reactivo): hacer clic en un año filtra por ese año.
- **Top 15 submarcas** (barras horizontales, reactivo): hacer clic filtra por submarca.
- **Drilldown contextual**: cuando hay una marca o submarca activa aparece un panel extra con el desglose de tipos de novedad para esa selección.
- **Tabla de detalle paginada** (50 reg/pág): reactiva a todos los filtros; los nombres de marca son clicables para filtrar directamente desde la tabla.
- Las dos gráficas estáticas (cobertura del base, barras apiladas por aseguradora) se mantienen como referencia global.
- Datos embebidos como JSON (`DATA_NUEVOS`) para operación 100% client-side sin recargas.

---

## [2.5.0] - 2026-06-24

### Agregado
- Normalización de ceros iniciales en `limpiar_texto`: tokens como `04` se convierten a `4` y `008` a `8`, eliminando falsos negativos donde la misma cantidad se escribe con y sin cero inicial (p. ej. `OCUP 04` vs `4 OCUP`).

---

## [2.4.0] - 2026-06-24

### Agregado
- Columnas normalizadas visibles en el Excel: `Marca (normalizada)`, `Submarca (normalizada)` y `Version (normalizada)` aparecen en todas las hojas del Excel descargable y en la vista previa del HTML.
- Función `_preparar_df_excel` en `reporte/generador.py`: renombra las columnas `_norm` a nombres legibles y elimina columnas internas antes de escribir al Excel.

### Corregido
- `revision/consolidador.py`: el catálogo base ahora parte de `df_base_norm` (en lugar de `df_base_raw`), garantizando que los registros base tengan las columnas normalizadas en el Excel.
- Los registros nuevos agregados al final también incluyen sus columnas `marca_norm`, `submarca_norm` y `version_norm`.

---

## [2.3.0] - 2026-06-24

### Agregado
- Limpieza de diagonales (`/`, `\`) y ampersand (`&`) en `limpiar_texto` — se eliminan sin reemplazo, igual que puntos y guiones.

---

## [2.2.0] - 2026-06-24

### Agregado
- Función `limpiar_texto` en `normalizacion/limpieza.py` como primer paso de `normalizar_texto`:
  - `,` → espacio
  - `. ' " - _ / \ &` → eliminado (sin reemplazo)
  - Espacios extremos y dobles → espacio simple

---

## [2.1.0] - 2026-06-24

### Corregido
- `matching/motor.py`: el orden de comparación escalonada ahora es correcto:
  1. Marca exacta → MARCA_NUEVA
  2. Submarca exacta → SUBMARCA_NUEVA
  3. **Año exacto** → ANIO_NUEVO
  4. Version fuzzy ≥ umbral → VERSION_NUEVA
  5. Todo coincide → EXISTENTE

  Antes el año se comparaba después del fuzzy, lo que provocaba que registros de año nuevo se perdieran al ser clasificados incorrectamente como EXISTENTE.

---

## [2.0.0] - 2026-06-23

### Cambio de arquitectura — reestructuración completa del flujo

La versión anterior partía del catálogo de la aseguradora como base del resultado.
Esta versión corrige la lógica: el **catálogo base es el punto de partida** y los registros
de la aseguradora se vacían sobre él mediante matching escalonado.

### Agregado
- Nuevo módulo `revision/consolidador.py`:
  - `construir_catalogo_final`: parte del catálogo base, alinea claves de aseguradora donde hay coincidencia (EXISTENTE), agrega al final los registros sin coincidencia con su categoría en columna `Tipo`.
  - `resumen_consolidacion`: estadísticas por aseguradora.
- Motor de matching escalonado en `matching/motor.py` con lógica jerárquica por nivel (marca → submarca → año → version fuzzy).
- Agrupación previa del base por marca para búsqueda eficiente (evita comparar contra todo el catálogo).
- Contador de progreso cada 500 registros durante el matching.
- Hoja `Base sin match` en el Excel.

### Corregido
- El año forma parte de la comparación de matching, no solo del texto fuzzy.
- La decisión EXISTENTE/novedad se basa en la jerarquía escalonada, no en el score fuzzy aislado.

### Cambiado
- `main.py`: flujo simplificado — la clasificación de novedades ocurre dentro del motor, no como paso separado.
- `reporte/generador.py`: reescrito — recibe el catálogo homologado final; nuevas gráficas de cobertura y registros nuevos.
- Excel renombrado a `catalogo_homologado.xlsx`; hoja principal `Catalogo homologado`.

### Eliminado
- Paso separado de `clasificar_novedades` en `main.py` (absorbido por el motor).
- Hojas `ALTO`, `MEDIO`, `BAJO`, `SIN_MATCH` del Excel anterior.

---

## [1.4.0] - 2026-06-23

### Agregado
- Pregunta interactiva al inicio de cada corrida para limpiar o acumular la base de datos.
- `inicializar_db` acepta parámetro `limpiar: bool`.
- Columna `categoria_novedad` en la tabla `resultados_matching` de SQLite.

---

## [1.3.0] - 2026-06-23

### Agregado
- Módulo `revision/analisis.py` con clasificación de novedades y constantes de colores/orden de categorías.
- Sección "Análisis de novedades" en el reporte HTML.

---

## [1.2.0] - 2026-06-23

### Agregado
- Hoja `Catalogo base` en el Excel con claves de aseguradora alineadas por registro.

---

## [1.1.0] - 2026-06-23

### Agregado
- Excel embebido en base64 descargable desde el reporte HTML.
- Tabla de detalle completo en el HTML con scroll horizontal.

---

## [1.0.1] - 2026-06-23

### Corregido
- Aseguradoras sin archivo Excel se omiten con aviso.
- Catálogo base lanza error descriptivo si no existe.
- Se filtran solo columnas presentes en el Excel.

---

## [1.0.0] - 2026-06-23

### Agregado
- Estructura inicial: ingesta, normalización, matching, revisión, DB, reporte.
- `config.yaml` con adaptadores para Qualitas, GNP y AXA.
- `requirements.txt`: pandas, openpyxl, rapidfuzz, plotly, pyyaml, jinja2.
