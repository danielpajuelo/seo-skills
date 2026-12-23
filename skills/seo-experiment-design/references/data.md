# Contrato de la serie diaria

El motor procesa únicamente las filas entregadas por entrada estándar. No abre ficheros ni necesita permisos sobre cuentas. Prepara la serie localmente, en una carpeta separada del repositorio. Usa identificadores ficticios estables para que las páginas originales no aparezcan en el flujo.

## Formato

Una fila por día y unidad, en UTF-8 sin BOM, con esta cabecera exacta. Ejemplo de dos filas:

```csv
date,unit,clicks
2024-01-01,p001,12
2024-01-01,p002,0
```

| Campo | Condición |
|---|---|
| date | AAAA-MM-DD en el calendario de la fuente |
| unit | Entre 1 y 64 letras ASCII, números, guiones o guiones bajos |
| clicks | Entero no negativo de hasta nueve dígitos |

Usa 168 días consecutivos, o 84 para una exploración. Máximo de 256 caracteres por línea, 134 217 728 caracteres en total y 50000 unidades. El motor calcula hasta 1000 pares por bloque. Asigna los identificadores antes de observar los resultados. El orden alfabético decide los empates.

## Comprobaciones previas

- Una ausencia no equivale a cero. Omite las observaciones desconocidas. Usa cero solo si está confirmado. Revisa los duplicados y los días vacíos.
- Selecciona páginas comparables de una propiedad con el mismo mecanismo de respuesta. Mantén constantes tipo de búsqueda, idioma, mercado y dispositivos. Comprueba cambios concurrentes e interferencias.
- En Search Console se necesitan fecha y página en la misma tabla. Dos informes marginales separados no sirven. Revisa paginación, límites y madurez. Para totales por página evita desglosar por consulta. En la exportación masiva conserva las consultas anonimizadas y agrega las demás dimensiones antes de construir la serie.
- Contrasta la cobertura con los días del informe de propiedad. Las agregaciones pueden diferir. El motor desconoce si la fuente truncó filas o cambió de filtros. Si la calidad no puede verificarse, considera el resultado exploratorio.

[Referencia de Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)
