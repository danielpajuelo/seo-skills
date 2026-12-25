# Datos y criterios de lectura

Cada subdirectorio inmediato de la carpeta de datos contiene una ficha experiment.json y dos CSV UTF-8. Esta ficha mínima permite vigilar dos grupos sin inferencia.

```json
{
  "name": "Titles de categorías",
  "mode": "groups",
  "baseline": "2026-03-01",
  "launch": "2026-04-01",
  "start": "2026-04-08",
  "end": "2026-05-05",
  "as_of": "2026-04-18",
  "final_through": "2026-04-15",
  "fields": ["title"],
  "target": 5,
  "thresholds": {"Rastreo pendiente": 3},
  "events": [["2026-04-10", "Se revisa la plantilla"]]
}
```

- El periodo previo va de baseline hasta la víspera de launch. Si falta launch se usa start. Se excluye la espera hasta start. Se mide hasta el menor de end y final_through, ambos incluidos. as_of es el día del corte. Todas las fechas usan el mismo calendario que la fuente. Usa periodos comparables, preferiblemente semanas enteras.
- pages.csv lleva las columnas `page,group,pair,title_before,title_expected,title_current,last_crawl,checked_on`. Cada página aparece una sola vez. Conserva las URL exactas. Usa treatment y control para groups o paired. En paired identifica cada pareja con el mismo pair en sus dos filas. En pilot (cambio sin control) e history (corte arbitrario) usa observed. Bastan page y group para una serie descriptiva.
- Repite los sufijos _before, _expected y _current para los campos vigilados de title, h1, description, canonical e indexable. El control debe conservar su valor original. Indica en checked_on la fecha real de la captura entre el despliegue y el cierre. Registra el rastreo observado, nunca una fecha posterior al corte. Una captura HTML por sí sola no acredita exposición en Google.
- daily.csv contiene `date,page,clicks,impressions`. Impresiones opcionales. Una fila por página y día. Usa la misma propiedad, tipo de búsqueda y filtros en ambos periodos. Consulta datos definitivos, pagina por día y comprueba límites y cobertura. Una fila ausente queda sin dato incluso si la API omitió páginas sin clics. El CTR agregado divide clics entre impresiones. Los totales parciales solo incluyen filas recibidas. En la gráfica se muestran como puntos aislados. Cobertura mide filas recibidas sobre esperadas.
- thresholds admite Control alterado, Cambio inesperado, Rastreo pendiente, Faltan datos y Sin verificar. Cada regla empieza en una URL salvo configuración expresa. Los controles del navegador solo afectan a la vista. La regla de daño es texto de revisión humana. Las fuentes y capturas las prepara el agente. El HTML es autónomo y no consulta Internet.
- El importador admite un bloque seo-experiment-watcher/1 de clics o el documento que lo contiene en watcher. Crea un draft sin activarlo. Conserva watcher al completar la ficha. Revisa cada pendiente, el hash del plan original, la asignación, el límite de exposición y la espera. Un máximo de cero páginas impide inferencia. Solo registra plan_checked tras verificarlo. No cambies el método para conseguir un resultado.

## Qué permite concluir

Hasta el cierre muestra seguimiento descriptivo. Para estimar el efecto exige paired, method igual a paired_did, datos íntegros, cambios y rastreos comprobados, owner, rollback, harm_thresholds y frozen_on anterior al despliegue. Registra harm_reviewed_through con la fecha final solo tras revisar el daño. Los indicadores approved, randomized, verified, independent, fixed_end y aa_checked requieren evidencia de aprobación, aleatorización dentro de pareja, fuentes y exposición verificadas, independencia entre parejas, fin prefijado y prueba A/A satisfactoria. Son declaraciones del responsable. La herramienta no certifica el protocolo ni detecta por sí sola interferencia, estacionalidad diferencial o cambios concurrentes.

Para cada pareja resta al cambio de clics medios diarios del tratamiento el cambio del control. Suma las diferencias y multiplica por los días medidos para estimar clics adicionales. El porcentaje divide esa suma diaria por los clics medios diarios previos del tratamiento. No equivale al crecimiento frente al tráfico contrafactual. El intervalo normal aproximado del 95 % usa la desviación muestral entre parejas y considera fija la base. Exige 30 parejas, dispersión y referencia positiva. Ese mínimo operativo no garantiza potencia ni normalidad. Revisa valores extremos y dependencia antes de ampliar. Cada intervalo es individual, sin ajuste por comparaciones múltiples. No selecciones ganadores entre pruebas simultáneas. Si el intervalo incluye cero, el signo queda sin resolver.
