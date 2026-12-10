"""
config.py — Todo lo que se puede "tocar" sin entrar a la lógica.

Si en el examen te piden cambiar colores, textos, el Top N o rutas,
este es el primer (y casi siempre único) archivo a modificar.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. PALETA (THEME) — naturaleza mexicana: selva, bosque, tierra y arena
# ---------------------------------------------------------------------------
THEME = {
    # Fondos y texto
    "bg": "#F6F2E9",            # arena clara (fondo general)
    "card": "#FFFFFF",          # fondo de tarjetas
    "text": "#1F2A1F",          # casi negro verdoso (alto contraste)
    "muted": "#5E6B5C",         # texto secundario
    "grid": "#E4DDCD",          # líneas de cuadrícula

    # Colores de marca
    "primary": "#1F5C3A",       # verde selva (color principal)
    "secondary": "#7A9A3B",     # verde bosque claro
    "earth": "#9C6B3C",         # tierra / barro
    "accent": "#C8553D",        # acento terracota (selección / alerta)
    "highlight": "#E0A526",     # ámbar (resaltados suaves)

    # Escala continua para mapas (de arena a selva)
    "scale": ["#EFE6D2", "#C9D6A3", "#7A9A3B", "#2F7A4A", "#1F5C3A"],

    # Colores fijos por categoría NOM-059 (de menor a mayor gravedad)
    "nom059": {
        "Sin categoría": "#B9C2B3",
        "Pr": "#E0A526",
        "A": "#D9822B",
        "P": "#C8553D",
        "E": "#7B2D26",
    },

    # Secuencia categórica (grupos/órdenes en el mapa de puntos)
    "sequence": ["#1F5C3A", "#9C6B3C", "#E0A526", "#3E7CB1", "#C8553D",
                 "#7A9A3B", "#6D4C7D", "#2A9D8F", "#B08968", "#5E6B5C"],

    "font": "Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
}

# ---------------------------------------------------------------------------
# 2. CONSTANTES DEL PANEL
# ---------------------------------------------------------------------------
TOP_N = 10                  # especies que muestra el ranking de barras
TREEMAP_SPECIES_PER_GROUP = 12  # especies con nombre propio por grupo en el treemap; el resto -> "otras"
MAP_MAX_POINTS = 4000       # puntos máximos en el mapa al elegir un estado (rendimiento)
TABLE_MAX_ROWS = 500        # filas máximas que se envían a la tabla de detalle
TABLE_PAGE_SIZE = 10        # filas por página de la tabla
YEAR_MIN_SLIDER = 1900      # inicio del deslizador de años
MAP_LAT_RANGE = [14, 33]    # encuadre visual del mapa (latitud)
MAP_LON_RANGE = [-119, -86] # encuadre visual del mapa (longitud)

# Rangos válidos usados por la LIMPIEZA (scripts/prepare_data.py)
VALID_LAT = (14.0, 33.0)    # latitud aceptada para el mapa
VALID_LON = (-119.0, -86.0) # longitud aceptada para el mapa
VALID_YEAR_MIN = 1800       # años anteriores se consideran inválidos (vistas temporales)
TOP_N_OPTIONS = {"especie": "Especies", "familia": "Familias"}  # vista del ranking

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
         "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

NOM059_LABELS = {
    "Sin categoría": "Sin categoría de riesgo",
    "Pr": "Sujeta a protección especial (Pr)",
    "A": "Amenazada (A)",
    "P": "En peligro de extinción (P)",
    "E": "Probablemente extinta en el medio silvestre (E)",
}
NOM059_ORDER = ["Sin categoría", "Pr", "A", "P", "E"]

# Columnas de la tabla de detalle: {columna_del_dataframe: encabezado visible}
# Para agregar una columna: añade aquí la pareja (debe existir en el parquet).
TABLE_COLUMNS = {
    "nombre_comun": "Nombre común",
    "especie": "Especie",
    "familia": "Familia",
    "estado": "Estado",
    "municipio": "Municipio",
    "localidad": "Localidad",
    "fecha": "Fecha (año-mes)",
    "coordenadas": "Lat, Lon",
    "altitud": "Altitud (m)",
    "anp": "Área natural protegida",
    "institucion": "Institución",
    "nom059": "NOM-059",
}

# ---------------------------------------------------------------------------
# 3. RUTAS
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PROCESSED_PATH = DATA_DIR / "processed_mammals.parquet"
CLEANING_LOG_PATH = DATA_DIR / "cleaning_log.csv"   # bitácora de la limpieza
RAW_DIR = DATA_DIR / "raw"
SOURCE_URL = "http://www.snib.mx/ejemplares/mamiferos.20260301.sqlite.zip"

# ---------------------------------------------------------------------------
# 4. TEXTOS NARRATIVOS (storytelling)
# ---------------------------------------------------------------------------
TEXTS = {
    "title": "Mamíferos de México: guía de datos para ecoturismo responsable",
    "subtitle": ("Dónde, cuándo y qué mamíferos se han registrado en México, "
                 "a partir de más de medio millón de ejemplares del SNIB-CONABIO."),
    "hook": ("México es uno de los países con más especies de mamíferos del mundo, "
             "y casi un tercio de las que aparecen aquí no existen en ningún otro lugar. "
             "Elige un estado en el mapa para planear tu viaje: verás qué especies se "
             "registran ahí, cuándo y cuáles necesitan más cuidado."),
    "s1": "1 · Panorama",
    "s2": "2 · ¿A dónde ir y qué vive ahí?",
    "s2_help": ("1) Elige un estado en el mapa: el color indica cuántas especies endémicas tiene. "
                "2) En el treemap, cada rectángulo es una especie (tamaño = registros, color = "
                "riesgo, ★ = endémica). Haz clic en una para abrir su ficha."),
    "s3": "3 · ¿Cuándo ir? Calendario de avistamiento",
    "s3_help": ("Cada fila es un grupo de mamíferos y cada celda el % de sus registros en ese mes: "
                "las celdas oscuras son su mejor temporada. Haz clic en una celda para filtrar. "
                "Ojo: también refleja cuándo se hicieron los muestreos."),
    "ficha_empty": "Haz clic en una especie del treemap, del mapa o de las barras para ver su ficha.",
    "s4": "4 · Observa sin dañar",
    "detail": "Detalle de ejemplares de la selección",
    "source": ("Fuente: Sistema Nacional de Información sobre Biodiversidad (SNIB), "
               "CONABIO, corte 2026-03-01. Ejemplares de mamíferos con coordenadas "
               "geográficamente validadas. Las coordenadas de especies en peligro (P) o "
               "probablemente extintas (E) se generalizaron a ~10 km."),
    "sample_warning": ("⚠ Mostrando DATOS DE MUESTRA sintéticos: no se encontró "
                       "data/processed_mammals.parquet. Ejecuta scripts/prepare_data.py."),
}

# Consejo de observación por grupo (se muestra en la ficha de cada especie)
GROUP_TIPS = {
    "Murciélagos": "Activos al anochecer: busca recorridos guiados a cuevas con luz roja, sin entrar a refugios de cría.",
    "Ballenas y delfines": "Solo con embarcaciones autorizadas; respeta las distancias de la NOM-131-SEMARNAT.",
    "Monos": "Se escuchan al amanecer; no los alimentes ni imites sus llamados.",
    "Carnívoros": "Son esquivos: las cámaras trampa y los rastros (huellas, excretas) son la mejor forma de 'verlos'.",
    "Roedores": "Casi todos son nocturnos: los recorridos nocturnos guiados son la mejor opción.",
    "Venados y pecaríes": "Más activos al amanecer y al atardecer cerca de cuerpos de agua.",
    "Manatíes": "Observa desde embarcaciones sin motor y nunca intentes tocarlos.",
    "Tapires": "Frecuentan aguajes y ríos en la selva; recorridos con guías comunitarios.",
}
GROUP_TIP_DEFAULT = "Observa en silencio, a distancia y acompañado de guías locales."

# Recomendaciones fijas del cierre (las dinámicas se generan en app.py)
TIPS = [
    "Contrata guías locales certificados y operadores con buenas prácticas de avistamiento.",
    "Mantén distancia: no persigas, alimentes ni toques a la fauna silvestre.",
    "En avistamiento de ballenas respeta las distancias y tiempos de la NOM-131-SEMARNAT.",
    "Murciélagos y roedores son nocturnos: prefiere recorridos guiados con luz roja y sin flash.",
    "Quédate en senderos marcados y paga las cuotas de conservación de las ANP.",
]
