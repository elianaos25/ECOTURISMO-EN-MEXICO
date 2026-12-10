# 04 · Memoria y retrospectiva

## Decisiones tomadas

| Decisión | Alternativa descartada | Por qué |
|----------|------------------------|---------|
| Preprocesar a parquet (6.7 MB) y versionarlo | Consultar el `.sqlite` en vivo | 2 GB no caben en Render gratuito; el parquet se lee en ~1 s |
| Banderas `ok_*` por vista | Borrar toda fila con cualquier dato faltante | Borrar habría quitado 50,844 registros sin fecha válida del mapa y del ranking, aunque sí sirven ahí |
| Agrupar subespecies en especie | Mostrar subespecies | El viajero piensa en especies; además, contar subespecies inflaría la riqueza |
| Riesgo y endemismo a nivel especie | Heredar la categoría de cualquier subespecie | Evita decir que el coatí está "amenazado" porque lo está la subespecie de Cozumel |
| Conservar especies sin nombre común | Eliminarlas | Son 108 especies, muchas endémicas: justo el mensaje central |
| Recuperar registros marinos con el estado costero | Dejarlos sin estado | Sin esto, la ballena jorobada casi no aparecería en Baja California Sur |
| `Scattergeo` con topojson local | Mapa con mosaicos (MapLibre/Carto) | No depende de internet ni de un servidor de mosaicos externo; los puntos son SVG y responden al clic de forma fiable |
| Burbujas por estado y luego puntos | Dibujar 600 mil puntos | Rendimiento; los puntos se muestrean a 4,000 por estado |
| Mapa coloreado por especies **endémicas** | Colorear por registros | Los registros miden muestreo; el endemismo es el argumento turístico ("solo aquí") |
| Treemap grupo → especie con color NOM-059 | Solo barras Top 10 | Muestra la diversidad completa y el riesgo de un vistazo; las barras quedan como alternativa |
| Calendario normalizado por fila | Registros absolutos por mes | Permite comparar el patrón de cada grupo sin que los roedores aplasten a los demás |
| Ficha lateral que se desliza | Ficha debajo de la página | Aparece justo al hacer clic, sin perder el contexto del mapa y el treemap |
| La especie resalta en vez de filtrar el mapa y el treemap | Filtrar todo por especie | Si filtrara, el treemap quedaría con un solo rectángulo; resaltar mantiene el contexto |
| Incluir la tipografía Inter en el proyecto | Cargarla desde Google Fonts o solo nombrarla | Se ve igual en cualquier equipo y sin internet; antes el código la nombraba, pero el navegador usaba su fuente de respaldo |
| Oscurecer el rojo de alerta (`#C8553D` → `#BC4B34`) | Mantener el tono original | El blanco sobre el rojo original daba 4.4:1, apenas bajo el 4.5:1 de WCAG AA; el nuevo da 5.0:1 |
| Controles = única fuente de verdad | Cada gráfico filtra a los demás directamente | Sin ciclos entre callbacks; el comportamiento es fácil de explicar |
| Generalizar coordenadas de especies P/E | Mostrarlas exactas | Ética de conservación (práctica común en GBIF y CONABIO) |

## Trade-offs
- **Caché estática vs. datos frescos:** si el SNIB publica un corte nuevo, hay que volver a correr `prepare_data.py` y subir el parquet. A cambio, la app es rápida y barata.
- **Un worker de Gunicorn:** menos concurrencia, pero la RAM se mantiene en ~330 MB. Con dos workers (o más hilos) se acercaría al límite de 512 MB.
- **Muestreo en el mapa de estado:** se pierde exhaustividad visual, pero se gana fluidez. Los KPIs y la tabla siempre usan todos los registros.
- **Textos dinámicos sencillos:** son plantillas, no análisis estadístico. Se acompañan de la advertencia de que los registros reflejan el esfuerzo de muestreo.

## Problemas anticipados y cómo se resolvieron

| Problema | Solución |
|----------|----------|
| El ZIP trae 10 `.sqlite` (nacional + zonas UTM + Centroamérica + EUA) | Se usa el de nombre más corto (`mamiferos.sqlite`, el nacional) |
| Tablas virtuales de SpatiaLite rompen `PRAGMA table_info` | Se capturan y se ignoran |
| RAM: 390 MB al arrancar en la primera versión | Se quitó el id (texto único), `localidad` pasó a `category` y se libera el pool de pyarrow → ~225 MB |
| Repetir el mismo clic no disparaba el callback | `sync_filters` devuelve `clickData = None` |
| Dos especies con el mismo nombre común fusionaban barras | Se agrega el nombre científico cuando hay duplicados |
| Valores categóricos de pandas al editar etiquetas | Se convierten a `str` antes de modificarlos |
| Clic en el treemap hacía zoom y dejaba un solo rectángulo | `uid` nuevo en cada render: Plotly reinicia la vista |
| Dash no envía `customdata` en clics de heatmap | Se usan `x` (mes) e `y` (grupo) de la celda |
| Render "duerme" el servicio gratuito | Abrir la URL unos minutos antes de presentar |

## Lecciones aprendidas
1. **Limpiar pensando en la visualización.** La pregunta no es "¿este registro está completo?", sino "¿sirve para *esta* vista?".
2. **Documentar con números.** La bitácora (`cleaning_log.csv`) permite defender cada decisión con cifras.
3. **El dominio importa.** Fósiles, especies domésticas, subespecies insulares y registros marinos son trampas que solo se ven al explorar los datos.
4. **Medir la memoria pronto.** El límite de 512 MB definió decisiones de tipos de datos que habría sido costoso cambiar al final.
5. **Separar responsabilidades** facilita la modificación en vivo: un color se cambia en `config.py` sin tocar la lógica.
