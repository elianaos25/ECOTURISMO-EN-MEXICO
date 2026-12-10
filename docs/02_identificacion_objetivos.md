# 02 · Identificación de objetivos

## Escenario hipotético
Una red de **operadores de ecoturismo comunitario** quiere publicar una guía en línea para sus clientes. La guía debe responder tres preguntas: a qué estado ir, qué mamíferos se han registrado ahí y en qué meses conviene planear la visita, sin presionar a las especies más vulnerables.

## Público objetivo
- **Viajeros nacionales e internacionales** interesados en el ecoturismo y la observación de fauna. No son especialistas, así que necesitan nombres comunes, mensajes claros y pocas cifras a la vez.
- **Operadores turísticos locales** que planean rutas y temporadas. Les interesa ver el detalle (localidad, ANP, fechas) y el riesgo de cada especie.

## Objetivo de comunicación
> Mostrar **dónde, cuándo y qué** mamíferos se registran en México para planear experiencias de ecoturismo informadas y respetuosas con el entorno.

Mensaje central para el público: *"México tiene 673 especies de mamíferos registradas; 198 solo existen aquí y 189 están en la NOM-059. Elige un destino, conoce lo que vive ahí y visítalo sin dañarlo."*

## Estructura narrativa (storytelling)
La narrativa tiene forma de **copa de martini**: una introducción guiada y breve, y después exploración libre.

Flujo de interacción: **mapa (eliges un estado) → se actualizan las tarjetas, el treemap (o las barras) y el calendario → clic en una especie → aparece su ficha.**

| Acto | Pregunta del viajero | Componentes | Mensaje |
|------|----------------------|-------------|---------|
| 1 · Gancho / Panorama | ¿Vale la pena? | Texto de gancho + 5 tarjetas | Riqueza, endemismo y riesgo del país |
| 2 · Exploración geográfica | ¿A dónde voy? | **Mapa de endemismo**: el número de cada burbuja = especies que solo existen en México | Jalisco y Oaxaca (75 endémicas cada uno) y Michoacán (64) son los destinos con más fauna única |
| 2 · Exploración de especies | ¿Qué vive ahí? | **Treemap** grupo → especie con color de riesgo y ★ endémica (o barras Top N) | La diversidad "invisible" (roedores, murciélagos) domina; lo rojo es lo frágil |
| 2 · Protagonista | ¿Quién es? | **Ficha lateral** + **reloj de temporada** | Cada especie es un personaje: dónde verla, cuándo y cómo observarla |
| 3 · Estacionalidad | ¿Cuándo voy? | **Calendario de avistamiento** (heatmap grupo × mes, % por fila) | Las ballenas concentran ~46% de sus registros en febrero y marzo; otros grupos son más parejos |
| 4 · Cierre / llamado a la acción | ¿Cómo lo hago bien? | Especies sensibles y ANP sugeridas + buenas prácticas | Visitar ANP con guías locales, sin cebos ni flash y sin compartir ubicaciones |

**Hilo conductor:** el endemismo ("lo que solo puedes ver aquí"). Colorea el mapa, se marca con ★ en el treemap, aparece en las tarjetas y abre la ficha. El riesgo funciona como tensión y las ANP como resolución práctica.

## Decisiones de diseño según el público y el objetivo
El público son viajeros no especialistas y operadores turísticos; el objetivo es **planear una visita respetuosa**. Cada elemento de diseño se eligió para ese contexto.

### Paleta de color (`config.THEME`)
| Color | Uso | Por qué |
|-------|-----|---------|
| Verde selva `#1F5C3A` / verde bosque `#7A9A3B` | Marca, títulos, endemismo, escala del mapa y del calendario | Asociación directa con naturaleza y conservación; el verde marca lo "valioso" (lo endémico) |
| Tierra `#9C6B3C` y arena `#F6F2E9` | Fondo y elementos secundarios | Tono cálido de guía de viaje en lugar del blanco frío de un reporte técnico; evoca suelos y desiertos de México |
| Terracota `#BC4B34` | **Reservado** para riesgo y selección | Un solo color de alerta: si algo está en rojo, es frágil o es lo que elegiste. No se usa como decoración |
| Escala NOM-059: gris → ámbar → naranja → rojo → rojo oscuro | Treemap, ficha y tabla | Gravedad creciente tipo semáforo, intuitiva sin leer la leyenda; "sin categoría" en gris para que lo frágil resalte |
| Escala secuencial arena → selva | Mapa y calendario | Un solo tono: más oscuro = más. Se lee sin explicación |

**Accesibilidad:** el texto principal sobre el fondo arena tiene un contraste de 13.3:1, y el blanco sobre verde selva 7.9:1 (WCAG AA exige 4.5:1). El riesgo nunca depende solo del color: la ficha y la tabla muestran la categoría escrita, y las endémicas llevan el símbolo ★.

### Tipografía
**Inter** (incluida en `assets/fonts`, licencia libre OFL) es una tipografía diseñada para pantallas. Tiene números muy legibles (clave en las tarjetas y el calendario) y funciona en tamaños pequeños. La jerarquía es simple: título en verde a 2rem, secciones numeradas **1 · 2 · 3 · 4** que marcan los actos de la narrativa y etiquetas en mayúsculas pequeñas para los controles.

### Lenguaje
- **Nombre común primero** y nombre científico en cursiva como dato secundario.
- Los títulos de sección son **preguntas del viajero** ("¿A dónde ir y qué vive ahí?", "¿Cuándo ir?"), no nombres de gráficos.
- Los textos de hallazgo cambian con la selección y dicen la conclusión ("Más endémicas: Jalisco (75)…"). Además, se advierte que los registros reflejan el esfuerzo de muestreo.

### Elección de gráficos
| Gráfico | Pregunta que responde | Por qué este tipo |
|---------|----------------------|-------------------|
| Tarjetas (KPI) | ¿Vale la pena? | Cifras de gancho que se leen en un segundo |
| Mapa de burbujas por endemismo | ¿A dónde voy? | El viajero piensa en lugares; colorear por endémicas (no por registros) convierte el mapa en argumento turístico |
| Treemap grupo → especie | ¿Qué vive ahí? | Muestra la parte y el todo de cientos de especies a la vez e invita a explorar; las barras quedan como alternativa para comparar con precisión |
| Calendario (heatmap grupo × mes) | ¿Cuándo voy? | Formato de calendario familiar para planear un viaje; normalizado por fila para comparar patrones |
| Reloj de temporada (polar) | ¿En qué mes ver *esta* especie? | El año es cíclico: la forma circular lo comunica mejor que una línea, y el pico salta a la vista |
| Ficha lateral | ¿Quién es esta especie y cómo la observo? | Convierte la especie en el protagonista de la historia, sin perder el contexto del mapa |
| Tabla de detalle | (operadores) ¿Dónde y cuándo exactamente? | Precisión para quien planea rutas |

Se evitaron a propósito los gráficos de pastel (muchas categorías), los efectos 3D y la saturación de colores categóricos. Solo el mapa de puntos por grupo usa una secuencia categórica.

### Dos públicos, dos profundidades
- **Viajero:** mapa → treemap → ficha → consejos. Recorrido visual, sin necesidad de filtros.
- **Operador:** barra de filtros (grupo, familia, mes, riesgo, años) → tabla de detalle con localidad, fecha, altitud e institución.

## Plan de desarrollo

| Fase | Entregable | Resultado |
|------|------------|-----------|
| 1. Exploración | Perfilado del `.sqlite` (99 columnas, 1,000,085 registros) | Se detectaron las trampas: otros países, estados con nombres largos, mar sin estado, subespecies, nombres comunes vacíos o con lenguas indígenas, ANP "cercanas" y fósiles |
| 2. ETL | `scripts/prepare_data.py` + bitácora | Parquet de 6.7 MB, 610,081 registros |
| 3. Figuras | `figures.py` (funciones puras) | Mapa, treemap, barras, calendario y reloj, con `customdata` para los clics |
| 4. App | `app.py` + `data_loader.py` | Layout narrativo, ficha lateral y 8 callbacks |
| 5. Pruebas | Callbacks en los 32 estados, clics en navegador, medición de RAM | Sin errores; ~330 MB |
| 6. Despliegue | `requirements.txt`, `Procfile`, `render.yaml` | Render plan gratuito |
| 7. Documentación | `docs/` + `README.md` | Guion de 5 minutos y chuleta de cambios |
