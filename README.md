# Mamíferos de México · Guía de datos para ecoturismo responsable

Panel interactivo en **Dash (Plotly)** que usa los ejemplares de mamíferos del **SNIB-CONABIO** (corte 2026-03-01) para mostrar **dónde, cuándo y qué** mamíferos se registran en México y cómo observarlos sin dañarlos.

- 610,081 registros limpios · 673 especies · 198 endémicas · 189 en la NOM-059 · 32 estados
- Flujo narrativo: **mapa → tarjetas + treemap + calendario → clic en una especie → ficha**
- 5 visualizaciones enlazadas (mapa de endemismo, treemap, barras, calendario de avistamiento y reloj de temporada), 5 KPIs, ficha lateral de especie, tabla de detalle y cierre dinámico
- Caché ligera (parquet de 6.7 MB): corre en el plan gratuito de Render (512 MB)

```
├── app.py                  Layout + callbacks (server = app.server)
├── config.py               THEME, TOP_N, rangos válidos, textos, rutas
├── data_loader.py          Carga + filtros componibles (por dimensión y por vista)
├── figures.py              funciones puras: DataFrame → figura (mapa, treemap, barras, heatmap, reloj)
├── scripts/prepare_data.py ETL: .zip/.sqlite → parquet + bitácora
├── data/processed_mammals.parquet   caché ligera (sí se sube al repo)
├── data/cleaning_log.csv            bitácora de limpieza
├── data/raw/                        aquí va el ZIP original (NO se sube)
├── assets/style.css, assets/fonts/, assets/topojson/   estilos, tipografía Inter y contornos del mapa (sin internet)
├── docs/01…04_*.md
├── requirements.txt · Procfile · render.yaml · .python-version
```

---

## 1. Instalación y ejecución local

```bash
# 1) Entorno virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2) (Opcional) Regenerar la caché desde el ZIP original
#    El repo ya incluye data/processed_mammals.parquet; solo hace falta si cambias la limpieza.
python scripts/prepare_data.py --source ruta/a/mamiferos.20260301.sqlite.zip
#    Sin --source busca en data/raw/ o descarga de snib.mx

# 3) Correr la app
python app.py                      # http://127.0.0.1:8050
```

Si falta el parquet, la app intenta generarlo desde `data/raw/`. Si tampoco hay archivo, arranca con **datos de muestra** y muestra un aviso visible: nunca se rompe.

Se necesita Python 3.11 o superior (probado con 3.13).

## 2. Despliegue gratis en Render

1. Sube el proyecto a GitHub, **incluido** `data/processed_mammals.parquet`. El `.gitignore` ya excluye el ZIP de 2 GB.
   ```bash
   git init && git add . && git commit -m "Panel mamíferos ecoturismo"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/mamiferos-ecoturismo.git
   git push -u origin main
   ```
2. En [render.com](https://render.com) entra a **New → Web Service** y conecta el repositorio.
3. Configura:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:server --workers 1 --timeout 120`
   - **Instance type:** Free
4. Pulsa **Deploy**. En 2–4 minutos tendrás una URL `https://….onrender.com`.

Alternativa: **New → Blueprint** lee `render.yaml` y crea el servicio con esos mismos valores.

> El plan gratuito duerme tras 15 minutos sin visitas y la primera carga tarda unos 30–60 s. **Abre la URL 5 minutos antes de presentar.**
> Usa **1 worker**: cada worker carga su propia copia de los datos (~330 MB en uso).

---

## 3. Guion de presentación (5 minutos)

| Tiempo | Qué muestro en pantalla | Qué digo |
|--------|-------------------------|----------|
| **0:00–0:40** · Contexto | Encabezado y tarjetas | "Soy un operador de ecoturismo. Quiero que mis clientes sepan dónde, cuándo y qué mamíferos pueden ver sin dañarlos. Uso 1 millón de registros del SNIB; tras limpiar quedan 610 mil, 673 especies, y casi 3 de cada 10 solo existen en México." |
| **0:40–1:30** · Limpieza | `data/cleaning_log.csv` o `docs/03` | "El archivo traía trampas: registros de Colombia y Centroamérica, estados con nombres largos, ballenas sin estado porque están en el mar, subespecies, fósiles y perros domésticos. No borré filas a ciegas: cada gráfico usa su propia regla. Un registro sin fecha sigue en el mapa, pero no en el calendario." |
| **1:30–2:30** · ¿A dónde ir? | **Mapa**: el número en cada burbuja son las especies endémicas. Clic en **Oaxaca** → cambian tarjetas, treemap y calendario | "El mapa no muestra cuántos registros hay, sino cuántas especies solo existen aquí: ese es el gancho turístico. Jalisco y Oaxaca tienen 75 cada uno. Al elegir Oaxaca, todo el panel cuenta la historia de ese estado." |
| **2:30–3:20** · ¿Qué vive ahí? | **Treemap**: tamaño = registros, color = riesgo NOM-059, ★ = endémica. Clic en una especie → se abre la **ficha** | "Cada rectángulo es una especie. Los rojos están en peligro. Al hacer clic se abre su ficha: si es endémica, su categoría de riesgo, en qué ANP se ha visto, su altitud y un reloj de temporada con el mes en que más se registra. En el mapa se resaltan sus puntos." |
| **3:20–4:00** · ¿Cuándo ir? | **Calendario** (heatmap): clic en una celda | "Cada fila suma 100%: se comparan patrones, no tamaños. Las ballenas concentran casi la mitad de sus registros en febrero y marzo. Es una pista de temporada, no una garantía, porque también refleja cuándo se muestreó." |
| **4:00–5:00** · Cierre y arquitectura | Sección verde → `config.py`, `data_loader.py`, `figures.py`, `app.py` | "El cierre cambia según la selección: especies sensibles y ANP sugeridas. Técnicamente: `config` tiene colores y constantes; `data_loader`, filtros puros; `figures`, funciones DataFrame → figura; `app`, el layout y 8 callbacks. Un clic nunca dibuja directamente: cambia un control global y los callbacks redibujan todo." |

---

## 4. Chuleta de modificaciones en vivo

| Me piden… | Archivo | Qué cambio |
|-----------|---------|------------|
| **Cambiar colores** | `config.py` → `THEME` | `"primary"`, `"secondary"`, `"earth"`, `"accent"`, `"scale"` (mapa y calendario), `"nom059"` (treemap y ficha). Para fondos, botones y ficha, cambia también las variables `--primary`, etc. en `assets/style.css` |
| **Cambiar el Top N de las barras** | `config.py` | `TOP_N = 10` → `TOP_N = 15` (el título se actualiza solo) |
| **Más o menos especies en el treemap** | `config.py` | `TREEMAP_SPECIES_PER_GROUP = 12` (especies con nombre propio por grupo) |
| **Invertir el orden de las barras** | `figures.py` → `create_species_bar_fig` | Borra `.iloc[::-1]` (dos lugares). Para mostrar los **menos** registrados: `nlargest` → `nsmallest` |
| **Calendario con números absolutos en vez de %** | `figures.py` → `create_heatmap_fig` | Cambia `z=pct.values` por `z=tabla.values` y `texttemplate="%{text}%"` por `"%{z:,}"` |
| **Cambiar la vista inicial (barras en vez de treemap)** | `app.py` | En `dcc.RadioItems(id="view-mode", value="treemap")` pon `value="especie"` |
| **Agregar un dato a la ficha** | `app.py` → `update_ficha` | Añade un `html.Div([html.B(valor), html.Span("etiqueta")])` dentro de `ficha-stats` |
| **Cambiar consejos de observación** | `config.py` → `GROUP_TIPS` | Edita el texto del grupo |
| **Agregar una columna a la tabla** | `config.py` → `TABLE_COLUMNS` | Añade `"grupo": "Grupo"` (o `"endemica"`, `"municipio"`…). Debe existir en el parquet; `for_detail` la toma sola |
| **Cambiar textos de la narrativa** | `config.py` → `TEXTS` y `TIPS` | Edita el texto |
| **Más o menos puntos en el mapa** | `config.py` | `MAP_MAX_POINTS = 4000` |
| **Rango válido de coordenadas o años** | `config.py` → `VALID_LAT`, `VALID_LON`, `VALID_YEAR_MIN` | Después vuelve a correr `scripts/prepare_data.py` |

### Agregar un filtro rápido: "Solo endémicas" (3 pasos)
1. **`app.py`, layout** — dentro de `html.Div(className="controls", …)`:
   ```python
   control("Endemismo", dcc.Checklist(id="f-endemicas",
           options=[{"label": " Solo endémicas", "value": "si"}], value=[])),
   ```
2. **`data_loader.py`** — nueva función pura y su paso en `apply_filters`:
   ```python
   def by_endemicas(df, solo):
       return df[df.endemica] if solo else df
   # en SELECTION_KEYS agrega "endemicas" y en pasos:
   "endemicas": lambda d: by_endemicas(d, sel.get("endemicas")),
   ```
3. **`app.py`** — agrega `Input("f-endemicas", "value")` al final de `FILTERS` (mismo orden que `SELECTION_KEYS`). En el reinicio de `sync_filters`, añade la salida `Output("f-endemicas", "value")` con valor `[]`.

### Dónde está cada cosa (para responder preguntas)
- **¿Dónde está la limpieza?** `scripts/prepare_data.py`: funciones `base_cleaning`, `rules_for_map`, `rules_for_taxonomy`, `rules_for_time` y `rules_for_risk_and_detail`.
- **¿Cómo se filtra?** `data_loader.apply_filters` (dimensiones) y `for_map`/`for_seasonality`/… (vistas).
- **¿Cómo funcionan los clics?** `app.py`, callback 1 `sync_filters`: lee `customdata` del elemento clicado (mapa, treemap, barras) o `x`/`y` de la celda (calendario) y cambia el control correspondiente.
- **¿Cómo aparece la ficha?** Callback 8 `update_ficha`: si hay especie elegida, cambia la clase del panel a `ficha open` (la animación está en `assets/style.css`). El botón × pone la especie en vacío.
- **¿Por qué no se rompe sin datos?** `data_loader.load_data`: parquet → generar desde `data/raw` → datos de muestra.

---

**Fuente:** CONABIO, Sistema Nacional de Información sobre Biodiversidad (SNIB). Ejemplares de mamíferos, corte 2026-03-01. Revisa las licencias por proyecto en `mamiferoslicencia.csv` del ZIP original. Contornos del mapa: Natural Earth (dominio público) vía `sane-topojson` (licencia MIT). Tipografía: Inter (SIL Open Font License).
