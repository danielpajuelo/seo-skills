# SEO Skills

Herramientas para que agentes de IA ayuden a diseñar experimentos SEO. El primer paso es estimar si una web tiene suficiente información para detectar la mejora que justificaría el trabajo.

## [SEO Experiment Design](skills/seo-experiment-design/README.md)

La skill compara plazos de dos, cuatro y seis semanas con históricos de clics por página. Repite el análisis en dos periodos y explica por qué puede fallar. Funciona con Python, Codex y Claude Code. La simulación se ejecuta en local.

### Prueba con datos ficticios

Desde la raíz del repositorio, con [uv](https://docs.astral.sh/uv/):

```bash
cd skills/seo-experiment-design
uv run --no-project --python 3.13 --with-requirements requirements.txt python scripts/power.py --demo --start 2024-01-01 --effect 5 --delay 7
```

En este ejemplo, con siete días de retraso, un aumento del 5 % resulta detectable con suficiente frecuencia en el primer periodo a seis semanas. En el segundo, la potencia cae por debajo del objetivo del 80 %. El motor deja vacía la lista de plazos candidatos.

Para analizar tu propia web, prepara el [CSV de clics](skills/seo-experiment-design/references/data.md) fuera del repositorio y sigue las [instrucciones de instalación](skills/seo-experiment-design/README.md). No compartas históricos ni informes privados en incidencias o propuestas de cambios.

## Uso y contribuciones

Puedes adaptar el material, compartir mejoras gratuitas y cobrar por servicios profesionales. Para comercializar el software necesitas autorización escrita. Revisa la [licencia completa](LICENSE), incluidas las condiciones sobre patentes y contribuciones.

Para comunicar problemas, consulta la [política de seguridad](SECURITY.md).

Creado con Codex, dirigido por [Daniel Pajuelo](https://danielpajuelo.com/).
