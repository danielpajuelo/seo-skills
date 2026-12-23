# Plantilla para herramientas y skills

Punto de partida para compartir una herramienta de línea de comandos o una skill de IA en [danielpajuelo.com](https://danielpajuelo.com/). Incluye dos ejemplos independientes, sin dependencias externas.

## Probar los ejemplos

- **Herramienta.** Ejecuta `echo "uno dos tres" | python3 tools/contar.py`. El resultado esperado es `3`. Solo lee el texto que recibe por la entrada estándar.
- **Skill.** Abre [SKILL.md](skills/resumen/SKILL.md) en un asistente compatible y proporciona un párrafo de prueba. Pide un resumen de dos frases y comprueba que no añada hechos.

## Crear un proyecto

1. Pulsa **Use this template** y elige **Create a new repository**. Da al proyecto un nombre propio y elige su visibilidad.
2. En **Settings → Actions**, deja el token en solo lectura y permite la acción oficial de checkout. En **Code security** activa el análisis de secretos, la protección de envíos, Dependabot y los informes privados.
3. Comprueba en **Actions** que termina la primera auditoría. En **Settings → Rules → Rulesets**, protege la rama por defecto. Exige una pull request, conversaciones resueltas y el control **Auditoría de seguridad** de GitHub Actions con la rama al día. Impide borrados y envíos forzados. Verifica estas reglas en cada copia.
4. En una rama nueva sustituye los ejemplos por tu proyecto. Documenta instalación, permisos, datos tratados, límites y pruebas. Elige una licencia antes de distribuir tu trabajo. Abre una pull request y revisa el resultado.

## Qué comprueba la auditoría

Cada envío y cada pull request activa controles de secretos, privacidad y riesgos en el código y las instrucciones. La IA se ejecuta en el runner de GitHub con [Qwen2.5 Coder](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) y [llama.cpp](https://github.com/ggml-org/llama.cpp). La descarga del modelo ronda 1,1 GB por ejecución.

Una alerta o un fallo de análisis requiere revisión. La automatización puede equivocarse. Revisa los cambios antes de fusionarlos, sobre todo los que modifican la propia auditoría. En ramas públicas el contenido ya es visible cuando empiezan las comprobaciones. Usa solo datos ficticios desde el primer commit.

Consulta la [política de seguridad](SECURITY.md) para comunicar un problema.

En las copias, cambia el responsable de `.github/CODEOWNERS` por tu cuenta. Para proteger el análisis, exige la revisión del propietario del código en las reglas de la rama. El propietario no puede aprobar su propia propuesta de cambio de esos archivos. Coordina esos cambios con otro colaborador de confianza.
