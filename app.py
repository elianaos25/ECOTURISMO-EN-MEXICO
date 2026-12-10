"""
app.py — Layout y callbacks del panel "Mamíferos de México para ecoturismo".

Flujo de interactividad (los controles globales son la ÚNICA fuente de verdad):

    Clic en un gráfico ─► CALLBACK 1 (sync_filters) ─► cambia los controles globales
    Controles globales ─► CALLBACKS 3-7 ─► KPIs, 4 figuras, tabla y cierre narrativo

Ejecutar en local:  python app.py            -> http://127.0.0.1:8050
En Render:          gunicorn app:server      (ver Procfile)
"""
from __future__ import annotations

import os

# pyarrow con el asignador del sistema: devuelve la RAM tras leer el parquet (Render 512 MB)
os.environ.setdefault("ARROW_DEFAULT_MEMORY_POOL", "system")

from dash import Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update  # noqa: E402

import config  # noqa: E402
import data_loader as DL  # noqa: E402
import figures as F  # noqa: E402

# ---------------------------------------------------------------------------
# Datos: se cargan UNA vez al iniciar (no hay SQL ni lectura de disco en callbacks)
# ---------------------------------------------------------------------------
DF, IS_SAMPLE = DL.load_data()
YEARS = DL.year_bounds(DF)
T, TXT = config.THEME, config.TEXTS

app = Dash(__name__, title="Mamíferos de México · Ecoturismo")
server = app.server  # <- Gunicorn usa este objeto en Render


# ---------------------------------------------------------------------------
# Piezas reutilizables del layout
# ---------------------------------------------------------------------------
def kpi_card(id_: str, label: str) -> html.Div:
    return html.Div([html.Div("—", id=id_, className="kpi-value"),
                     html.Div(label, className="kpi-label")], className="kpi")


def control(label: str, component) -> html.Div:
    return html.Div([html.Label(label, className="control-label"), component], className="control")


def card(children, extra_class: str = "") -> html.Div:
    return html.Div(children, className=f"card {extra_class}")


GRAPH_CONFIG = {"displayModeBar": False}
# El mapa usa contornos locales (assets/topojson): funciona sin internet ni token
MAP_CONFIG = {**GRAPH_CONFIG, "topojsonURL": app.get_asset_url("topojson/")}

# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
app.layout = html.Div(className="page", children=[

    # --- Encabezado ---------------------------------------------------------
    html.Header(className="header", children=[
        html.H1(TXT["title"]),
        html.P(TXT["subtitle"], className="subtitle"),
        html.Div(TXT["sample_warning"], className="warning") if IS_SAMPLE else None,
    ]),

    # --- 1 · Panorama (gancho + KPIs) ---------------------------------------
    html.Section([
        html.H2(TXT["s1"]),
        html.P(TXT["hook"], className="lead"),
        html.Div(className="kpis", children=[
            kpi_card("kpi-registros", "registros de ejemplares"),
            kpi_card("kpi-especies", "especies"),
            kpi_card("kpi-endemicas", "endémicas de México"),
            kpi_card("kpi-riesgo", "especies en la NOM-059"),
            kpi_card("kpi-anp", "áreas naturales protegidas con registros"),
        ]),
    ]),

    # --- Controles globales (barra fija al hacer scroll) ---------------------
    html.Div(className="controls", children=[
        control("Estado", dcc.Dropdown(id="f-estado", options=DL.options_for(DF, "estado"),
                                       placeholder="Todo México")),
        control("Grupo", dcc.Dropdown(id="f-grupo", options=DL.options_for(DF, "grupo"),
                                      placeholder="Todos")),
        control("Familia", dcc.Dropdown(id="f-familia", options=DL.options_for(DF, "familia"),
                                        placeholder="Todas")),
        control("Especie", dcc.Dropdown(id="f-especie", options=DL.species_options(DF),
                                        placeholder="Todas", optionHeight=45)),
        control("Mes", dcc.Dropdown(id="f-mes", placeholder="Todo el año",
                                    options=[{"label": m, "value": i + 1}
                                             for i, m in enumerate(config.MESES)])),
        control("Riesgo NOM-059", dcc.Dropdown(
            id="f-nom", placeholder="Todas",
            options=[{"label": config.NOM059_LABELS[c], "value": c} for c in config.NOM059_ORDER])),
        control("Años de registro", dcc.RangeSlider(
            id="f-anios", min=YEARS[0], max=YEARS[1], step=1, value=list(YEARS),
            marks={y: str(y) for y in range(YEARS[0], YEARS[1] + 1, 50)},
            tooltip={"placement": "bottom", "always_visible": False})),
        html.Button("Restablecer filtros", id="btn-reset", className="btn"),
    ]),
    html.Div(id="selection-summary", className="summary"),

    # --- 2 · Dónde y qué ----------------------------------------------------
    html.Section([
        html.H2(TXT["s2"]),
        html.P(TXT["s2_help"], className="help"),
        html.Div(className="grid-2", children=[
            card([html.H3(id="map-title"),
                  dcc.Graph(id="g-map", config=MAP_CONFIG)], "wide"),
            card([html.Div(className="card-head", children=[
                      html.H3(f"Top {config.TOP_N} con más registros"),
                      dcc.RadioItems(id="rank-by", value="especie", inline=True,
                                     className="toggle",
                                     options=[{"label": v, "value": k}
                                              for k, v in config.TOP_N_OPTIONS.items()])]),
                  dcc.Graph(id="g-species", config=GRAPH_CONFIG)]),
        ]),
        html.P(id="insight-where", className="insight"),
    ]),

    # --- 3 · Cuándo ---------------------------------------------------------
    html.Section([
        html.H2(TXT["s3"]),
        html.P(TXT["s3_help"], className="help"),
        html.Div(className="grid-2", children=[
            card([html.H3("Registros y especies por mes"),
                  dcc.Graph(id="g-season", config=GRAPH_CONFIG)], "wide"),
            card([html.H3("Especies por categoría de riesgo (NOM-059)"),
                  dcc.Graph(id="g-extra", config=GRAPH_CONFIG)]),
        ]),
        html.P(id="insight-when", className="insight"),
    ]),

    # --- Detalle de ejemplares ----------------------------------------------
    html.Section([
        html.H2(TXT["detail"]),
        html.P(id="table-caption", className="help"),
        dash_table.DataTable(
            id="t-detail",
            columns=[{"name": v, "id": k} for k, v in config.TABLE_COLUMNS.items()],
            page_size=config.TABLE_PAGE_SIZE, sort_action="native", filter_action="native",
            style_table={"overflowX": "auto"},
            style_cell={"fontFamily": T["font"], "fontSize": 13, "padding": "6px 8px",
                        "textAlign": "left", "maxWidth": 240, "whiteSpace": "normal"},
            style_header={"backgroundColor": T["primary"], "color": "white", "fontWeight": 600},
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#FAF7F0"},
                {"if": {"filter_query": '{nom059} contains "(P)" || {nom059} contains "(E)"'},
                 "color": T["accent"], "fontWeight": 600},
            ],
        ),
    ]),

    # --- 4 · Cierre / llamado a la acción -----------------------------------
    html.Section(className="closing", children=[
        html.H2(TXT["s4"]),
        html.Div(id="closing-dynamic"),
        html.Ul([html.Li(t) for t in config.TIPS], className="tips"),
    ]),

    html.Footer(TXT["source"], className="footer"),
])

# Entradas compartidas por los callbacks de actualización (orden = SELECTION_KEYS)
FILTERS = [Input("f-estado", "value"), Input("f-grupo", "value"), Input("f-familia", "value"),
           Input("f-especie", "value"), Input("f-mes", "value"), Input("f-nom", "value"),
           Input("f-anios", "value")]


def selection(*values) -> dict:
    """Convierte los valores de FILTERS en el diccionario que usa data_loader."""
    return dict(zip(DL.SELECTION_KEYS, values))


def filtered(sel: dict, ignore: tuple[str, ...] = ()):
    return DL.apply_filters(DF, sel, YEARS, ignore=ignore)


def fmt(n: int) -> str:
    return f"{n:,}"


def plural(n: int, singular: str, plural_: str) -> str:
    return f"{fmt(n)} {singular if n == 1 else plural_}"


def top_species_names(d, n: int) -> list[str]:
    """Nombres comunes de las n especies con más registros (agrupando por especie)."""
    d = DL.for_species_ranking(d)
    conteo = d.groupby("especie", observed=True).size().nlargest(n)
    nombres = d.drop_duplicates("especie").set_index("especie").nombre_comun
    return [str(nombres[e]) for e in conteo.index]


# ---------------------------------------------------------------------------
# CALLBACK 1 — Clics en gráficos y botón de reinicio  ─►  controles globales
# ---------------------------------------------------------------------------
@app.callback(
    # Salidas: los 7 controles globales (orden = SELECTION_KEYS) ...
    Output("f-estado", "value"), Output("f-grupo", "value"), Output("f-familia", "value"),
    Output("f-especie", "value"), Output("f-mes", "value"), Output("f-nom", "value"),
    Output("f-anios", "value"),
    # ... y limpiar clickData para que el mismo clic pueda repetirse
    Output("g-map", "clickData"), Output("g-species", "clickData"),
    Output("g-season", "clickData"), Output("g-extra", "clickData"),
    # Entradas: clics en las 4 figuras y el botón de reinicio
    Input("g-map", "clickData"), Input("g-species", "clickData"),
    Input("g-season", "clickData"), Input("g-extra", "clickData"),
    Input("btn-reset", "n_clicks"),
    # Estado actual (clic sobre lo ya elegido = quitar ese filtro)
    State("f-estado", "value"), State("f-familia", "value"), State("f-especie", "value"),
    State("f-mes", "value"), State("f-nom", "value"), State("rank-by", "value"),
    prevent_initial_call=True,
)
def sync_filters(map_click, bar_click, season_click, extra_click, _reset,
                 estado, familia, especie, mes, nom, rank_by):
    trig = ctx.triggered_id
    limpiar = [None] * 4
    out = dict.fromkeys(DL.SELECTION_KEYS, no_update)

    if trig == "btn-reset":
        return [None] * 6 + [list(YEARS)] + limpiar

    click = {"g-map": map_click, "g-species": bar_click,
             "g-season": season_click, "g-extra": extra_click}[trig]
    if not click:                       # evento generado al limpiar clickData
        return [no_update] * 11
    valor = click["points"][0].get("customdata")
    valor = valor[0] if isinstance(valor, list) else valor

    def toggle(actual, nuevo):
        return None if actual == nuevo else nuevo

    if trig == "g-map":
        if estado:                      # con estado elegido el mapa muestra puntos -> especie
            out["especie"] = toggle(especie, valor)
        else:                           # sin estado: una burbuja por estado -> estado
            out["estado"] = valor
    elif trig == "g-species":           # la barra filtra especie o familia según el selector
        if rank_by == "familia":
            out["familia"] = toggle(familia, valor)
        else:
            out["especie"] = toggle(especie, valor)
    elif trig == "g-season":
        out["mes"] = toggle(mes, int(valor))
    elif trig == "g-extra":
        out["nom059"] = toggle(nom, valor)
    return list(out.values()) + limpiar


# ---------------------------------------------------------------------------
# CALLBACK 2 — Opciones de familia y especie dependientes (listas más cortas)
# ---------------------------------------------------------------------------
@app.callback(Output("f-familia", "options"), Output("f-especie", "options"),
              Input("f-estado", "value"), Input("f-grupo", "value"), Input("f-familia", "value"))
def update_dependent_options(estado, grupo, familia):
    d = DL.by_grupo(DL.by_estado(DF, estado), grupo)
    return DL.options_for(d, "familia"), DL.species_options(DL.by_familia(d, familia))


# ---------------------------------------------------------------------------
# CALLBACK 3 — KPIs y resumen de la selección
# ---------------------------------------------------------------------------
@app.callback(Output("kpi-registros", "children"), Output("kpi-especies", "children"),
              Output("kpi-endemicas", "children"), Output("kpi-riesgo", "children"),
              Output("kpi-anp", "children"), Output("selection-summary", "children"),
              *FILTERS)
def update_kpis(*values):
    sel = selection(*values)
    d = filtered(sel)
    sp = DL.for_species_ranking(d).drop_duplicates("especie")
    anps = {a for v in d.anp.unique() if v for a in str(v).split(" | ")}

    partes = [sel["estado"] or "Todo México"]
    for clave in ("grupo", "familia"):
        if sel[clave]:
            partes.append(sel[clave])
    if sel["especie"]:
        partes.append(str(sp.nombre_comun.iloc[0]) if len(sp) else sel["especie"])
    if sel["mes"]:
        partes.append(config.MESES[sel["mes"] - 1])
    if sel["nom059"]:
        partes.append(config.NOM059_LABELS[sel["nom059"]])
    if sel["anios"] and tuple(sel["anios"]) != YEARS:
        partes.append(f"{sel['anios'][0]}–{sel['anios'][1]}")

    return (fmt(len(d)), fmt(len(sp)), fmt(int(sp.endemica.sum())),
            fmt(int((sp.nom059 != "Sin categoría").sum())), fmt(len(anps)),
            "Viendo: " + " · ".join(partes))


# ---------------------------------------------------------------------------
# CALLBACK 4 — Mapa y ranking (sección "¿Dónde y qué?")
# ---------------------------------------------------------------------------
@app.callback(Output("g-map", "figure"), Output("g-species", "figure"),
              Output("map-title", "children"), Output("insight-where", "children"),
              *FILTERS, Input("rank-by", "value"))
def update_where(*values):
    *vals, rank_by = values
    sel = selection(*vals)
    d = filtered(sel)
    estado = sel["estado"]
    titulo = (f"Registros en {estado} (clic en un punto para ver esa especie)" if estado
              else "Especies y registros por estado (clic en una burbuja)")
    if d.empty:
        return F.empty_fig(height=460), F.empty_fig(), titulo, ""

    # Cada vista aplica su propia regla de limpieza
    fig_map = F.create_map_fig(DL.for_map(d), estado)
    if rank_by == "familia":
        fig_bar = F.create_species_bar_fig(DL.for_family_ranking(d), sel["familia"], by="familia")
    else:
        fig_bar = F.create_species_bar_fig(DL.for_species_ranking(d), sel["especie"], by="especie")

    sp = DL.for_species_ranking(d).drop_duplicates("especie")
    texto = (f"En {estado or 'México'}, la selección reúne {plural(len(sp), 'especie', 'especies')}; "
             f"{plural(int(sp.endemica.sum()), 'es endémica', 'son endémicas')} de México.")
    if len(sp):
        texto += f" La especie con más registros es «{top_species_names(d, 1)[0]}»."
    if not estado:
        por_estado = DL.for_map(DL.for_species_ranking(d)).groupby("estado", observed=True)
        if sel["especie"]:   # una sola especie: ¿dónde tiene más registros?
            rank, que = por_estado.size().nlargest(3), "registros"
        else:
            rank, que = por_estado.especie.nunique().nlargest(3), "especies"
        texto += f" Estados con más {que}: " + ", ".join(f"{e} ({n:,})" for e, n in rank.items()) + "."
    return fig_map, fig_bar, titulo, texto


# ---------------------------------------------------------------------------
# CALLBACK 5 — Estacionalidad y riesgo (sección "¿Cuándo ir?")
# ---------------------------------------------------------------------------
@app.callback(Output("g-season", "figure"), Output("g-extra", "figure"),
              Output("insight-when", "children"), *FILTERS)
def update_when(*values):
    sel = selection(*values)
    # Cada gráfico ignora SU propio filtro para seguir mostrando todas sus barras
    d_season = DL.for_seasonality(filtered(sel, ignore=("mes",)))
    d_extra = DL.for_species_ranking(filtered(sel, ignore=("nom059",)))

    texto = ""
    if not d_season.empty:
        reg = d_season.groupby("mes").size()
        esp = d_season.groupby("mes").especie.nunique()
        texto = f"Más registros en {config.MESES[int(reg.idxmax()) - 1]}"
        if not sel["especie"]:
            texto += f" y mayor variedad de especies en {config.MESES[int(esp.idxmax()) - 1]}"
        texto += (". Úsalo como pista de temporada, no como garantía: también refleja "
                  "cuándo se hicieron los muestreos.")
    return F.create_seasonality_fig(d_season, sel["mes"]), F.create_extra_fig(d_extra, sel["nom059"]), texto


# ---------------------------------------------------------------------------
# CALLBACK 6 — Tabla / ficha de detalle de ejemplares
# ---------------------------------------------------------------------------
@app.callback(Output("t-detail", "data"), Output("table-caption", "children"), *FILTERS)
def update_table(*values):
    t = DL.for_detail(filtered(selection(*values)))
    caption = (f"Los {fmt(len(t))} registros más recientes de la selección. "
               "Puedes ordenar y filtrar cada columna.")
    return t.to_dict("records"), caption


# ---------------------------------------------------------------------------
# CALLBACK 7 — Cierre dinámico: especies sensibles y ANP sugeridas
# ---------------------------------------------------------------------------
@app.callback(Output("closing-dynamic", "children"), *FILTERS)
def update_closing(*values):
    d = filtered(selection(*values))
    if d.empty:
        return html.P("Amplía los filtros para recibir recomendaciones.")
    bloques = []
    riesgo = d[d.nom059.isin(["P", "E", "A"])]
    if not riesgo.empty:
        bloques.append(html.P([
            html.B("Especies que requieren más cuidado en tu selección: "),
            ", ".join(top_species_names(riesgo, 5)) + ". Obsérvalas solo con guía, sin cebos, "
            "sin flash y sin publicar ubicaciones exactas en redes sociales."]))
    anps = d.anp.astype(str).str.split(" | ", regex=False).explode()
    anps = anps[anps != ""].value_counts().head(3)
    if len(anps):
        bloques.append(html.P([
            html.B("Dónde ir: "),
            "las áreas naturales protegidas con más registros en tu selección son "
            + ", ".join(anps.index) + ". Visítalas con operadores locales y respeta su zonificación."]))
    return bloques


if __name__ == "__main__":
    app.run(debug=True)
