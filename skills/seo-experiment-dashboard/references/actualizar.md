# Actualizar y programar

Ejecuta `python3 scripts/refresh.py "datos" "panel.html"` siempre con las mismas rutas privadas. Con CSV actualiza antes datos y fechas. Conserva panel.cache junto al HTML. La huella del HTML identifica su último estado. La caché usa identificadores seudónimos y contiene métricas privadas. El HTML conserva la captura. No la publiques. Usa otro destino si cambia el protocolo, se corrige el histórico o falta el estado.

El resumen compara dos cortes por URL y motivo. Los huecos son la diferencia neta de filas ausentes. Un cambio de HTML también puede indicar que antes faltaba la captura.

## Lectura autorizada

Prioriza el conector de solo lectura disponible. Para usar los adaptadores internos, revisa las URL y configura solo las fuentes autorizadas en experiment.json y en la orden.

```sh
python3 scripts/refresh.py "datos" "panel.html" --gsc-property "sc-domain:example.com" --html-host "example.com"
```

- Google requiere gsc_property y source_id iguales a la propiedad y un GSC_ACCESS_TOKEN vigente de solo lectura en el entorno. Nunca lo pidas por chat ni lo guardes. Usa las URL exactas de GSC. filters admite filtros de Search Analytics. Con auto_dates en true consulta la disponibilidad de datos definitivos. Descarga los días pendientes. Detiene el corte ante días completamente vacíos o posible truncado.
- html_host debe coincidir con el host autorizado. Usa as_of de hoy. Solo HTTPS sin parámetros, fragmentos, cookies, redirecciones ni JavaScript. Al cierre recupera la última captura guardada. Comprueba su antigüedad. indexable=yes significa que no detectó noindex. No acredita indexación ni visita de Googlebot.
- En Python, refresh.run(root, out, connect) admite rutas Path y una función de confianza connect(carpeta) que devuelve (query, fetch). query(body) devuelve Search Analytics. fetch(url) devuelve estado, HTML y X-Robots-Tag. Usa None para fuentes locales.

## Programación

Ofrece bajo demanda, diaria, semanal o al cierre. Confirma hora, zona y duración antes de activar la tarea del agente. Pide la actualización y un resumen privado, sin enviar datos fuera. Detén la tarea tras el cierre definitivo.

En macOS añade `--schedule 09:00` para preparar panel.plist diario sin instalarlo. Revisa las rutas. No guarda ni renueva tokens. El programador necesita un origen actualizado y acceso válido en cada ejecución.
