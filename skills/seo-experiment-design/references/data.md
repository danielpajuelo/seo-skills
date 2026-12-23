# Preparar clics diarios de Search Console

## Qué entra en el análisis

El análisis requiere una tabla de fechas, códigos de página y clics. El usuario prepara la tabla localmente. La skill no necesita acceso a la cuenta de Google. Antes de trabajar con un histórico real, ejecuta la demostración sintética para comprobar la instalación.

1. Elige páginas independientes de una misma plantilla. Mantén constantes la propiedad, el tipo de búsqueda web, el mercado, el idioma y el conjunto de dispositivos. Documenta cambios simultáneos e interferencias.
2. Usa la combinación de fecha y página en el mismo informe. Dos totales separados no permiten recuperar esa combinación. Evita la dimensión de consulta. Si la fuente es la exportación masiva, incluye los clics atribuidos a consultas anonimizadas y agrega las dimensiones restantes por día y página.
3. Comprueba los días definitivos, la paginación y los límites de la fuente. Contrasta las fechas con el informe de propiedad. Las cifras agregadas por página y por propiedad pueden diferir. El motor desconoce si hubo truncamiento o cambios de filtros. Con calidad incierta, presenta solo un diagnóstico exploratorio.
4. Sustituye cada página por un código arbitrario estable antes de observar los resultados. El orden de los códigos decide los empates. Conserva la correspondencia por separado. Excluye del CSV enlaces, términos de búsqueda y datos de personas.
5. Comprueba los duplicados. Un cero indica una observación confirmada sin clics. Si una observación es desconocida, omite esa fila. No completes los huecos con ceros.

## Formato del CSV

Texto UTF-8 sin BOM, separado por comas. Usa la cabecera exacta `date,unit,clicks`. Ejemplo ficticio de una fila válida: `2024-01-01,paginaA,12`.

| Columna | Valores admitidos |
|---|---|
| date | Fecha AAAA-MM-DD en el calendario de la fuente |
| unit | De 1 a 64 letras ASCII, números, guiones o guiones bajos |
| clicks | Entero no negativo de hasta nueve dígitos |

Prepara 168 días consecutivos, u 84 para una exploración. El límite por línea es de 256 caracteres, con un máximo total de 128 × 1024 × 1024 caracteres. Se admiten hasta 50 000 unidades y se simulan hasta 1 000 pares por bloque.

[Documentación de Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)
