"""
figures.py — Funciones PURAS: reciben un DataFrame ya filtrado (y la selección
actual para resaltarla) y devuelven una figura de Plotly. No leen archivos ni
conocen Dash.

Cada barra/burbuja lleva `customdata` con el valor que se usará como filtro
cuando el usuario haga clic (lo lee app.py en el callback de clics).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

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


def create_map_fig(df: pd.DataFrame, estado_sel: str | None = None) -> go.Figure:
    """Sin estado elegido: una burbuja por estado (tamaño = registros, color = especies).
    Con estado elegido: puntos de registros (muestra) coloreados por grupo."""
    if df.empty:
        return empty_fig(height=460)

    if not estado_sel:
        terrestres = df[~df.registro_marino] if (~df.registro_marino).any() else df
        cent = terrestres.groupby("estado", observed=True)[["latitud", "longitud"]].median()
        registros = df.groupby("estado", observed=True).size().rename("registros")
        # Especies: solo registros con especie válida (los "sin identificar" no cuentan)
        especies = (df[df.ok_especie].groupby("estado", observed=True).especie.nunique()
                    .rename("especies"))
        agg = (pd.concat([registros, especies], axis=1).fillna(0)
                 .join(cent, how="inner").reset_index())
        size = 10 + 34 * np.sqrt(agg.registros / agg.registros.max())
        fig = go.Figure(go.Scattergeo(
            lat=agg.latitud, lon=agg.longitud, mode="markers",
            marker=dict(size=size, color=agg.especies, colorscale=T["scale"],
                        opacity=0.9, line=dict(color="white", width=1), showscale=True,
                        colorbar=dict(title="Especies", thickness=12, len=0.6)),
            customdata=np.stack([agg.estado, agg.registros, agg.especies], axis=1),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[2]} especies"
                          "<br>%{customdata[1]:,} registros<extra>Clic para elegir</extra>",
        ))
    else:
        pts = df.sample(min(len(df), config.MAP_MAX_POINTS), random_state=1)
        fig = go.Figure()
        for i, g in enumerate(pts.grupo.value_counts().index):
            sub = pts[pts.grupo == g]
            fig.add_trace(go.Scattergeo(
                lat=sub.latitud, lon=sub.longitud, mode="markers", name=str(g),
                marker=dict(size=6, color=T["sequence"][i % len(T["sequence"])], opacity=0.75),
                customdata=np.stack([sub.especie, sub.nombre_comun,
                                     sub.anio.astype("float").fillna(0).astype(int)], axis=1),
                hovertemplate="<b>%{customdata[1]}</b><br><i>%{customdata[0]}</i>"
                              "<br>Año: %{customdata[2]}<extra>Clic: ver esta especie</extra>",
            ))

    _geo_layout(fig, fit=bool(estado_sel))
    fig = _style(fig, height=460)
    fig.update_layout(showlegend=bool(estado_sel),
                      legend=dict(orientation="h", y=-0.02, x=0, bgcolor="rgba(255,255,255,.85)"))
    return fig


# ---------------------------------------------------------------------------
# 2. RANKING DE ESPECIES O FAMILIAS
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
# 3. ESTACIONALIDAD
# ---------------------------------------------------------------------------
def create_seasonality_fig(df: pd.DataFrame, mes_sel: int | None = None) -> go.Figure:
    """Registros por mes (barras) y especies distintas por mes (línea)."""
    con_mes = df.dropna(subset=["mes"])
    if con_mes.empty:
        return empty_fig()
    por_mes = (con_mes.groupby("mes").agg(registros=("especie", "size"),
                                         especies=("especie", "nunique"))
               .reindex(range(1, 13), fill_value=0))
    meses = config.MESES
    colores = [T["secondary"]] * 12
    if mes_sel:
        colores = [T["accent"] if m == mes_sel else "#C9D6A3" for m in range(1, 13)]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=meses, y=por_mes.registros, name="Registros", marker_color=colores,
                         customdata=list(range(1, 13)),
                         hovertemplate="%{x}: %{y:,} registros<extra>Clic para filtrar</extra>"),
                  secondary_y=False)
    fig.add_trace(go.Scatter(x=meses, y=por_mes.especies, name="Especies distintas",
                             mode="lines+markers", line=dict(color=T["primary"], width=3),
                             customdata=list(range(1, 13)),
                             hovertemplate="%{x}: %{y} especies<extra></extra>"),
                  secondary_y=True)
    fig.update_yaxes(title_text="Registros", secondary_y=False)
    fig.update_yaxes(title_text="Especies", secondary_y=True, showgrid=False,
                     rangemode="tozero", tickformat=",d")
    fig.update_yaxes(tickformat=",d", secondary_y=False)
    return _style(fig, height=360)


# ---------------------------------------------------------------------------
# 4. RIESGO (NOM-059-SEMARNAT)
# ---------------------------------------------------------------------------
def create_extra_fig(df: pd.DataFrame, nom_sel: str | None = None) -> go.Figure:
    """Especies por categoría de riesgo NOM-059 (el tooltip indica cuántas son endémicas)."""
    if df.empty:
        return empty_fig()
    sp = df.drop_duplicates("especie")
    tabla = (sp.groupby("nom059", observed=True)
               .agg(especies=("especie", "size"), endemicas=("endemica", "sum"))
               .reindex(config.NOM059_ORDER, fill_value=0).reset_index())
    tabla["label"] = tabla.nom059.map(config.NOM059_LABELS)
    opac = [1 if (not nom_sel or c == nom_sel) else 0.35 for c in tabla.nom059]

    fig = go.Figure(go.Bar(
        x=tabla.especies, y=tabla.label, orientation="h",
        marker=dict(color=[T["nom059"][c] for c in tabla.nom059], opacity=opac),
        customdata=np.stack([tabla.nom059, tabla.endemicas], axis=1),
        text=[f"{e:,}" if e else "" for e in tabla.especies],
        textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x} especies<br>%{customdata[1]} endémicas"
                      "<extra>Clic para filtrar</extra>",
    ))
    fig.update_xaxes(title="Especies", range=[0, max(tabla.especies.max(), 1) * 1.15])
    fig.update_yaxes(title=None, automargin=True)
    fig.update_layout(showlegend=False)
    return _style(fig, height=300)
