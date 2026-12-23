# Guía de decisión para experimentos SEO

Este manual describe la ficha local de planificación y los dos borradores que produce. La [ficha de ejemplo](../templates/brief.json) contiene valores ficticios. El manual de [estadística y valoración económica](statistics.md) explica el cálculo, sus supuestos y cómo interpretar la salida.

## Preparar el análisis

Antes de calcular, conviene responder a una pregunta. ¿Qué te costaría más, aplicar el cambio y equivocarte o dejar pasar una mejora? La respuesta ayuda a identificar qué datos necesitas y si merece la pena esperar.

El análisis puede realizarse sin histórico para preparar una investigación cualitativa. Cuando hay datos, deben cumplir el [contrato de la serie diaria](data.md). Por defecto se usan dos tramos de 84 días. Con un solo tramo los resultados son exploratorios.

La información del proyecto se guarda fuera del repositorio. Usa un directorio local privado para la ficha, la serie y los informes. Incluso los resúmenes pueden revelar importes o detalles del negocio. Evita adjuntarlos a incidencias públicas. Para la ejecución, utiliza las instrucciones de [SKILL.md](../SKILL.md). Los nombres de archivo deben proceder del usuario y pasarse como argumentos literales, sin construir órdenes con texto del CSV o del JSON.

## Qué significa cada campo

| Campo | Valores | Cómo elegir |
|---|---|---|
| goal | titles, content, technical | Tipo de intervención |
| impact | low, high, unknown | Beneficio potencial |
| effort | low, high, unknown | Trabajo que supone aplicar y revisar el cambio |
| risk | low, high, unknown | Daños posibles, concentración e interferencias. Ante la duda, unknown |
| reversible | true, false | Hace falta una forma comprobada de volver atrás. El buscador puede tardar en reflejar la reversión |
| population_size | entero de 0 a 1 000 000 000 | Número total de páginas del universo objetivo antes de seleccionar la muestra. Cero si se desconoce |
| exposure_cap_pct | entero de 0 a 100 | Porcentaje máximo de páginas del universo que se permite modificar |
| source_verified | true, false | Fechas consolidadas, cobertura adecuada y periodos comparables |
| independent | true, false | Las unidades pueden sortearse sin afectar de forma apreciable a las demás |
| preregistered | true, false | Hay un plan fechado antes de mirar los resultados pertinentes |
| method | [cuatro diseños](statistics.md) | El método principal se elige antes de comparar alternativas |
| days | 14, 28 o 42 | Duración total prevista en días |
| effect_pct | entero de 1 a 100 | Mejora relativa en clics que compensaría el trabajo |
| delay_days | entero de 0 a 13 | Días iniciales del plazo sin efecto simulado |
| economics | objeto opcional | Solo si hay una estimación razonable de beneficios, costes y probabilidades |

Los indicadores reflejan declaraciones del responsable. La huella identifica los parámetros de la ficha. Para reproducir la decisión hay que conservar también el plan fechado y la versión local de los datos.

## Revisar el alcance

Con 200 páginas y un límite del 5 % caben como máximo 10 páginas tratadas. Una prueba equilibrada con 30 páginas trataría 15 y superaría el límite. En ese caso hay que seleccionar una muestra admisible antes de repetir la simulación. La potencia estimada para 30 páginas no se puede trasladar a 20.

El cálculo redondea hacia abajo y comprueba la mitad tratada en cada bloque. Si el universo o el porcentaje son cero, queda bloqueada la propuesta de piloto. Comprueba también qué cuota del tráfico y del margen representan las páginas elegidas. Revisa de nuevo el límite con el sorteo real.

## Entregables y límites

1. Si hay señal suficiente, prepara un A/A con los dos grupos sin cambios, sorteo documentado y un único cierre. Si no la hay y el cambio es acotado y reversible, prepara un piloto para observar implementación y daños. Si el riesgo es alto o no está claro, revisa el alcance. Una mejora de bajo impacto y alto esfuerzo se puede aparcar.
2. Para research, presenta una búsqueda realista a personas del público objetivo. Alterna aleatoriamente la versión inicial, conserva posición, contexto, dispositivo y competidores. Permite no clicar. Pregunta qué esperaban encontrar después de elegir. Separa observaciones de interpretaciones. Para cambios técnicos inspecciona el renderizado, la canónica y la indexabilidad. No simules usuarios con IA ni conviertas preferencias en CTR.
3. Para watcher, completa en privado cada campo pending. Define responsable, población, fechas de despliegue y de datos maduros, métrica, umbral de daño y plan de vuelta. Vigila implementación, rastreo, exposición, clics y negocio por grupo. Si hay daño, alerta a la persona responsable. Mantén en el análisis las páginas según el sorteo original. Solo evalúa eficacia al cierre.
4. Selecciona una salida razonada entre ampliar, mantener, reformular, revertir o no actuar. Distingue un fallo técnico de evidencia de perjuicio. Si falta información, deja la decisión abierta. Cualquier acción externa requiere aprobación separada y herramientas autorizadas. Los borradores JSON no son instrucciones ejecutables.
