# SEO Experiment Design

¿Podrías detectar un aumento del 5 % en los clics orgánicos si Google tardase una semana en volver a rastrear tus páginas? Esta skill para agentes de IA usa históricos de Search Console para comprobar la viabilidad de un test A/B por páginas antes de lanzarlo.

## Asistente guiado

Pídele que te ayude a diseñar un test con tus datos. Te preguntará por el cambio, las páginas, la mejora que te interesa, el plazo y el acceso a Search Console. Puede usar un conector autorizado de lectura o un CSV con fecha, URL y clics. La conexión a Google requiere autorización y un cliente compatible.

Primero revisa la cobertura. Después te propone qué preguntas puedes responder, compara hasta seis mejoras y estima qué plazos podrían servir. No garantiza un resultado significativo.

## Versión 2.0

Si faltan datos, la skill prepara otras vías para tomar una decisión. En modo simple revisa impacto, esfuerzo, riesgo y reversibilidad. En modo económico calcula cuánto podría merecer la pena pagar por información. Puede preparar un piloto, una prueba de comprensión o una ficha de seguimiento. No ejecuta esos planes.

Consulta el [flujo y los ejemplos](references/decision.md). El nuevo motor lee una ficha JSON local y, si hay histórico, recibe el CSV por entrada estándar. El comando original sigue disponible para comparar mejoras por parejas.

## Uso con un agente

Copia la carpeta completa con el nombre `seo-experiment-design` dentro de `.agents/skills/` para [Codex](https://learn.chatgpt.com/docs/build-skills) o de `.claude/skills/` para [Claude Code](https://code.claude.com/docs/en/skills) en el proyecto elegido. Abre una sesión en ese proyecto e invoca la skill. Ejemplo para Codex:

> Usa $seo-experiment-design. Quiero probar títulos en páginas de una misma plantilla. Me compensaría ganar un 5 % de clics. Estima la potencia con siete días de retraso y explícame cuándo debería descartar la prueba. Ayúdame a obtener mis datos de Search Console.

En Claude Code, invócala con `/seo-experiment-design`. El motor también funciona de forma autónoma. Antes de probar tus datos lee el [contrato del CSV](references/data.md), el [método](references/method.md) y el [protocolo de decisión](references/protocol.md).

## Privacidad y reproducción

Mantén los datos reales, y las salidas fuera del repositorio. En power.py usa `--provenance` solo en registros privados para añadir el inicio y la huella SHA-256 del flujo CSV leído en UTF-8. La entrada estándar puede normalizar los finales de línea. El informe incluye la semilla y las versiones de Python y NumPy.


## Verificación

```bash
uv run --no-project --python 3.13 --with-requirements requirements-dev.txt python -m pytest -n auto -q tests
```

Creado con Codex, dirigido por [Daniel Pajuelo](https://danielpajuelo.com/).

Con datos propios, usa `-` y redirige el CSV por entrada estándar. power.py no abre rutas. Cambia la fecha al primer día de tu serie. Ejemplo para una terminal POSIX:

```bash
python3 scripts/power.py - --start 2024-01-01 --effect 5 < "serie.csv"
```

## Licencia

La [licencia de uso profesional](LICENSE) permite adaptar la skill, compartir mejoras gratuitas y cobrar por consultoría. La integración en productos comerciales requiere permiso escrito. Consulta también las condiciones sobre patentes.
