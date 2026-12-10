# 01 · Análisis de requerimientos

## Contexto
Panel web en Dash (Plotly) que usa los ejemplares de mamíferos del **SNIB-CONABIO** (corte 2026-03-01, `mamiferos.20260301.sqlite.zip`). Su propósito es apoyar la planeación de **ecoturismo responsable en México**.

## Requerimientos funcionales

| ID | Requerimiento | Dónde se cumple |
|----|---------------|-----------------|
| RF-01 | Mostrar KPIs de la selección: registros, especies, endémicas, especies en NOM-059 y ANP con registros | `app.py` → `update_kpis` |
| RF-02 | Mapa de endemismo: burbujas por estado (tamaño = especies, color y número = especies endémicas); con un estado elegido, puntos por grupo; con una especie elegida, los estados donde se registra | `figures.create_map_fig` |
| RF-03 | Treemap grupo → especie (tamaño = registros, color = NOM-059, ★ = endémica), con alternativa en barras Top N de especies o familias | `figures.create_treemap_fig`, `create_species_bar_fig` |
| RF-04 | Calendario de avistamiento: heatmap grupo × mes con el % de registros de cada grupo | `figures.create_heatmap_fig` |
| RF-05 | Ficha lateral de especie: nombre, grupo, familia, endemismo, NOM-059, registros, estados, último registro, altitud, ANP, consejo de observación y reloj de temporada | `app.update_ficha`, `figures.create_species_clock_fig` |
| RF-06 | Filtros globales: estado, grupo, familia, especie, mes, riesgo, rango de años y botón **Restablecer** | `app.layout` (barra `.controls`) |
| RF-07 | Selección cruzada por clic: burbuja → estado; punto, rectángulo o barra → especie (abre la ficha); grupo del treemap → grupo; celda del calendario → grupo + mes; × → cierra la ficha. Repetir el clic quita el filtro | `app.py` → `sync_filters` |
| RF-08 | Todo (tarjetas, figuras, ficha, tabla y cierre) se actualiza con cada filtro o clic | callbacks 3 a 8 |
| RF-09 | Tabla de detalle con especie, familia, estado, municipio, localidad, fecha, coordenadas, altitud, ANP, institución y NOM-059 | `data_loader.for_detail` |
| RF-10 | Textos dinámicos (insights) y cierre con recomendaciones ligadas a la selección | `update_where`, `update_when`, `update_closing` |
| RF-11 | ETL que inspecciona el `.sqlite`, limpia por visualización y registra cada paso | `scripts/prepare_data.py` → `data/cleaning_log.csv` |

## Requerimientos no funcionales

| ID | Requerimiento | Solución |
|----|---------------|----------|
| RNF-01 | Funcionar en Render gratis (512 MB de RAM) | Caché parquet de 6.7 MB con columnas `category`. RAM medida: unos 225 MB al arrancar y ~330 MB en uso |
| RNF-02 | Respuesta fluida | Sin SQL en los callbacks: filtros en memoria (menos de 0.5 s por interacción con un estado elegido) |
| RNF-03 | Código defendible y fácil de modificar en vivo | 4 módulos con responsabilidad única; constantes y textos en `config.py` |
| RNF-04 | No romperse si falta el dato procesado | Fallback: generar desde `data/raw` o usar datos de muestra con aviso visible |
| RNF-05 | Diseño consistente y accesible | Paleta `THEME` única (selva, bosque, tierra, arena; rojo solo para riesgo), tipografía Inter incluida en `assets/fonts`, contraste ≥ 4.5:1 (WCAG AA). Justificación en `docs/02` |
| RNF-06 | Mapa sin dependencias externas | `Scattergeo` con contornos locales en `assets/topojson`: funciona sin internet y sin token |
| RNF-07 | Conservación | Coordenadas de especies en peligro (P) y probablemente extintas (E) generalizadas a 0.1° (~10 km) |

## Alcance
- **Incluye:** mamíferos silvestres con registros en territorio mexicano (incluido el mar territorial), 32 estados, de 1800 a 2025.
- **No incluye:** otros grupos biológicos, predicción de avistamientos, rutas en tiempo real ni datos de abundancia.

## Supuestos
1. Un **registro** es un ejemplar colectado, observado o reportado. No equivale a abundancia: refleja también el esfuerzo de muestreo.
2. La categoría NOM-059 y el endemismo se toman **a nivel especie**. Si solo una subespecie está listada (por ejemplo, el coatí de Cozumel), no se marca a toda la especie.
3. Las subespecies se agrupan en su especie, porque para un viajero la unidad útil es la especie.
4. Los fósiles, taxones extintos y especies exóticas o domésticas (perro, gato, ganado, ratas) quedan fuera porque no son fauna silvestre observable.
5. Los registros marinos sin estado se asignan al estado costero de su mar territorial (columna `mt24nombreestadomapa` del SNIB).
