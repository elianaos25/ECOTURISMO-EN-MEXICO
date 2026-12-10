"""
figures.py — Funciones PURAS: reciben un DataFrame ya filtrado (y la selección
actual para resaltarla) y devuelven una figura de Plotly. No leen archivos ni
conocen Dash.

    create_map_fig          Mapa: endemismo por estado / puntos del estado / dónde vive una especie
    create_treemap_fig      Treemap grupo → especie (tamaño = registros, color = NOM-059, ★ endémica)
    create_species_bar_fig  Alternativa en barras: Top N especies o familias
    create_heatmap_fig      Calendario de avistamiento: grupo × mes (% de registros del grupo)
    create_species_clock_fig  "Reloj de temporada" de una especie (barras polares por mes)

Cada elemento lleva `customdata` con el valor que se usará como filtro cuando el
usuario haga clic (lo lee app.py en el callback `sync_filters`).
"""
from __future__ import annotations

import uuid

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import config

T = config.THEME


# ---------------------------------------------------------------------------
# Utilidades de estilo
# ---------------------------------------------------------------------------
def _style(fig: go.Figure, height: int = 380) -> go.Figure:
    """Aplica la identidad visual común (fuente, fondos, márgenes, cuadrícula)."""
    fig.update_layout(
        height=height,
        font=dict(family=T["font"], color=T["text"], size=13),
        paper_bgcolor=T["card"], plot_bgcolor=T["card"],
        margin=dict(l=10, r=10, t=10, b=10),
        hoverlabel=dict(bgcolor="white", font_family=T["font"]),
        legend=dict(orientation="h", y=-0.15, x=0),
        clickmode="event",
    )
    fig.update_xaxes(gridcolor=T["grid"], zeroline=False)
    fig.update_yaxes(gridcolor=T["grid"], zeroline=False)
    return fig


def empty_fig(msg: str = "Sin registros para esta selección", height: int = 380) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(color=T["muted"], size=15))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _style(fig, height)


# ---------------------------------------------------------------------------
# 1. MAPA (Scattergeo: no necesita mosaicos de internet ni token)
# ---------------------------------------------------------------------------
def _geo_layout(fig: go.Figure, fit: bool) -> None:
    fig.update_geos(
        scope="north america", projection_type="mercator",
        showland=True, landcolor="#EFE6D2", showocean=True, oceancolor="#DCEBF0",
        showcountries=True, countrycolor="#B9AE98", showcoastlines=True,
        coastlinecolor="#B9AE98", showlakes=False, bgcolor=T["card"],
    )
    if fit:   # con un estado elegido, encuadrar sus puntos
        fig.update_geos(fitbounds="locations")
    else:     # vista nacional: encuadre fijo de México
        fig.update_geos(lataxis_range=config.MAP_LAT_RANGE, lonaxis_range=config.MAP_LON_RANGE)


def _state_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Por estado: centroide, registros, especies y especies endémicas."""
    terrestres = df[~df.registro_marino] if (~df.registro_marino).any() else df
    cent = terrestres.groupby("estado", observed=True)[["latitud", "longitud"]].median()
    sp = df[df.ok_especie]
    out = pd.concat([
        df.groupby("estado", observed=True).size().rename("registros"),
        sp.groupby("estado", observed=True).especie.nunique().rename("especies"),
        sp[sp.endemica].groupby("estado", observed=True).especie.nunique().rename("endemicas"),
    ], axis=1).fillna(0).astype(int)
    return out.join(cent, how="inner").reset_index()


def create_map_fig(df: pd.DataFrame, estado_sel: str | None = None,
                   especie_sel: str | None = None) -> go.Figure:
    """Tres modos:
    - Nacional: una burbuja por estado; tamaño = especies, color = especies ENDÉMICAS.
    - Nacional + especie elegida: se iluminan los estados donde se registra esa especie.
    - Estado elegido: puntos de registros por grupo; la especie elegida resalta encima."""
    if df.empty:
        return empty_fig(height=520)

    if not estado_sel:
        agg = _state_summary(df)
        size = 12 + 34 * np.sqrt(agg.especies / max(agg.especies.max(), 1))
        cd = np.stack([agg.estado, agg.especies, agg.endemicas, agg.registros], axis=1)
        hover = ("<b>%{customdata[0]}</b><br>%{customdata[1]} especies · "
                 "%{customdata[2]} endémicas<br>%{customdata[3]:,} registros")
        if especie_sel:
            sp = df[df.especie == especie_sel].groupby("estado", observed=True).size()
            presente = agg.estado.isin(sp.index)
            fig = go.Figure([
                go.Scattergeo(  # estados sin la especie: grises
                    lat=agg.latitud[~presente], lon=agg.longitud[~presente], mode="markers",
                    marker=dict(size=8, color="#C9C3B5", opacity=0.6), customdata=cd[~presente],
                    hovertemplate=hover + "<extra>Sin registros de la especie</extra>",
                    name="Sin registros"),
                go.Scattergeo(  # estados con la especie: tamaño = sus registros
                    lat=agg.latitud[presente], lon=agg.longitud[presente], mode="markers",
                    marker=dict(size=10 + 28 * np.sqrt(agg.estado[presente].map(sp) / sp.max()),
                                color=T["accent"], opacity=0.9, line=dict(color="white", width=1)),
                    customdata=np.column_stack([cd[presente], agg.estado[presente].map(sp)]),
                    hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[4]:,} registros de la "
                                  "especie<extra>Clic para elegir el estado</extra>",
                    name="Con registros de la especie"),
            ])
        else:  # el número dentro de cada burbuja = especies endémicas
            fig = go.Figure(go.Scattergeo(
                lat=agg.latitud, lon=agg.longitud, mode="markers+text", customdata=cd,
                text=agg.endemicas, textfont=dict(size=10, color="white"),
                marker=dict(size=size, color=agg.endemicas, colorscale=T["scale"], opacity=0.92,
                            line=dict(color="white", width=1), showscale=True,
                            colorbar=dict(title="Especies<br>endémicas", thickness=12, len=0.6)),
                hovertemplate=hover + "<extra>Clic para elegir</extra>",
            ))
    else:
        pts = df.sample(min(len(df), config.MAP_MAX_POINTS), random_state=1)
        fig = go.Figure()
        for i, g in enumerate(pts.grupo.value_counts().index):
            sub = pts[pts.grupo == g]
            fig.add_trace(go.Scattergeo(
                lat=sub.latitud, lon=sub.longitud, mode="markers", name=str(g),
                marker=dict(size=6, color=T["sequence"][i % len(T["sequence"])],
                            opacity=0.35 if especie_sel else 0.75),
                customdata=np.stack([sub.especie, sub.nombre_comun,
                                     sub.anio.astype("float").fillna(0).astype(int)], axis=1),
                hovertemplate="<b>%{customdata[1]}</b><br><i>%{customdata[0]}</i>"
                              "<br>Año: %{customdata[2]}<extra>Clic: abrir ficha</extra>",
            ))
        if especie_sel:  # la especie elegida, completa (sin muestreo) y encima
            sel = df[df.especie == especie_sel]
            if len(sel):
                fig.add_trace(go.Scattergeo(
                    lat=sel.latitud, lon=sel.longitud, mode="markers",
                    name=str(sel.nombre_comun.iloc[0]),
                    marker=dict(size=11, color=T["accent"], line=dict(color="white", width=1.5)),
                    customdata=np.stack([sel.especie, sel.nombre_comun,
                                         sel.anio.astype("float").fillna(0).astype(int)], axis=1),
                    hovertemplate="<b>%{customdata[1]}</b><br>Año: %{customdata[2]}<extra></extra>",
                ))

    _geo_layout(fig, fit=bool(estado_sel))
    fig = _style(fig, height=520)
    fig.update_layout(showlegend=bool(estado_sel) or bool(especie_sel),
                      legend=dict(orientation="h", y=-0.02, x=0, bgcolor="rgba(255,255,255,.85)"))
    return fig


# ---------------------------------------------------------------------------
# 2a. TREEMAP grupo → especie
# ---------------------------------------------------------------------------
def create_treemap_fig(df: pd.DataFrame, especie_sel: str | None = None,
                       per_group: int = config.TREEMAP_SPECIES_PER_GROUP) -> go.Figure:
    """Rectángulos por grupo y especie. Tamaño = registros, color = categoría NOM-059,
    ★ = endémica. En cada grupo se nombran sus `per_group` especies con más registros;
    el resto se junta en 'Otras N especies'. La especie elegida siempre se muestra."""
    if df.empty:
        return empty_fig(height=470)
    sp = (df.groupby("especie", observed=True)
            .agg(registros=("especie", "size"), nombre=("nombre_comun", "first"),
                 grupo=("grupo", "first"), endemica=("endemica", "first"),
                 nom059=("nom059", "first"))
            .reset_index())
    for c in ["especie", "nombre", "grupo", "nom059"]:
        sp[c] = sp[c].astype(str)
    rank = sp.groupby("grupo").registros.rank(method="first", ascending=False)
    top = sp[(rank <= per_group) | (sp.especie == especie_sel)]
    resto = sp[~sp.especie.isin(top.especie)]

    ids, labels, parents, values, colors, cdata, lines = [], [], [], [], [], [], []
    for g, total in sp.groupby("grupo").registros.sum().sort_values(ascending=False).items():
        ids.append(f"g::{g}"); labels.append(g); parents.append(""); values.append(int(total))
        colors.append("#EDE6D6"); lines.append(0)
        n_sp = int((sp.grupo == g).sum())
        cdata.append(["grupo", g, g, f"{n_sp} especies", "", ""])
    for r in top.itertuples():
        ids.append(f"s::{r.especie}")
        labels.append(("★ " if r.endemica else "") + r.nombre)
        parents.append(f"g::{r.grupo}"); values.append(int(r.registros))
        colors.append(T["nom059"].get(r.nom059, T["nom059"]["Sin categoría"]))
        lines.append(5 if r.especie == especie_sel else 1)
        cdata.append(["especie", r.especie, r.nombre, r.especie,
                      config.NOM059_LABELS.get(r.nom059, ""),
                      "Endémica de México" if r.endemica else ""])
    for g, sub in resto.groupby("grupo"):
        ids.append(f"o::{g}"); labels.append(f"Otras {len(sub)} especies")
        parents.append(f"g::{g}"); values.append(int(sub.registros.sum()))
        colors.append("#E9E3D5"); lines.append(1)
        cdata.append(["otras", g, f"Otras {len(sub)} especies", "", "", ""])

    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
        marker=dict(colors=colors,
                    line=dict(color=[T["accent"] if w == 5 else "white" for w in lines],
                              width=lines)),
        customdata=cdata, maxdepth=3, tiling=dict(pad=2),
        # uid nuevo en cada render: Plotly descarta el zoom interno del clic y el treemap
        # vuelve a la vista completa (el clic abre la ficha, no hace zoom)
        uid=uuid.uuid4().hex,
        texttemplate="<b>%{label}</b><br>%{value:,}",
        hovertemplate="<b>%{customdata[2]}</b><br><i>%{customdata[3]}</i><br>%{value:,} registros"
                      "<br>%{customdata[4]}<br>%{customdata[5]}<extra>Clic: abrir ficha</extra>",
        pathbar=dict(visible=False),
    ))
    fig = _style(fig, height=540)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


# ---------------------------------------------------------------------------
# 2b. BARRAS: TOP N ESPECIES O FAMILIAS (alternativa al treemap)
# ---------------------------------------------------------------------------
def create_species_bar_fig(df: pd.DataFrame, selected: str | None = None,
                           top_n: int = config.TOP_N, by: str = "especie") -> go.Figure:
    """Top N especies (by="especie") o familias (by="familia") con más registros.
    Especies: verde = endémica de México, tierra = no endémica. Acento = seleccionada."""
    if df.empty:
        return empty_fig()
    if by == "familia":
        top = (df.groupby("familia", observed=True)
                 .agg(registros=("especie", "size"), especies=("especie", "nunique"))
                 .nlargest(top_n, "registros").iloc[::-1].reset_index())
        top["clave"] = top.familia.astype(str)
        top["nombre"] = top.clave
        top["detalle"] = top.especies.astype(str) + " especies"
        colores = np.full(len(top), T["secondary"], dtype=object)
    else:
        top = (df.groupby("especie", observed=True)
                 .agg(registros=("especie", "size"), nombre=("nombre_comun", "first"),
                      endemica=("endemica", "first"))
                 .nlargest(top_n, "registros")
                 .iloc[::-1]          # invertir: la mayor queda arriba en barras horizontales
                 .reset_index())
        top["clave"], top["nombre"] = top.especie.astype(str), top.nombre.astype(str)
        # Si dos especies comparten nombre común, se agrega el científico
        dup = top.nombre.duplicated(keep=False)
        top["nombre"] = top.nombre.where(~dup, top.nombre + " (" + top.clave + ")")
        top["detalle"] = np.where(top.endemica, "Endémica de México", "")
        colores = np.where(top.endemica, T["primary"], T["earth"]).astype(object)
    if selected:
        colores = np.where(top.clave == selected, T["accent"], colores)

    fig = go.Figure(go.Bar(
        x=top.registros, y=top.nombre, orientation="h", marker=dict(color=list(colores)),
        customdata=np.stack([top.clave, top.detalle], axis=1),
        text=top.registros, texttemplate="%{text:,}", textposition="outside",
        cliponaxis=False, showlegend=False,
        hovertemplate="<b>%{y}</b><br><i>%{customdata[0]}</i><br>%{x:,} registros"
                      "<br>%{customdata[1]}<extra>Clic para filtrar</extra>",
    ))
    fig.update_xaxes(title="Registros", range=[0, top.registros.max() * 1.18])
    fig.update_yaxes(title=None, automargin=True)
    if by == "especie":  # leyenda manual de colores
        for nombre, color in [("Endémica de México", T["primary"]), ("No endémica", T["earth"])]:
            fig.add_trace(go.Bar(x=[None], y=[None], name=nombre, marker_color=color,
                                 orientation="h", hoverinfo="skip"))
    return _style(fig, height=max(320, 34 * len(top) + 90))


# ---------------------------------------------------------------------------
# 3. CALENDARIO DE AVISTAMIENTO (heatmap grupo × mes)
# ---------------------------------------------------------------------------
def create_heatmap_fig(df: pd.DataFrame, mes_sel: int | None = None,
                       grupo_sel: str | None = None) -> go.Figure:
    """Filas = grupos, columnas = meses. Valor = % de los registros de ESE grupo que caen
    en cada mes (normalizado por fila: así se comparan patrones, no tamaños)."""
    if df.empty:
        return empty_fig(height=420)
    tabla = (df.groupby(["grupo", "mes"], observed=True).size().unstack(fill_value=0)
               .reindex(columns=range(1, 13), fill_value=0))
    tabla = tabla[tabla.sum(axis=1) > 0]
    tabla = tabla.loc[tabla.sum(axis=1).sort_values(ascending=True).index]  # mayor arriba
    pct = tabla.div(tabla.sum(axis=1), axis=0) * 100
    grupos = [str(g) for g in tabla.index]
    custom = np.array([[[g, m, int(tabla.loc[g, m])] for m in range(1, 13)] for g in tabla.index],
                      dtype=object)

    fig = go.Figure(go.Heatmap(
        z=pct.values, x=config.MESES, y=grupos, customdata=custom,
        colorscale=T["scale"], xgap=3, ygap=3,
        text=np.round(pct.values).astype(int), texttemplate="%{text}%",
        textfont=dict(size=11),
        colorbar=dict(title="% de los<br>registros<br>del grupo", thickness=12, len=0.8),
        hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.1f}% de sus registros"
                      "<br>%{customdata[2]:,} registros<extra>Clic para filtrar</extra>",
    ))
    # Nota: al hacer clic, Dash entrega x (mes) e y (grupo) de la celda; app.py usa esos valores.
    # Resaltar el mes y el grupo elegidos con un marco de acento
    if mes_sel:
        fig.add_shape(type="rect", x0=mes_sel - 1.5, x1=mes_sel - 0.5, y0=-0.5,
                      y1=len(grupos) - 0.5, line=dict(color=T["accent"], width=3))
    if grupo_sel in grupos:
        i = grupos.index(grupo_sel)
        fig.add_shape(type="rect", x0=-0.5, x1=11.5, y0=i - 0.5, y1=i + 0.5,
                      line=dict(color=T["accent"], width=3))
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_yaxes(showgrid=False, automargin=True)
    return _style(fig, height=max(300, 34 * len(grupos) + 80))


# ---------------------------------------------------------------------------
# 4. RELOJ DE TEMPORADA de una especie (ficha)
# ---------------------------------------------------------------------------
def create_species_clock_fig(df: pd.DataFrame) -> go.Figure:
    """Barras polares: registros de la especie por mes. El mes pico va en color acento."""
    con_mes = df.dropna(subset=["mes"])
    if con_mes.empty:
        return empty_fig("Sin fechas registradas", height=250)
    por_mes = con_mes.groupby("mes").size().reindex(range(1, 13), fill_value=0)
    pico = int(por_mes.idxmax())
    colores = [T["accent"] if m == pico else T["secondary"] for m in range(1, 13)]
    fig = go.Figure(go.Barpolar(
        r=por_mes.values, theta=config.MESES, marker=dict(color=colores, line=dict(color="white")),
        hovertemplate="%{theta}: %{r:,} registros<extra></extra>",
    ))
    fig.update_layout(
        polar=dict(bgcolor=T["card"], angularaxis=dict(direction="clockwise", rotation=90,
                                                         tickfont=dict(size=10)),
                   radialaxis=dict(showticklabels=False, gridcolor=T["grid"])),
        showlegend=False,
    )
    fig = _style(fig, height=250)
    fig.update_layout(margin=dict(l=30, r=30, t=20, b=20))
    return fig
