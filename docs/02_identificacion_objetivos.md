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
