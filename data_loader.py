"""
data_loader.py — Carga del dataset procesado y filtros componibles.

Dos tipos de filtro, ambos funciones PURAS (DataFrame -> DataFrame):

1. Por DIMENSIÓN (los usa el filtro global y las selecciones por clic):
       by_estado, by_grupo, by_familia, by_especie, by_mes, by_nom059, by_years
   apply_filters() los encadena todos según un diccionario de selección.

2. Por VISTA (reglas de limpieza de cada visualización, usando las banderas ok_*
   que creó scripts/prepare_data.py):
       for_map, for_species_ranking, for_family_ranking, for_seasonality, for_detail
   Así un registro sin fecha no sale del mapa, y uno sin coordenadas no sale del ranking.
"""
from __future__ import annotations

import gc

import numpy as np
import pandas as pd

import config

# Claves de la selección (controles globales + clics en gráficos)
SELECTION_KEYS = ("estado", "grupo", "familia", "especie", "mes", "nom059", "anios")


# ---------------------------------------------------------------------------
# Carga (una sola vez al iniciar la app)
# ---------------------------------------------------------------------------
def load_data() -> tuple[pd.DataFrame, bool]:
    """Devuelve (df, es_muestra).
    1) Lee data/processed_mammals.parquet (caso normal).
    2) Si falta y hay .zip/.sqlite en data/raw, intenta generarlo con el ETL.
    3) Si tampoco, usa datos sintéticos de muestra: la app nunca se rompe."""
    raw = list(config.RAW_DIR.glob("*.zip")) + list(config.RAW_DIR.glob("*.sqlite"))
    if not config.PROCESSED_PATH.exists() and raw:
        try:
            from scripts import prepare_data
            print("No hay caché procesada: generando con scripts/prepare_data.py ...")
            prepare_data.main_from_app()
        except Exception as exc:  # noqa: BLE001
            print(f"No se pudo generar la caché: {exc}")

    if config.PROCESSED_PATH.exists():
        df = pd.read_parquet(config.PROCESSED_PATH)
        _release_arrow_memory()
        return df, False

    print("AVISO: usando datos de muestra sintéticos.")
    return make_sample_data(), True


def _release_arrow_memory() -> None:
    """Devuelve al sistema la memoria temporal que pyarrow usó al leer el parquet."""
    try:
        import pyarrow as pa
        gc.collect()
        pa.default_memory_pool().release_unused()
    except Exception:  # noqa: BLE001
        pass


def make_sample_data(n: int = 3000, seed: int = 7) -> pd.DataFrame:
    """Datos sintéticos con las mismas columnas que el parquet real (solo demo)."""
    rng = np.random.default_rng(seed)
    especies = [  # (científico, común, grupo, familia, endémica, NOM-059)
        ("Panthera onca", "jaguar", "Carnívoros", "Felidae", False, "P"),
        ("Nasua narica", "coatí norteño", "Carnívoros", "Procyonidae", False, "Sin categoría"),
        ("Megaptera novaeangliae", "ballena jorobada", "Ballenas y delfines", "Balaenopteridae", False, "Pr"),
        ("Ateles geoffroyi", "mono araña", "Monos", "Atelidae", False, "P"),
        ("Leptonycteris yerbabuenae", "murciélago magueyero menor", "Murciélagos", "Phyllostomidae", False, "Sin categoría"),
        ("Romerolagus diazi", "teporingo", "Conejos y liebres", "Leporidae", True, "P"),
        ("Odocoileus virginianus", "venado cola blanca", "Venados y pecaríes", "Cervidae", False, "Sin categoría"),
        ("Peromyscus difficilis", "ratón de roca", "Roedores", "Cricetidae", True, "Sin categoría"),
    ]
    centros = {"Chiapas": (16.5, -92.6), "Oaxaca": (17.0, -96.7), "Baja California Sur": (25.0, -111.6),
               "Quintana Roo": (19.6, -88.0), "Estado de México": (19.3, -99.6), "Jalisco": (20.6, -103.4)}
    i = rng.integers(0, len(especies), n)
    edo = rng.choice(list(centros), n)
    df = pd.DataFrame({
        "estado": edo, "municipio": "Muestra", "localidad": "Localidad de muestra",
        "latitud": (np.array([centros[e][0] for e in edo]) + rng.normal(0, .6, n)).astype("float32"),
        "longitud": (np.array([centros[e][1] for e in edo]) + rng.normal(0, .6, n)).astype("float32"),
        "altitud": rng.integers(0, 3000, n).astype("float32"),
        "anio": pd.array(rng.integers(1950, 2026, n), dtype="Int16"),
        "mes": pd.array(rng.integers(1, 13, n), dtype="Int8"),
        "especie": [especies[k][0] for k in i], "nombre_comun": [especies[k][1] for k in i],
        "grupo": [especies[k][2] for k in i], "familia": [especies[k][3] for k in i],
        "endemica": [especies[k][4] for k in i], "nom059": [especies[k][5] for k in i],
        "anp": "", "institucion": "MUESTRA", "registro_marino": False,
        "ok_mapa": True, "ok_especie": True, "ok_familia": True, "ok_temporal": True,
    })
    for c in ["estado", "especie", "nombre_comun", "grupo", "familia", "nom059", "anp", "institucion"]:
        df[c] = df[c].astype("category")
    return df


# ---------------------------------------------------------------------------
# 1. Filtros por DIMENSIÓN (puros y componibles: valor vacío = no filtrar)
# ---------------------------------------------------------------------------
def by_estado(df, estado):
    return df if not estado else df[df.estado == estado]


def by_grupo(df, grupo):
    return df if not grupo else df[df.grupo == grupo]


def by_familia(df, familia):
    return df if not familia else df[df.familia == familia]


def by_especie(df, especie):
    return df if not especie else df[df.especie == especie]


def by_mes(df, mes):
    return df if not mes else df[df.mes == mes]


def by_nom059(df, cat):
    return df if not cat else df[df.nom059 == cat]


def by_years(df, anios, full_range: tuple[int, int]):
    """Rango completo = no filtrar (se conservan los registros sin año).
    Rango reducido = solo registros con año dentro del rango."""
    if not anios or tuple(anios) == tuple(full_range):
        return df
    return df[df.anio.between(anios[0], anios[1]).fillna(False).astype(bool)]


def apply_filters(df: pd.DataFrame, sel: dict, full_years: tuple[int, int],
                  ignore: tuple[str, ...] = ()) -> pd.DataFrame:
    """Encadena todos los filtros activos de la selección.
    `ignore` omite dimensiones: p. ej. el gráfico de meses ignora "mes" para seguir
    mostrando los 12 meses con el elegido resaltado."""
    pasos = {
        "estado": lambda d: by_estado(d, sel.get("estado")),
        "grupo": lambda d: by_grupo(d, sel.get("grupo")),
        "familia": lambda d: by_familia(d, sel.get("familia")),
        "especie": lambda d: by_especie(d, sel.get("especie")),
        "mes": lambda d: by_mes(d, sel.get("mes")),
        "nom059": lambda d: by_nom059(d, sel.get("nom059")),
        "anios": lambda d: by_years(d, sel.get("anios"), full_years),
    }
    for clave, paso in pasos.items():
        if clave not in ignore:
            df = paso(df)
    return df


# ---------------------------------------------------------------------------
# 2. Filtros por VISTA (reglas de limpieza de cada visualización)
# ---------------------------------------------------------------------------
def for_map(df):
    """Mapa: coordenadas válidas dentro de México y estado identificado."""
    return df[df.ok_mapa]


def for_species_ranking(df):
    """Ranking de especies: solo registros con especie válida."""
    return df[df.ok_especie]


def for_family_ranking(df):
    """Ranking de familias: solo registros con familia válida (aunque falte especie)."""
    return df[df.ok_familia]


def for_seasonality(df):
    """Estacionalidad: solo registros con mes (1-12) y año lógico."""
    return df[df.ok_temporal]


def for_detail(df, max_rows: int = config.TABLE_MAX_ROWS) -> pd.DataFrame:
    """Tabla: columnas de la ficha, registros más recientes primero."""
    d = df.sort_values(["anio", "mes"], ascending=False, na_position="last").head(max_rows)
    anio = d.anio.astype("string").fillna("s/f")
    mes = d.mes.astype("string").str.zfill(2).fillna("??")
    coords = (d.latitud.round(3).astype("string") + ", " + d.longitud.round(3).astype("string"))
    out = d.assign(
        fecha=anio + "-" + mes,
        coordenadas=coords.where(d.ok_mapa, "fuera de rango"),
        altitud=d.altitud.round(0).astype("Int32").astype("string"),
        nom059=d.nom059.astype(str).map(config.NOM059_LABELS),
    )
    return out[list(config.TABLE_COLUMNS)].astype("string").fillna("")


# ---------------------------------------------------------------------------
# Opciones de los controles
# ---------------------------------------------------------------------------
def options_for(df: pd.DataFrame, column: str, exclude=("Sin familia", "Otros")) -> list[dict]:
    valores = sorted(str(v) for v in df[column].dropna().unique() if v and v not in exclude)
    return [{"label": v, "value": v} for v in valores]


def species_options(df: pd.DataFrame) -> list[dict]:
    """'nombre común — Nombre científico' (valor = científico), solo especies válidas."""
    pares = (df[df.ok_especie][["especie", "nombre_comun"]]
             .drop_duplicates("especie").sort_values("nombre_comun"))
    return [{"label": f"{n} — {e}", "value": e} for e, n in zip(pares.especie, pares.nombre_comun)]


def year_bounds(df: pd.DataFrame) -> tuple[int, int]:
    return config.YEAR_MIN_SLIDER, int(df.anio.max())
