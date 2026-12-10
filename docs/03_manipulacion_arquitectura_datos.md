# 03 · Manipulación de datos y arquitectura

## 1. Flujo general

```
mamiferos.20260301.sqlite.zip (2 GB descomprimido, 1,000,085 registros, 99 columnas)
        │   scripts/prepare_data.py   (se corre UNA vez, en local, ~40 s)
        ▼
data/processed_mammals.parquet  (6.7 MB, 610,081 registros, 21 columnas)
data/cleaning_log.csv           (bitácora: qué se conservó o descartó en cada paso)
        │   data_loader.load_data()  (al iniciar la app, ~1 s)
        ▼
DataFrame en memoria (~28 MB) ──► filtros componibles ──► figuras / KPIs / tabla
```

**Por qué una caché ligera:** el `.sqlite` pesa 2 GB y Render gratuito tiene 512 MB de RAM y disco efímero. Abrirlo en cada callback sería lento e inviable. El parquet se versiona en el repositorio y se lee una sola vez.

## 2. Limpieza (ETL) — paso a paso con cifras reales

### A. Limpieza base (aplica a todo el panel)

| Paso | Qué hace | Afectados | Conservados |
|------|----------|-----------|-------------|
| A1 | Detecta la tabla de ejemplares y las columnas equivalentes con `CANDIDATES` (p. ej. `especie ← especievalida / especie / scientificname`). Hay 24 de 24 columnas lógicas | — | 1,000,085 |
| A2 | Normaliza textos: espacios dobles o extremos, `""`/`NA`/`NULL` → nulo real; país y estado en mayúsculas | 8,955,672 celdas | 1,000,085 |
| A3 | Solo México (`paismapa == "MEXICO"`). Quita Colombia, Centroamérica, Caribe, EUA, Clipperton y registros sin país | 373,410 | 626,675 |
| A4 | Quita fósiles, taxones extintos y exóticas o domésticas | 16,594 | 610,081 |
| A5 | Asigna los registros marinos sin estado a su estado costero (`mt24nombreestadomapa`) | 29,699 recuperados | 610,081 |
| A5 | Nombres cortos de estado (`VERACRUZ DE IGNACIO DE LA LLAVE` → `Veracruz`, `MEXICO` → `Estado de México`). Los registros sin estado se quedan, pero no salen en el mapa | 11,655 sin estado | 610,081 |

### B. Reglas por visualización
No se borran filas: se crean **banderas booleanas** y cada vista filtra con la suya (`data_loader.for_*`). Así un registro sin fecha sigue en el mapa y uno sin coordenadas sigue en el ranking.

| Vista | Bandera | Regla | Válidos | Fuera de la vista |
|-------|---------|-------|---------|-------------------|
| Mapa | `ok_mapa` | Latitud numérica en 14–33, longitud en −119 a −86 (con corrección de signo si fuera necesaria) **y** estado identificado | 598,425 | 11,656 |
| Ranking de especies | `ok_especie` | Especie válida (binomio). Las subespecies se agrupan en su especie (164,864 registros) | 580,771 | 29,310 (solo a género) |
| Ranking de familias | `ok_familia` | Familia válida, aunque falte la especie | 603,660 | 6,421 |
| Estacionalidad | `ok_temporal` | Mes de 1 a 12 **y** año entre 1800 y el actual. Si faltan, se intenta sacarlos de `fechacolecta` | 559,237 | 50,844 |
| Riesgo y detalle | — | Extrae la categoría NOM-059 del texto (`"Amenazada (A) (Publicado en…)"` → `A`) a nivel especie. Altitud entre −100 y 6000 m. ANP solo cuando el registro cae **dentro** (se ignoran las marcadas `{a 3 km}`) | 89,979 registros en NOM-059 | — |

### C. Conservación
Las coordenadas de especies **P** y **E** se redondean a 0.1° (~10 km) y su localidad se oculta (22,098 registros). El objetivo es no facilitar la caza furtiva ni el acoso a la fauna.

### Nombres comunes
- El SNIB trae listas como `"amátze, churé (Yuto-nahua), coatí, coatí norteño, tejón"`. Se quitan los nombres marcados en lengua indígena y se elige el **más específico del grupo de nombres más repetido** → `coatí norteño`.
- Las 108 especies sin nombre común se conservan (muchas son endémicas). Se nombran con la palabra más usada en su género o familia más el nombre científico: `ratón (Peromyscus cordillerae)`.
- Los registros sin especie se etiquetan como `ratón sin identificar`, `murciélago sin identificar`, etc.

## 3. Filtrado multinivel (`data_loader.py`)

```python
# Nivel 1 · por dimensión (puras, componibles; valor vacío = no filtrar)
by_estado, by_grupo, by_familia, by_especie, by_mes, by_nom059, by_years

# Encadenadas con la selección actual (controles + clics)
apply_filters(df, sel, full_years, ignore=("mes",))

# Nivel 2 · por vista (reglas de limpieza de cada gráfico)
for_map, for_species_ranking, for_family_ranking, for_seasonality, for_detail
```

- **`ignore`:** el gráfico de meses ignora el filtro de mes y el de riesgo ignora el de riesgo. Así siguen mostrando todas sus barras con la elegida resaltada.
- **Años:** con el rango completo no se filtra, así que se conservan los registros sin año. Al reducir el rango solo quedan los que tienen año dentro de él.

## 4. Arquitectura de la app

```
config.py      THEME, TOP_N, rangos válidos, textos, rutas        ← cambios rápidos
data_loader.py carga + filtros (dimensión y vista)                ← lógica de datos
figures.py     4 funciones puras DataFrame → go.Figure            ← lógica visual
app.py         layout + 7 callbacks                               ← interacción
scripts/prepare_data.py  ETL                                      ← se corre una vez
assets/style.css, assets/topojson/                                ← estilo y contornos del mapa
```

### Callbacks

| # | Nombre | Entradas | Salidas |
|---|--------|----------|---------|
| 1 | `sync_filters` | `clickData` de las 4 figuras + botón Restablecer | los 7 controles globales + limpia `clickData` |
| 2 | `update_dependent_options` | estado, grupo, familia | opciones de familia y especie |
| 3 | `update_kpis` | 7 controles | 5 KPIs + "Viendo: …" |
| 4 | `update_where` | 7 controles + selector especies/familias | mapa, ranking, título, insight |
| 5 | `update_when` | 7 controles | meses, riesgo, insight |
| 6 | `update_table` | 7 controles | tabla de detalle (máx. 500 filas) |
| 7 | `update_closing` | 7 controles | especies sensibles y ANP sugeridas |

**Idea clave para la defensa:** los controles globales son la **única fuente de verdad**. Un clic nunca actualiza gráficos directamente: cambia un control, y los callbacks 3 a 7 redibujan todo. Esto evita dependencias circulares y hace predecible el comportamiento.

Cada figura guarda en `customdata` el valor que filtra (estado, especie, familia, mes o categoría). `sync_filters` lo lee con `ctx.triggered_id` y además limpia el `clickData`, para que se pueda volver a hacer clic en el mismo elemento.

## 5. Despliegue en Render

| Elemento | Valor |
|----------|-------|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:server --workers 1 --timeout 120` |
| Python | `.python-version` → 3.13 |
| Archivos clave | `requirements.txt` (versiones fijas), `Procfile`, `render.yaml` (blueprint opcional) |
| Memoria | Un solo worker: cada worker carga su copia del DataFrame. `ARROW_DEFAULT_MEMORY_POOL=system` devuelve la RAM que pyarrow usa al leer |

El plan gratuito "duerme" el servicio tras 15 minutos sin tráfico: la primera visita tarda unos 30–60 s en despertar. Abre la app unos minutos antes de presentar.
