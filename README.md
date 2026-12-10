# Mamíferos de México · Guía de datos para ecoturismo responsable

Panel interactivo en **Dash (Plotly)** que usa los ejemplares de mamíferos del **SNIB-CONABIO** (corte 2026-03-01) para mostrar **dónde, cuándo y qué** mamíferos se registran en México y cómo observarlos sin dañarlos.

- 610,081 registros limpios · 673 especies · 198 endémicas · 189 en la NOM-059 · 32 estados
- 4 visualizaciones enlazadas, 5 KPIs, tabla de detalle y cierre narrativo dinámico
- Caché ligera (parquet de 6.7 MB): corre en el plan gratuito de Render (512 MB)

```
├── app.py                  Layout + callbacks (server = app.server)
├── config.py               THEME, TOP_N, rangos válidos, textos, rutas
├── data_loader.py          Carga + filtros componibles (por dimensión y por vista)
├── figures.py              4 funciones puras: DataFrame → figura
├── scripts/prepare_data.py ETL: .zip/.sqlite → parquet + bitácora
├── data/processed_mammals.parquet   caché ligera (sí se sube al repo)
├── data/cleaning_log.csv            bitácora de limpieza
├── data/raw/                        aquí va el ZIP original (NO se sube)
├── assets/style.css, assets/topojson/   estilos y contornos del mapa (sin internet)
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
| **0:00–0:40** · Contexto | Encabezado y KPIs | "Soy un operador de ecoturismo. Quiero que mis clientes sepan dónde, cuándo y qué mamíferos pueden ver sin dañarlos. Uso 1 millón de registros del SNIB; tras limpiar quedan 610 mil, 673 especies, y casi 3 de cada 10 solo existen en México." |
| **0:40–1:40** · Limpieza | `data/cleaning_log.csv` o `docs/03` | "El archivo traía trampas: registros de Colombia y Centroamérica, estados con nombres largos, ballenas sin estado porque están en el mar, subespecies, fósiles y perros domésticos. No borré filas a ciegas: cada gráfico usa su propia regla. Un registro sin fecha sigue en el mapa, pero no en la estacionalidad." |
| **1:40–2:40** · Exploración | Clic en la burbuja de **Oaxaca** → cambian KPIs y mapa. Clic en una barra (**mono araña**) | "Oaxaca es el estado con más especies (292). Al hacer clic, todo el panel se filtra. Ahora elijo una especie: el mapa, los meses y la tabla muestran solo sus registros." |
| **2:40–3:30** · Estacionalidad | Clic en un **mes**; luego en una categoría NOM-059 | "Aquí decido cuándo ir. Ojo: más registros también significa más muestreo, por eso lo presento como pista, no como garantía. A la derecha veo cuántas especies están en riesgo." |
| **3:30–4:00** · Cierre | Sección verde "Observa sin dañar" y tabla | "El cierre cambia según la selección: qué especies requieren más cuidado y en qué ANP hay más registros. Las coordenadas de especies en peligro están generalizadas a 10 km." |
| **4:00–5:00** · Arquitectura | `config.py` → `data_loader.py` → `figures.py` → `app.py` | "Cuatro módulos: `config` tiene colores y constantes; `data_loader` tiene filtros puros y componibles; `figures` recibe un DataFrame y devuelve una figura; `app` conecta todo. Los controles son la única fuente de verdad: un clic cambia un control y los callbacks redibujan. El ETL corre una vez y genera un parquet de 7 MB, por eso cabe en Render gratis." |

---

## 4. Chuleta de modificaciones en vivo

| Me piden… | Archivo | Qué cambio |
|-----------|---------|------------|
| **Cambiar colores** | `config.py` → `THEME` | `"primary"`, `"secondary"`, `"earth"`, `"accent"`, `"scale"` (mapa), `"nom059"` (riesgo). Para fondos y botones, cambia también las variables `--primary`, etc. en `assets/style.css` |
| **Cambiar el Top N** | `config.py` | `TOP_N = 10` → `TOP_N = 15` (el título se actualiza solo) |
| **Invertir el orden del ranking** | `figures.py` → `create_species_bar_fig` | Borra `.iloc[::-1]` (dos lugares: especies y familias). Para mostrar los **menos** registrados, cambia `nlargest` por `nsmallest` |
| **Ordenar los meses de otra forma** | `figures.py` → `create_seasonality_fig` | Cambia `reindex(range(1, 13))` y la lista `config.MESES` en el mismo orden |
| **Agregar una columna a la tabla** | `config.py` → `TABLE_COLUMNS` | Añade `"grupo": "Grupo"` (o `"endemica"`, `"municipio"`…). Debe existir en el parquet; `for_detail` la toma sola |
| **Quitar una columna de la tabla** | `config.py` → `TABLE_COLUMNS` | Borra la línea |
| **Cambiar textos de la narrativa** | `config.py` → `TEXTS` y `TIPS` | Edita el texto |
| **Más o menos puntos en el mapa** | `config.py` | `MAP_MAX_POINTS = 4000` |
| **Filas por página de la tabla** | `config.py` | `TABLE_PAGE_SIZE = 10` |
| **Rango válido de coordenadas o años** | `config.py` → `VALID_LAT`, `VALID_LON`, `VALID_YEAR_MIN` | Después vuelve a correr `scripts/prepare_data.py` |
| **Cambiar el gráfico de riesgo por "registros por década"** | `figures.py` | Nueva función que agrupe `(df.anio // 10 * 10)` y llamarla en `update_when` de `app.py` |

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
- **¿Cómo funcionan los clics?** `app.py`, callback 1 `sync_filters`: lee `customdata` del punto clicado y cambia el control correspondiente.
- **¿Por qué no se rompe sin datos?** `data_loader.load_data`: parquet → generar desde `data/raw` → datos de muestra.

---

**Fuente:** CONABIO, Sistema Nacional de Información sobre Biodiversidad (SNIB). Ejemplares de mamíferos, corte 2026-03-01. Revisa las licencias por proyecto en `mamiferoslicencia.csv` del ZIP original. Contornos del mapa: Natural Earth (dominio público) vía `sane-topojson` (licencia MIT).
