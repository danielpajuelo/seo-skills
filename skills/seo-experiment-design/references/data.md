# Datos de entrada

CSV UTF-8 separado por comas. Máximo de 256 caracteres por línea y 134 217 728 caracteres en total. Cabecera exacta y una fila por fecha y unidad. Los dos registros siguientes solo ilustran el formato.

```csv
date,unit,clicks
2024-01-01,p001,12
2024-01-01,p002,0
```

- Usa fechas locales de la fuente en formato AAAA-MM-DD. Selecciona exactamente 168 días consecutivos, o 84 para una sola exploración. El primer día empieza el periodo previo. Un día sin ninguna fila bloquea las ventanas que lo contienen.
- Convierte la URL a un ID opaco, único y estable de 1 a 64 caracteres ASCII alfanuméricos, guiones o guiones bajos. Mantén el mapa privado. Asigna IDs antes de mirar los resultados posteriores. Cambiar los IDs puede cambiar los desempates.
- Clics enteros no negativos de hasta nueve dígitos. Cero requiere una observación que lo respalde. Omite la fila si es desconocida. No rellenes huecos. No aceptes duplicados. Límite de entrada de 50000 unidades y de cómputo de 1000 pares por bloque.
- Usa una propiedad, tipo de búsqueda web, zona horaria, idioma, mercado y filtros consistentes. Elige una familia de páginas con el mismo mecanismo de respuesta. Una URL debe quedar en un solo grupo. Excluye cambios simultáneos de acuerdo con reglas previas. No mezcles series de sitios distintos.
- Para Search Console, solicita fecha y página conjuntamente. Las pestañas independientes del informe no reconstruyen el cruce. Trabaja con días finales, revisa paginación, límites y cambios de cobertura. Evita la dimensión consulta para totales de página. En exportación masiva conserva las consultas anonimizadas y agrega las dimensiones no usadas antes de generar el CSV.
- Contrasta disponibilidad diaria con el total de la propiedad. Las agregaciones por página y por propiedad pueden diferir. El script no puede detectar truncamiento silencioso, duplicados agregados previamente, migraciones, cambios de filtros o interferencia. Si no puedes revisar el origen, limita la interpretación a exploratoria.

[Documentación de Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)

Nunca uses una muestra elegida por su rendimiento posterior. Guarda el histórico, el registro de versiones y los informes fuera del repositorio. Incluso el JSON agregado puede revelar información comercial.
