# SEO Experiment Design

¿Podrías detectar un aumento del 5 % en los clics orgánicos si Google tardase una semana en volver a rastrear tus páginas? Esta skill para agentes de IA usa históricos de Search Console para comprobar la viabilidad de un test A/B por páginas antes de lanzarlo.

Incluye un motor local en Python, un ejemplo ficticio y pruebas automatizadas. Funciona sin conectar cuentas ni enviar datos a una API. Los resultados dependen del histórico y de los supuestos de simulación. No predicen el efecto de un cambio real.

## Prueba rápida

Necesitas Python 3.13 y NumPy. Desde el directorio que contiene SKILL.md, con [uv](https://docs.astral.sh/uv/):

```bash
uv run --no-project --python 3.13 --with-requirements requirements.txt python scripts/power.py --demo --start 2024-01-01 --effect 5 --delay 7
```

Para usar tu entorno Python existente, instala la versión indicada en requirements.txt y ejecuta el mismo comando desde `python3 scripts/power.py`. Las rutas de ejemplo son relativas al directorio de la skill.

En la demostración, el resultado a seis semanas cambia entre los dos bloques. El primero supera el objetivo de potencia y el segundo queda por debajo. La lista `candidate_days` sale vacía. Repite con `--effect 10` para ver qué cambia al buscar una señal mayor.

## Uso con un agente

Copia la carpeta completa con el nombre `seo-experiment-design` dentro de `.agents/skills/` para [Codex](https://learn.chatgpt.com/docs/build-skills) o de `.claude/skills/` para [Claude Code](https://code.claude.com/docs/en/skills) en el proyecto elegido. Abre una sesión en ese proyecto e invoca la skill. Ejemplo para Codex:

> Usa $seo-experiment-design. Quiero probar títulos en páginas de una misma plantilla. Me compensaría ganar un 5 % de clics. Estima la potencia con siete días de retraso y explícame cuándo debería descartar la prueba. Empieza por los datos sintéticos.

En Claude Code, invócala con `/seo-experiment-design`. El motor también funciona de forma autónoma. Antes de probar tus datos lee el [contrato del CSV](references/data.md), el [método](references/method.md) y el [protocolo de decisión](references/protocol.md).

## Privacidad y reproducción

Mantén los datos reales, el mapa de identificadores y las salidas fuera del repositorio. Usa `--provenance` solo en registros privados para añadir el inicio y la huella SHA-256 del flujo CSV leído en UTF-8. La entrada estándar puede normalizar los finales de línea. El informe incluye la semilla y las versiones de Python y NumPy.

El ejemplo es enteramente ficticio. Se generó con NumPy, semilla 986, para 24 unidades de 168 días cada una. La media Poisson diaria empieza en 12 clics y aumenta en 4 por cada pareja consecutiva. Ningún ejemplo utiliza registros de producción.

## Verificación

```bash
uv run --no-project --python 3.13 --with-requirements requirements-dev.txt python -m pytest -n auto -q tests
```

Creado con Codex, dirigido por [Daniel Pajuelo](https://danielpajuelo.com/).

Con datos propios, usa `-` y redirige el CSV por entrada estándar. El motor no abre rutas. Cambia la fecha al primer día de tu serie. Ejemplo para una terminal POSIX:

```bash
python3 scripts/power.py - --start 2024-01-01 --effect 5 < "serie.csv"
```

## Licencia

La [licencia de uso profesional](LICENSE) permite adaptar la skill, compartir mejoras gratuitas y cobrar por consultoría. La integración en productos comerciales requiere permiso escrito. Consulta también las condiciones sobre patentes.
