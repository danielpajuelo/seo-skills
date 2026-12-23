# Preparar clics diarios de Search Console

## Qué entra en el análisis

Busca una conexión de lectura autorizada para la propiedad elegida. Si falta, guía al usuario al flujo oficial de autorización de su conector con permiso de solo lectura y deja que él elija la cuenta. Nunca pidas claves. Si prefiere un archivo, pide una exportación existente con fecha y página juntas. Si solo tiene informes separados, ayúdale a obtener el desglose con [Search Analytics](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) mediante una integración autorizada. Si no hay acceso ni archivo válido, explica el bloqueo.

Antes de hacer consultas, confirma dónde se almacenan las respuestas. Usa únicamente una integración que guarde las filas en local y devuelva al agente un resumen agregado sin URL ni consultas. Si la herramienta muestra las filas en la conversación, descarta esa vía y guía al usuario para que prepare un CSV en su equipo. Comprueba también que los mensajes de error, los registros y las vistas previas no incluyan filas.

Con un cliente local ya autorizado, usa scripts/search_console.py, función collect(query, start, blocks, output, filters). query recibe el cuerpo de la petición y devuelve el diccionario de respuesta para una propiedad fija. start es una fecha de Python, blocks vale 1 o 2, output es un flujo de texto UTF-8 nuevo y filters contiene los filtros acordados de la API. Escribe en un temporal privado, descarta el parcial ante errores y valida antes de usarlo. El adaptador no gestiona credenciales. Si el conector funciona por herramientas, aplica la misma consulta diaria con dimensiones date y page, tipo web, datos finales y paginación de 25 000 filas. Detente en el límite diario de 50 000 o ante cualquier indicio de truncamiento. No presupongas exhaustividad por debajo del límite.

1. Elige páginas independientes de una misma plantilla. Mantén constantes la propiedad, el tipo de búsqueda web, el mercado, el idioma y el conjunto de dispositivos. Documenta cambios simultáneos e interferencias.
2. Usa la combinación de fecha y página en el mismo informe. Dos totales separados no permiten recuperar esa combinación. Evita la dimensión de consulta. Si la fuente es la exportación masiva, incluye los clics atribuidos a consultas anonimizadas y agrega las dimensiones restantes por día y página.
3. Comprueba los días definitivos, la paginación y los límites de la fuente. Contrasta las fechas con el informe de propiedad. Las cifras agregadas por página y por propiedad pueden diferir. El motor desconoce si hubo truncamiento o cambios de filtros. Con calidad incierta, presenta solo un diagnóstico exploratorio.
4. Conserva las URL exactas sin abrirlas. El orden de página decide los empates. Contrasta el inventario previsto con las páginas recibidas para localizar las que nunca aparecen.
5. Comprueba los duplicados. Un cero indica una observación confirmada sin clics. Si una observación es desconocida, omite esa fila. No completes los huecos con ceros.

## Formato del CSV

Texto UTF-8 sin BOM, separado por comas. Usa la cabecera exacta `date,page,clicks`. También se admite el formato anterior `date,unit,clicks`.

| Columna | Valores admitidos |
|---|---|
| date | Fecha AAAA-MM-DD en el calendario de la fuente |
| page | URL completa HTTP o HTTPS sin credenciales |
| unit (alternativa) | De 1 a 64 letras ASCII, números, guiones o guiones bajos |
| clicks | Entero no negativo de hasta nueve dígitos |

Prepara 168 días consecutivos, u 84 para una exploración. El límite por línea es de 4096 caracteres, con un máximo total de 128 × 1024 × 1024 caracteres. Se admiten hasta 50 000 unidades y se simulan hasta 1 000 pares por bloque.

[Documentación de Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)
