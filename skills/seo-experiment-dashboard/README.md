# SEO Experiment Dashboard

Copia la carpeta completa `seo-experiment-dashboard` a `.agents/skills/` para Codex o `.claude/skills/` para Claude Code. Necesitas Python 3.10 o posterior.

> Usa $seo-experiment-dashboard. He cambiado los titles de un grupo de páginas. Ayúdame a obtener datos de Search Console, comprobar si alguien ha modificado el control y crear un dashboard local. Resume los cambios desde la última revisión.

En Claude Code usa `/seo-experiment-dashboard`. Desde esta carpeta puedes ejecutar `python3 scripts/example.py demo` con un destino nuevo y abrir `demo/demo.html`. Son datos ficticios.

Consulta el [formato y los límites estadísticos](references/formato.md) y la [guía de actualización](references/actualizar.md). Conserva datos, caché e informes fuera del repositorio. Las consultas a Google y la lectura de páginas son opcionales.

Para desarrollo instala requirements-dev.txt y ejecuta `python -m pytest -n auto tests`. Revisa la [licencia](LICENSE).

Creado con Codex, dirigido por [Daniel Pajuelo](https://danielpajuelo.com/).
