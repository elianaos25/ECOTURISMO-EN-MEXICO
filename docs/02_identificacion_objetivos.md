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

| Acto | Pregunta del viajero | Componentes | Mensaje |
|------|----------------------|-------------|---------|
| 1 · Gancho / Panorama | ¿Vale la pena? | Texto de gancho + 5 KPIs | Riqueza, endemismo y riesgo del país |
| 2 · Exploración geográfica y de especies | ¿A dónde voy y qué hay? | Mapa + ranking (especies o familias) + insight | Oaxaca (292), Chiapas (287) y Veracruz (260) concentran la mayor riqueza |
| 3 · Estacionalidad y decisión de viaje | ¿Cuándo voy? | Gráfico mensual + riesgo NOM-059 + insight | Ventanas de registro, con la advertencia de que reflejan muestreo |
| 4 · Cierre / llamado a la acción | ¿Cómo lo hago bien? | Especies sensibles y ANP sugeridas para la selección + buenas prácticas | Visitar ANP con guías locales, sin cebos ni flash y sin compartir ubicaciones |

**Hilo conductor:** el endemismo ("lo que solo puedes ver aquí"). Se resalta en verde en el ranking y aparece en los KPIs. El riesgo funciona como tensión y las ANP como resolución práctica.

## Plan de desarrollo

| Fase | Entregable | Resultado |
|------|------------|-----------|
| 1. Exploración | Perfilado del `.sqlite` (99 columnas, 1,000,085 registros) | Se detectaron las trampas: otros países, estados con nombres largos, mar sin estado, subespecies, nombres comunes vacíos o con lenguas indígenas, ANP "cercanas" y fósiles |
| 2. ETL | `scripts/prepare_data.py` + bitácora | Parquet de 6.7 MB, 610,081 registros |
| 3. Figuras | `figures.py` (funciones puras) | 4 figuras con `customdata` para los clics |
| 4. App | `app.py` + `data_loader.py` | Layout narrativo + 7 callbacks |
| 5. Pruebas | Callbacks en los 32 estados, clics en navegador, medición de RAM | Sin errores; ~330 MB |
| 6. Despliegue | `requirements.txt`, `Procfile`, `render.yaml` | Render plan gratuito |
| 7. Documentación | `docs/` + `README.md` | Guion de 5 minutos y chuleta de cambios |
