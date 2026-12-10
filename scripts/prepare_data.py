"""
scripts/prepare_data.py — ETL: SNIB (.zip / .sqlite) -> data/processed_mammals.parquet

Se ejecuta UNA vez en tu computadora. El parquet resultante (~7 MB) se sube al repo
y la app lo lee al iniciar; así Render (512 MB) nunca toca el SQLite de 2 GB.

Uso:
    python scripts/prepare_data.py --source ruta/al/mamiferos.20260301.sqlite.zip
    python scripts/prepare_data.py --source ruta/al/mamiferos.sqlite
    python scripts/prepare_data.py          # busca en data/raw/ o descarga de SNIB

Estructura de la limpieza (cada paso queda en data/cleaning_log.csv):
  A. LIMPIEZA BASE (aplica a todo el panel)
     A1. Detectar columnas equivalentes (especie, familia, estado, fecha, ...).
     A2. Normalizar textos (espacios, mayúsculas, vacíos -> nulo real).
     A3. Solo México (el archivo trae también Colombia, Centroamérica, Caribe...).
     A4. Quitar fósiles, taxones extintos y especies exóticas/domésticas (no es fauna
         que un ecoturista pueda observar).
     A5. Estados con nombres cortos; registros marinos -> estado costero.
  B. REGLAS POR VISUALIZACIÓN (no se borran filas: se crean banderas booleanas)
     B1. ok_mapa       -> coordenadas numéricas dentro de México y estado identificado.
     B2. ok_especie    -> especie válida (las subespecies se agrupan en su especie).
         ok_familia    -> familia válida (sirve aunque falte la especie).
     B3. ok_temporal   -> mes 1-12 y año entre 1800 y el año actual.
     B4. Riesgo NOM-059 (Pr, A, P, E) y columnas mínimas para la tabla de detalle.
  C. Generalización de coordenadas de especies P/E (~10 km) por conservación.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sqlite3
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

# ---------------------------------------------------------------------------
# A1. Columnas equivalentes: nombre lógico -> candidatos (se usa el primero que exista)
# ---------------------------------------------------------------------------
CANDIDATES = {
    "pais": ["paismapa", "pais", "country"],
    "estado": ["estadomapa", "estado", "entidad", "stateprovince"],
    "estado_marino": ["mt24nombreestadomapa"],
    "municipio": ["municipiomapa", "municipio", "county"],
    "municipio_marino": ["mt24nombremunicipiomapa"],
    "localidad": ["localidad", "locality"],
    "latitud": ["latitud", "lat", "decimallatitude"],
    "longitud": ["longitud", "lon", "long", "decimallongitude"],
    "altitud": ["altitudmapa", "altitud", "elevation"],
    "anio": ["aniocolecta", "anio", "year"],
    "mes": ["mescolecta", "mes", "month"],
    "fecha": ["fechacolecta", "fecha", "eventdate"],
    "especie": ["especievalida", "especie", "nombrecientifico", "scientificname"],
    "infraespecie": ["categoriainfraespecievalida", "categoriainfraespecie"],
    "familia": ["familiavalida", "familia", "family"],
    "orden": ["ordenvalido", "orden", "order"],
    "nombre_comun": ["nombrecomun", "nombre_comun", "vernacularname"],
    "endemismo": ["endemismo"],
    "riesgo": ["nom059", "categoriariesgo", "iucn"],
    "anp": ["anp"],
    "fosil": ["ejemplarfosil"],
    "extinto": ["taxonextinto"],
    "exotica": ["exoticainvasora"],
    "institucion": ["institucion", "institutioncode"],
}

ESTADOS = {
    "AGUASCALIENTES": "Aguascalientes", "BAJA CALIFORNIA": "Baja California",
    "BAJA CALIFORNIA SUR": "Baja California Sur", "CAMPECHE": "Campeche",
    "CHIAPAS": "Chiapas", "CHIHUAHUA": "Chihuahua", "CIUDAD DE MEXICO": "Ciudad de México",
    "COAHUILA DE ZARAGOZA": "Coahuila", "COLIMA": "Colima", "DURANGO": "Durango",
    "GUANAJUATO": "Guanajuato", "GUERRERO": "Guerrero", "HIDALGO": "Hidalgo",
    "JALISCO": "Jalisco", "MEXICO": "Estado de México", "MICHOACAN DE OCAMPO": "Michoacán",
    "MORELOS": "Morelos", "NAYARIT": "Nayarit", "NUEVO LEON": "Nuevo León",
    "OAXACA": "Oaxaca", "PUEBLA": "Puebla", "QUERETARO": "Querétaro",
    "QUINTANA ROO": "Quintana Roo", "SAN LUIS POTOSI": "San Luis Potosí",
    "SINALOA": "Sinaloa", "SONORA": "Sonora", "TABASCO": "Tabasco",
    "TAMAULIPAS": "Tamaulipas", "TLAXCALA": "Tlaxcala",
    "VERACRUZ DE IGNACIO DE LA LLAVE": "Veracruz", "YUCATAN": "Yucatán",
    "ZACATECAS": "Zacatecas",
}

ORDENES = {
    "Rodentia": "Roedores", "Chiroptera": "Murciélagos", "Carnivora": "Carnívoros",
    "Cetacea": "Ballenas y delfines", "Artiodactyla": "Venados y pecaríes",
    "Lagomorpha": "Conejos y liebres", "Didelphimorphia": "Tlacuaches",
    "Soricomorpha": "Musarañas y topos", "Eulipotyphla": "Musarañas y topos",
    "Primates": "Monos", "Perissodactyla": "Tapires", "Cingulata": "Armadillos",
    "Pilosa": "Osos hormigueros", "Sirenia": "Manatíes",
}


# ---------------------------------------------------------------------------
# Bitácora: cada paso registra cuántos registros se conservan / descartan / marcan
# ---------------------------------------------------------------------------
class CleaningLog:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, etapa: str, paso: str, conservados: int, afectados: int, nota: str = "") -> None:
        self.rows.append({"etapa": etapa, "paso": paso, "registros_conservados": conservados,
                          "registros_afectados": afectados, "nota": nota})
        print(f"  [{etapa}] {paso}: afectados {afectados:,} | conservados {conservados:,}"
              + (f"  ({nota})" if nota else ""))

    def save(self, path: Path) -> None:
        pd.DataFrame(self.rows).to_csv(path, index=False)


LOG = CleaningLog()


# ---------------------------------------------------------------------------
# Obtener el .sqlite (descarga y/o descompresión)
# ---------------------------------------------------------------------------
def locate_sqlite(source: str | None, workdir: Path) -> Path:
    if source is None:
        locales = sorted(config.RAW_DIR.glob("*.sqlite")) + sorted(config.RAW_DIR.glob("*.zip"))
        if locales:
            source = str(locales[0])
        else:
            config.RAW_DIR.mkdir(parents=True, exist_ok=True)
            destino = config.RAW_DIR / Path(config.SOURCE_URL).name
            print(f"Descargando {config.SOURCE_URL} (varios minutos)...")
            urllib.request.urlretrieve(config.SOURCE_URL, destino)
            source = str(destino)

    path = Path(source)
    if path.suffix == ".sqlite":
        return path
    with zipfile.ZipFile(path) as zf:
        # El ZIP trae el archivo nacional (mamiferos.sqlite) y cortes por zona UTM;
        # se usa el de nombre más corto, que es el nacional.
        nombre = min((n for n in zf.namelist() if n.endswith(".sqlite")), key=len)
        print(f"Descomprimiendo {nombre}...")
        zf.extract(nombre, workdir)
    return workdir / nombre


# ---------------------------------------------------------------------------
# A1 + A2. Leer con detección dinámica de columnas y normalizar textos
# ---------------------------------------------------------------------------
def read_sqlite(path: Path) -> pd.DataFrame:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    tablas = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]

    def cols(t):
        try:  # algunas tablas de SpatiaLite son virtuales y sqlite3 no puede leerlas
            return [c[1].lower() for c in con.execute(f"pragma table_info('{t}')")]
        except sqlite3.OperationalError:
            return []

    # La tabla de ejemplares es la que tiene más columnas candidatas
    tabla = max(tablas, key=lambda t: sum(any(c in cols(t) for c in v) for v in CANDIDATES.values()))
    disponibles = cols(tabla)
    mapping = {log: next((c for c in cands if c in disponibles), None)
               for log, cands in CANDIDATES.items()}
    print(f"Tabla '{tabla}' ({len(disponibles)} columnas). Columnas detectadas:")
    for k, v in mapping.items():
        print(f"    {k:<17} <- {v or '(no existe: se crea vacía)'}")

    usadas = {k: v for k, v in mapping.items() if v}
    total = con.execute(f"select count(*) from '{tabla}'").fetchone()[0]
    sql = "select " + ", ".join(f'"{v}" as "{k}"' for k, v in usadas.items()) + f" from '{tabla}'"
    df = pd.concat(pd.read_sql(sql, con, chunksize=200_000), ignore_index=True)
    con.close()
    LOG.add("A1", "Lectura de la tabla de ejemplares", total, 0,
            f"{len(usadas)} de {len(CANDIDATES)} columnas lógicas detectadas")

    for k in CANDIDATES:
        if k not in df.columns:
            df[k] = pd.NA

    # A2. Normalización: espacios dobles/extremos y vacíos -> nulo real
    texto = [c for c in df.columns if c not in ("latitud", "longitud", "altitud", "anio", "mes")]
    vacios_antes = int(df[texto].isna().sum().sum())
    for c in texto:
        s = df[c].astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
        df[c] = s.mask(s.isin(["", "NA", "N/A", "ND", "SIN DATO", "NULL", "None"]))
    vacios = int(df[texto].isna().sum().sum()) - vacios_antes
    df["pais"] = df.pais.str.upper()
    df["estado"] = df.estado.str.upper()
    df["estado_marino"] = df.estado_marino.str.upper()
    LOG.add("A2", "Normalizar textos (espacios, mayúsculas, vacíos a nulo)", len(df), vacios,
            "celdas vacías convertidas a nulo")
    return df


# ---------------------------------------------------------------------------
# Auxiliares
# ---------------------------------------------------------------------------
def spanish_names(cadena) -> list[str]:
    """Separa la lista de nombres comunes y quita los marcados en lengua indígena '(Maya)'."""
    out = []
    for n in str(cadena).split(","):
        n = n.strip()
        if n and "(" not in n and n not in out:
            out.append(n)
    return out


def main_name(lista: list[str]) -> str:
    """'amátze, coatí, coatí norteño, tejón' -> 'coatí norteño' (grupo más repetido y
    dentro de él, el nombre más específico)."""
    if not lista:
        return ""
    primeras = [n.split()[0] for n in lista]
    cab = Counter(primeras)
    top = max(cab, key=lambda w: (cab[w], -primeras.index(w)))
    grupo = [n for n in lista if n.split()[0] == top]
    especificos = [n for n in grupo if not any(o != n and o.startswith(n + " ") for o in grupo)]
    return (especificos or grupo)[0]


def anp_inside(texto) -> str:
    """Solo las ANP donde el registro cae DENTRO (se ignoran las '{a 3 km}')."""
    if pd.isna(texto):
        return ""
    nombres = []
    for parte in str(texto).split(" | "):
        if "{a " in parte:
            continue
        m = re.match(r"\w+»\s*.*?\s*›\s*(.*)", parte)
        if m:
            nombres.append(m.group(1).strip())
    return " | ".join(nombres)


# ---------------------------------------------------------------------------
# A3-A5. Limpieza base
# ---------------------------------------------------------------------------
def base_cleaning(df: pd.DataFrame) -> pd.DataFrame:
    n0 = len(df)
    df = df[df.pais == "MEXICO"].copy()
    LOG.add("A3", "Solo México (paismapa == MEXICO)", len(df), n0 - len(df),
            "fuera Colombia, Centroamérica, Caribe, EUA, Clipperton y sin país")

    n0 = len(df)
    fuera = (df.fosil.eq("SI") | df.extinto.eq("SI") | df.exotica.notna()).fillna(False)
    df = df[~fuera].copy()
    LOG.add("A4", "Quitar fósiles, extintos y exóticas/domésticas", len(df), n0 - len(df),
            "no son fauna silvestre observable")

    # A5. Estado: registros marinos sin estado -> estado costero (mar territorial)
    recup = df.estado.isna() & df.estado_marino.notna()
    df.loc[recup, "estado"] = df.loc[recup, "estado_marino"]
    df.loc[recup, "municipio"] = df.loc[recup, "municipio_marino"]
    df["registro_marino"] = recup.fillna(False).astype(bool)
    LOG.add("A5", "Registros marinos asignados a su estado costero", len(df), int(recup.sum()),
            "ballenas, delfines y lobos marinos")
    df["estado"] = df.estado.map(ESTADOS)  # nombres cortos; no reconocido -> nulo
    LOG.add("A5", "Registros sin estado identificable (se conservan, fuera del mapa)", len(df),
            int(df.estado.isna().sum()), "mar abierto")
    df["municipio"] = df.municipio.str.title()
    return df


# ---------------------------------------------------------------------------
# B. Reglas por visualización (banderas)
# ---------------------------------------------------------------------------
def rules_for_map(df: pd.DataFrame) -> pd.DataFrame:
    """B1. Mapa: coordenadas numéricas dentro de México + estado identificado."""
    df["latitud"] = pd.to_numeric(df.latitud, errors="coerce")
    df["longitud"] = pd.to_numeric(df.longitud, errors="coerce")
    (la0, la1), (lo0, lo1) = config.VALID_LAT, config.VALID_LON
    # Validar signo: longitudes positivas que serían válidas en negativo
    signo = df.longitud.between(-lo1, -lo0) & df.latitud.between(la0, la1)
    df.loc[signo, "longitud"] = -df.loc[signo, "longitud"]
    LOG.add("B1", "Mapa: longitudes con signo corregido", len(df), int(signo.sum()))
    coords = df.latitud.between(la0, la1) & df.longitud.between(lo0, lo1)
    df["ok_mapa"] = (coords & df.estado.notna()).fillna(False).astype(bool)
    LOG.add("B1", "Mapa: registros válidos (coordenadas en México + estado)",
            int(df.ok_mapa.sum()), int((~df.ok_mapa).sum()), "los demás no se dibujan en el mapa")
    return df


def rules_for_taxonomy(df: pd.DataFrame) -> pd.DataFrame:
    """B2. Ranking: especie válida (subespecie -> especie) y familia válida."""
    binomio = (df.especie.str.replace(r"\s*\([^)]*\)", "", regex=True)  # quita subgénero
           .str.split().str[:2].str.join(" "))
    df["es_subespecie"] = df.infraespecie.notna()
    df["especie"] = binomio.where(binomio.str.count(" ") == 1)
    df["ok_especie"] = df.especie.notna()
    df["ok_familia"] = df.familia.notna()
    LOG.add("B2", "Especies: subespecies agrupadas en su especie", int(df.ok_especie.sum()),
            int(df.es_subespecie.sum()))
    LOG.add("B2", "Especies: registros sin especie válida (fuera del ranking de especies)",
            int(df.ok_especie.sum()), int((~df.ok_especie).sum()), "identificados solo a género")
    LOG.add("B2", "Familias: registros sin familia válida (fuera del ranking de familias)",
            int(df.ok_familia.sum()), int((~df.ok_familia).sum()))

    # Etiqueta para registros identificados solo a género (aparecen en mapa y tabla)
    genero = df.especie.fillna(df["especie_original"]).str.split().str[0]
    df["especie"] = (df.especie.fillna(genero + " sp.")          # 'Peromyscus sp.'
                     .fillna(df.familia + " (sin especie)")      # solo familia
                     .fillna("Sin identificar"))
    df["familia"] = df.familia.fillna("Sin familia")

    # Orden -> grupo en español (si falta, se toma de otros registros de la especie)
    orden_sp = df[df.orden.notna()].groupby("especie").orden.agg(lambda s: s.mode()[0])
    df["orden"] = df.orden.fillna(df.especie.map(orden_sp))
    df["grupo"] = df.orden.map(ORDENES).fillna(df.orden).fillna("Otros")

    # Nombre común principal (de registros a nivel especie, no de subespecie)
    cn = df[df.nombre_comun.notna() & df.ok_especie]
    cn = cn.assign(nivel=cn.es_subespecie.astype(int)).sort_values("nivel")
    pref = cn.groupby("especie").apply(
        lambda g: g[g.nivel == g.nivel.min()].nombre_comun.mode()[0], include_groups=False)
    principal = pref.map(lambda s: main_name(spanish_names(s)) or s)
    df["nombre_comun"] = df.especie.map(principal)
    # Sin nombre común: palabra más usada en su género/familia + nombre científico
    con = df[df.nombre_comun.notna()].drop_duplicates("especie")
    palabra = con.nombre_comun.str.split().str[0]
    gen = df.especie.str.split().str[0]
    por_gen = palabra.groupby(gen[con.index]).agg(lambda s: s.mode()[0])
    por_fam = palabra.groupby(con.familia).agg(lambda s: s.mode()[0])
    falta = df.nombre_comun.isna()
    generico = gen.map(por_gen).fillna(df.familia.map(por_fam)).fillna("mamífero")
    con_sp = falta & df.ok_especie       # especie válida sin nombre: 'ratón (Peromyscus eva)'
    sin_sp = falta & ~df.ok_especie      # sin especie: 'ratón sin identificar'
    df.loc[con_sp, "nombre_comun"] = generico[con_sp] + " (" + df.especie[con_sp] + ")"
    df.loc[sin_sp, "nombre_comun"] = generico[sin_sp] + " sin identificar"
    LOG.add("B2", "Especies sin nombre común: nombre genérico + científico", len(df),
            int(falta.sum()), f"{df.loc[falta & df.ok_especie, 'especie'].nunique()} especies")
    return df


def rules_for_time(df: pd.DataFrame) -> pd.DataFrame:
    """B3. Estacionalidad: mes 1-12 y año lógico. Sin fecha válida NO se borra el registro."""
    anio_max = date.today().year
    df["anio"] = pd.to_numeric(df.anio, errors="coerce")
    df["mes"] = pd.to_numeric(df.mes, errors="coerce")
    # Si falta año/mes, se intenta extraer de la fecha completa (AAAA-MM-DD)
    f = pd.to_datetime(df.fecha, errors="coerce", format="mixed")
    df["anio"] = df.anio.fillna(f.dt.year)
    df["mes"] = df.mes.fillna(f.dt.month)
    anio_ok = df.anio.between(config.VALID_YEAR_MIN, anio_max)
    mes_ok = df.mes.between(1, 12)
    df.loc[~anio_ok, "anio"] = np.nan
    df.loc[~mes_ok, "mes"] = np.nan
    df["ok_temporal"] = (anio_ok & mes_ok).fillna(False).astype(bool)
    LOG.add("B3", f"Temporal: año inválido (<{config.VALID_YEAR_MIN}, futuro o vacío)",
            int(anio_ok.sum()), int((~anio_ok).sum()), "se conservan en mapa y ranking")
    LOG.add("B3", "Temporal: mes inválido (fuera de 1-12 o vacío)", int(mes_ok.sum()),
            int((~mes_ok).sum()))
    LOG.add("B3", "Temporal: registros válidos para estacionalidad", int(df.ok_temporal.sum()),
            int((~df.ok_temporal).sum()))
    return df


def rules_for_risk_and_detail(df: pd.DataFrame) -> pd.DataFrame:
    """B4. Riesgo NOM-059 a nivel especie + columnas limpias para la tabla de detalle."""
    df["cat"] = df.riesgo.str.extract(r"\((Pr|A|P|E)\)")[0]
    # Se usa la categoría de la ESPECIE: el riesgo de una subespecie no se hereda
    base = df[~df.es_subespecie & df.ok_especie]
    cat_sp = base.groupby("especie").cat.agg(lambda s: s.dropna().mode()[0] if s.notna().any() else None)
    end_sp = base.groupby("especie").endemismo.agg(lambda s: (s == "Endémica").any())
    df["nom059"] = df.especie.map(cat_sp).fillna("Sin categoría")
    df["endemica"] = df.especie.map(end_sp).fillna(False).astype(bool)
    LOG.add("B4", "Riesgo: registros de especies en la NOM-059 (Pr, A, P, E)", len(df),
            int((df.nom059 != "Sin categoría").sum()), "categoría extraída del texto")

    df["altitud"] = pd.to_numeric(df.altitud, errors="coerce")
    df.loc[~df.altitud.between(-100, 6000), "altitud"] = np.nan
    df["anp"] = df.anp.map(anp_inside)
    df["localidad"] = df.localidad.fillna("").str.slice(0, 120)
    df["institucion"] = df.institucion.fillna("")

    # C. Conservación: generalizar coordenadas de especies P y E (~10 km)
    sens = df.nom059.isin(["P", "E"])
    df.loc[sens, ["latitud", "longitud"]] = df.loc[sens, ["latitud", "longitud"]].round(1)
    df.loc[sens, "localidad"] = "(generalizada por conservación)"
    LOG.add("C", "Coordenadas generalizadas (especies P/E)", len(df), int(sens.sum()), "~10 km")
    return df


def build_output(df: pd.DataFrame) -> pd.DataFrame:
    """Solo las columnas que usa el panel, con tipos ligeros (memoria en Render)."""
    out = pd.DataFrame({
        "estado": df.estado, "municipio": df.municipio.fillna(""), "localidad": df.localidad,
        "latitud": df.latitud.astype("float32"), "longitud": df.longitud.astype("float32"),
        "altitud": df.altitud.astype("float32"),
        "anio": df.anio.astype("Int16"), "mes": df.mes.astype("Int8"),
        "especie": df.especie, "nombre_comun": df.nombre_comun, "familia": df.familia,
        "grupo": df.grupo, "endemica": df.endemica, "nom059": df.nom059, "anp": df.anp,
        "institucion": df.institucion, "registro_marino": df.registro_marino,
        "ok_mapa": df.ok_mapa, "ok_especie": df.ok_especie, "ok_familia": df.ok_familia,
        "ok_temporal": df.ok_temporal,
    })
    for c in ["estado", "municipio", "localidad", "especie", "nombre_comun", "familia",
              "grupo", "nom059", "anp", "institucion"]:
        out[c] = out[c].astype("category")
    return out.reset_index(drop=True)


def run(source: str | None = None) -> pd.DataFrame:
    workdir = Path(tempfile.mkdtemp(prefix="snib_"))
    try:
        df = read_sqlite(locate_sqlite(source, workdir))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    df["especie_original"] = df.especie
    df = base_cleaning(df)
    df = rules_for_map(df)
    df = rules_for_taxonomy(df)
    df = rules_for_time(df)
    df = rules_for_risk_and_detail(df)
    out = build_output(df)

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.to_parquet(config.PROCESSED_PATH, index=False, compression="zstd")
    LOG.add("Final", "Registros guardados en el parquet", len(out), 0,
            f"{out[out.ok_especie].especie.nunique()} especies")
    LOG.save(config.CLEANING_LOG_PATH)
    mb = config.PROCESSED_PATH.stat().st_size / 1e6
    print(f"\nListo -> {config.PROCESSED_PATH} ({mb:.1f} MB) y bitácora en {config.CLEANING_LOG_PATH}")
    return out


def main_from_app() -> None:
    """Fallback usado por data_loader.py si falta el parquet y hay archivos en data/raw."""
    run(None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", help="Ruta al .zip o .sqlite del SNIB")
    run(parser.parse_args().source)


if __name__ == "__main__":
    main()
