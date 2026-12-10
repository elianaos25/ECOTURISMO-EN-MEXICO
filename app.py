"""
app.py — Layout y callbacks del panel "Mamíferos de México para ecoturismo".

Flujo narrativo de interacción:

    MAPA (eliges un estado)
       └─► se actualizan TARJETAS, TREEMAP (o barras) y CALENDARIO (heatmap)
              └─► clic en una ESPECIE ─► se abre su FICHA lateral

Los controles globales (dropdowns + años) son la ÚNICA fuente de verdad:
    clic en un gráfico ─► CALLBACK 1 (sync_filters) ─► cambia un control
    controles ─► CALLBACKS 3-8 ─► redibujan todo

Ejecutar en local:  python app.py            -> http://127.0.0.1:8050
En Render:          gunicorn app:server      (ver Procfile)
"""
from __future__ import annotations

import os

# pyarrow con el asignador del sistema: devuelve la RAM tras leer el parquet (Render 512 MB)
os.environ.setdefault("ARROW_DEFAULT_MEMORY_POOL", "system")

from dash import Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update  # noqa: E402

import pandas as pd  # noqa: E402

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

# Vistas del bloque central: treemap o barras (especies / familias)
VIEW_OPTIONS = [{"label": "Treemap", "value": "treemap"},
                {"label": "Barras: especies", "value": "especie"},
                {"label": "Barras: familias", "value": "familia"}]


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


def badge(text: str, color: str, dark_text: bool = False) -> html.Span:
    return html.Span(text, className="badge",
                     style={"background": color, "color": T["text"] if dark_text else "white"})


def nom_legend() -> html.Div:
    """Leyenda de colores del treemap (riesgo NOM-059) + símbolo de endémica."""
    items = [html.Span([html.I(style={"background": T["nom059"][c]}), config.NOM059_LABELS[c]])
             for c in config.NOM059_ORDER]
    return html.Div(items + [html.Span("★ = endémica de México")], className="legend")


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

    # --- 1 · Panorama (gancho + tarjetas) -----------------------------------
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
        control("Especie (abre su ficha)", dcc.Dropdown(id="f-especie", options=DL.species_options(DF),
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

    # --- 2 · A dónde ir y qué vive ahí --------------------------------------
    html.Section([
        html.H2(TXT["s2"]),
        html.P(TXT["s2_help"], className="help"),
        html.Div(className="stack", children=[
            card([html.H3(id="map-title"),
                  dcc.Graph(id="g-map", config=MAP_CONFIG)], "wide"),
            card([html.Div(className="card-head", children=[
                      html.H3(id="rank-title"),
                      dcc.RadioItems(id="view-mode", value="treemap", inline=True,
                                     className="toggle", options=VIEW_OPTIONS)]),
                  dcc.Graph(id="g-rank", config=GRAPH_CONFIG),
                  html.Div(nom_legend(), id="rank-legend")]),
        ]),
        html.P(id="insight-where", className="insight"),
    ]),

    # --- 3 · Cuándo ir (calendario) -----------------------------------------
    html.Section([
        html.H2(TXT["s3"]),
        html.P(TXT["s3_help"], className="help"),
        card([dcc.Graph(id="g-heat", config=GRAPH_CONFIG)]),
        html.P(id="insight-when", className="insight"),
    ]),

    # --- Detalle de ejemplares ----------------------------------------------
    html.Section(id="detalle", children=[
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

    # --- FICHA lateral de especie (aparece al elegir una especie) -----------
    html.Aside(id="ficha", className="ficha", children=[
        html.Button("×", id="ficha-close", className="ficha-close", title="Cerrar ficha"),
        html.Div(id="ficha-body"),
        html.Div("Reloj de temporada (registros por mes)", className="ficha-sub"),
        dcc.Graph(id="g-clock", config=GRAPH_CONFIG),
        html.A("Ver sus registros en la tabla ↓", href="#detalle", className="ficha-link"),
    ]),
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
# CALLBACK 1 — Clics en gráficos, botón de reinicio y cierre de ficha ─► controles
# ---------------------------------------------------------------------------
@app.callback(
    # Salidas: los 7 controles globales (orden = SELECTION_KEYS) ...
    Output("f-estado", "value"), Output("f-grupo", "value"), Output("f-familia", "value"),
    Output("f-especie", "value"), Output("f-mes", "value"), Output("f-nom", "value"),
    Output("f-anios", "value"),
    # ... y limpiar clickData para que el mismo clic pueda repetirse
    Output("g-map", "clickData"), Output("g-rank", "clickData"), Output("g-heat", "clickData"),
    # Entradas: clics en las 3 figuras, botón de reinicio y botón × de la ficha
    Input("g-map", "clickData"), Input("g-rank", "clickData"), Input("g-heat", "clickData"),
    Input("btn-reset", "n_clicks"), Input("ficha-close", "n_clicks"),
    # Estado actual (clic sobre lo ya elegido = quitar ese filtro)
    State("f-estado", "value"), State("f-grupo", "value"), State("f-familia", "value"),
    State("f-especie", "value"), State("f-mes", "value"), State("view-mode", "value"),
    prevent_initial_call=True,
)
def sync_filters(map_click, rank_click, heat_click, _reset, _close,
                 estado, grupo, familia, especie, mes, view):
    trig = ctx.triggered_id
    limpiar = [None] * 3
    out = dict.fromkeys(DL.SELECTION_KEYS, no_update)

    if trig == "btn-reset":
        return [None] * 6 + [list(YEARS)] + limpiar
    if trig == "ficha-close":
        out["especie"] = None
        return list(out.values()) + [no_update] * 3

    click = {"g-map": map_click, "g-rank": rank_click, "g-heat": heat_click}[trig]
    if not click:                       # evento generado al limpiar clickData
        return [no_update] * 10
    punto = click["points"][0]
    cd = punto.get("customdata")
    cd = cd if isinstance(cd, list) else [cd]

    def toggle(actual, nuevo):
        return None if actual == nuevo else nuevo

    if trig == "g-map":
        if estado:                      # con estado: puntos -> abrir ficha de la especie
            out["especie"] = cd[0]
        else:                           # sin estado: burbuja -> elegir estado
            out["estado"] = cd[0]
    elif trig == "g-rank":
        if view == "treemap":           # customdata = [tipo, valor, ...]
            tipo, valor = cd[0], cd[1]
            if tipo == "especie":
                out["especie"] = toggle(especie, valor)
            else:                       # rectángulo de grupo u "otras especies"
                out["grupo"] = toggle(grupo, valor)
        elif view == "familia":
            out["familia"] = toggle(familia, cd[0])
        else:
            out["especie"] = toggle(especie, cd[0])
    elif trig == "g-heat":              # la celda trae x = mes ("Jul") e y = grupo
        g, m = punto["y"], config.MESES.index(punto["x"]) + 1
        if grupo == g and mes == m:     # mismo clic = quitar ambos
            out["grupo"], out["mes"] = None, None
        else:
            out["grupo"], out["mes"] = g, m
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
# CALLBACK 3 — Tarjetas (KPIs) y resumen de la selección
# ---------------------------------------------------------------------------
@app.callback(Output("kpi-registros", "children"), Output("kpi-especies", "children"),
              Output("kpi-endemicas", "children"), Output("kpi-riesgo", "children"),
              Output("kpi-anp", "children"), Output("selection-summary", "children"),
              *FILTERS)
def update_kpis(*values):
    sel = selection(*values)
    d = filtered(sel, ignore=("especie",))   # las tarjetas describen el lugar, no la especie
    sp = DL.for_species_ranking(d).drop_duplicates("especie")
    anps = {a for v in d.anp.unique() if v for a in str(v).split(" | ")}

    partes = [sel["estado"] or "Todo México"]
    for clave in ("grupo", "familia"):
        if sel[clave]:
            partes.append(sel[clave])
    if sel["mes"]:
        partes.append(config.MESES[sel["mes"] - 1])
    if sel["nom059"]:
        partes.append(config.NOM059_LABELS[sel["nom059"]])
    if sel["anios"] and tuple(sel["anios"]) != YEARS:
        partes.append(f"{sel['anios'][0]}–{sel['anios'][1]}")
    if sel["especie"]:
        nombre = DF.loc[DF.especie == sel["especie"], "nombre_comun"]
        partes.append("ficha: " + (str(nombre.iloc[0]) if len(nombre) else sel["especie"]))

    return (fmt(len(d)), fmt(len(sp)), fmt(int(sp.endemica.sum())),
            fmt(int((sp.nom059 != "Sin categoría").sum())), fmt(len(anps)),
            "Viendo: " + " · ".join(partes))


# ---------------------------------------------------------------------------
# CALLBACK 4 — Mapa y treemap/barras (sección "¿A dónde ir?")
# ---------------------------------------------------------------------------
@app.callback(Output("g-map", "figure"), Output("g-rank", "figure"),
              Output("map-title", "children"), Output("rank-title", "children"),
              Output("rank-legend", "style"), Output("insight-where", "children"),
              *FILTERS, Input("view-mode", "value"))
def update_where(*values):
    *vals, view = values
    sel = selection(*vals)
    estado, especie = sel["estado"], sel["especie"]
    # La especie elegida NO filtra estas vistas: se resalta (y se abre su ficha)
    d = filtered(sel, ignore=("especie",))

    if estado:
        map_title = f"Registros en {estado} por grupo (clic en un punto: abrir ficha)"
    elif especie:
        map_title = "Estados donde se ha registrado la especie elegida"
    else:
        map_title = "Especies endémicas por estado (número en la burbuja · clic para elegir)"
    rank_title = {"treemap": "¿Qué vive aquí? (clic en una especie)",
                  "especie": f"Top {config.TOP_N} especies con más registros",
                  "familia": f"Top {config.TOP_N} familias con más registros"}[view]
    legend_style = {} if view == "treemap" else {"display": "none"}
    if d.empty:
        return F.empty_fig(height=470), F.empty_fig(), map_title, rank_title, legend_style, ""

    fig_map = F.create_map_fig(DL.for_map(d), estado, especie)
    if view == "treemap":
        fig_rank = F.create_treemap_fig(DL.for_species_ranking(d), especie)
    elif view == "familia":
        fig_rank = F.create_species_bar_fig(DL.for_family_ranking(d), sel["familia"], by="familia")
    else:
        fig_rank = F.create_species_bar_fig(DL.for_species_ranking(d), especie, by="especie")

    sp = DL.for_species_ranking(d).drop_duplicates("especie")
    n_end = int(sp.endemica.sum())
    texto = (f"En {estado or 'México'}, la selección reúne {plural(len(sp), 'especie', 'especies')}; "
             f"{plural(n_end, 'es endémica', 'son endémicas')} de México"
             f" ({n_end / max(len(sp), 1):.0%}).")
    if len(sp):
        texto += f" La especie con más registros es «{top_species_names(d, 1)[0]}»."
    if not estado:
        end = (DL.for_map(DL.for_species_ranking(d)).query("endemica")
               .groupby("estado", observed=True).especie.nunique().nlargest(3))
        if len(end):
            texto += " Más endémicas: " + ", ".join(f"{e} ({n})" for e, n in end.items()) + "."
    return fig_map, fig_rank, map_title, rank_title, legend_style, texto


# ---------------------------------------------------------------------------
# CALLBACK 5 — Calendario de avistamiento (sección "¿Cuándo ir?")
# ---------------------------------------------------------------------------
@app.callback(Output("g-heat", "figure"), Output("insight-when", "children"), *FILTERS)
def update_when(*values):
    sel = selection(*values)
    # El calendario ignora mes, grupo y especie para seguir mostrando la tabla completa
    d = DL.for_seasonality(filtered(sel, ignore=("mes", "grupo", "especie")))
    if d.empty:
        return F.empty_fig(height=300), ""
    tabla = d.groupby(["grupo", "mes"], observed=True).size()
    totales = tabla.groupby(level=0).sum().sort_values(ascending=False)
    picos = []
    for g in totales.index[:4]:
        mes_pico = int(tabla.loc[g].idxmax())
        picos.append(f"{g}: {config.MESES[mes_pico - 1]}")
    texto = ("Mes con más registros por grupo — " + " · ".join(picos) +
             ". Úsalo como pista de temporada, no como garantía.")
    return F.create_heatmap_fig(d, sel["mes"], sel["grupo"]), texto


# ---------------------------------------------------------------------------
# CALLBACK 6 — Tabla de detalle de ejemplares (respeta TODOS los filtros)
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
    d = filtered(selection(*values), ignore=("especie",))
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


# ---------------------------------------------------------------------------
# CALLBACK 8 — FICHA de la especie elegida (panel lateral)
# ---------------------------------------------------------------------------
@app.callback(Output("ficha", "className"), Output("ficha-body", "children"),
              Output("g-clock", "figure"), *FILTERS)
def update_ficha(*values):
    sel = selection(*values)
    especie, estado = sel["especie"], sel["estado"]
    if not especie:
        return "ficha", html.P(TXT["ficha_empty"]), F.empty_fig(height=250)

    nacional = DF[DF.especie == especie]
    if nacional.empty:
        return "ficha open", html.P("Sin registros de esta especie."), F.empty_fig(height=250)
    # Ámbito de la ficha: estado elegido (si hay) y rango de años; todos los meses
    local = DL.by_years(DL.by_estado(nacional, estado), sel["anios"], YEARS)
    r = nacional.iloc[0]
    lugar = estado or "México"
    nom = str(r.nom059)

    anps = local.anp.astype(str).str.split(" | ", regex=False).explode()
    anps = anps[anps != ""].value_counts().head(6)
    alt = local.altitud.dropna()
    n_estados = nacional.estado.nunique()
    ultimo = local.anio.max()

    cuerpo = [
        html.Div(str(r.grupo).upper() + " · " + str(r.familia), className="ficha-kicker"),
        html.H2(str(r.nombre_comun), className="ficha-title"),
        html.Div(especie, className="ficha-sci"),
        html.Div(className="badges", children=[
            badge("★ Endémica de México", T["primary"]) if r.endemica
            else badge("No endémica", "#DCD5C4", dark_text=True),
            badge(config.NOM059_LABELS[nom], T["nom059"][nom], dark_text=nom in ("Sin categoría", "Pr")),
        ]),
        html.Div(className="ficha-stats", children=[
            html.Div([html.B(fmt(len(local))), html.Span(f"registros en {lugar}")]),
            html.Div([html.B(str(n_estados)), html.Span("estados con registros")]),
            html.Div([html.B(str(int(ultimo)) if pd.notna(ultimo) else "s/f"),
                      html.Span("último registro")]),
            html.Div([html.B(f"{int(alt.min()):,}–{int(alt.max()):,} m" if len(alt) else "s/d"),
                      html.Span("altitud registrada")]),
        ]),
        html.Div("Dónde se ha registrado (ANP)", className="ficha-sub"),
        html.Div([html.Span(a, className="chip") for a in anps.index]
                 or [html.Span("Sin registros dentro de ANP en esta selección", className="muted")],
                 className="chips"),
        html.Div("Cómo observarla", className="ficha-sub"),
        html.P(config.GROUP_TIPS.get(str(r.grupo), config.GROUP_TIP_DEFAULT), className="ficha-tip"),
    ]
    if nom in ("P", "E"):
        cuerpo.append(html.P("Especie en peligro: sus coordenadas se muestran generalizadas (~10 km).",
                             className="ficha-warn"))
    return "ficha open", cuerpo, F.create_species_clock_fig(local)


if __name__ == "__main__":
    app.run(debug=True)
