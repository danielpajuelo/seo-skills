# De la duda al plan

Usa una copia privada de [brief.json](../templates/brief.json). Por ejemplo, pregunta «¿Qué te costaría más, aplicar el cambio y equivocarte o dejar pasar una mejora?». Confirma qué parte de las páginas y del negocio se arriesga. Si no se sabe qué pasaría, deja el riesgo en unknown.

## Ficha y ejecución

- goal admite titles, content o technical. risk, impact y effort aceptan low, high o unknown. El impacto se refiere al beneficio potencial. El riesgo cubre daños, concentración y contagio. Solo marca reversible si hay una forma comprobada de volver atrás. El índice de Google puede tardar en reflejar la reversión.
- population_size es el total de páginas del universo objetivo antes de seleccionar la cohorte (cero si se desconoce). exposure_cap_pct es el máximo entero del 0 al 100 sobre el universo objetivo. Cero en cualquiera bloquea la propuesta de piloto. El motor redondea hacia abajo el máximo de páginas tratadas, comprueba el universo declarado y exige que quepa la mitad seleccionada de cada bloque. Repite esta comprobación con el sorteo real. Verifica también la cuota de tráfico, margen y páginas críticas. La simulación reparte la cohorte a partes iguales. Si el límite obliga a reducir la cohorte, selecciónala antes de simular y repite. No extrapoles la potencia de una muestra más grande.
- source_verified exige fechas finales, extracción completa para la pregunta y periodos comparables. independent exige unidades sorteables sin interferencia apreciable. preregistered exige un plan fechado antes de mirar los resultados pertinentes. Un booleano es una declaración humana. La huella solo identifica parámetros, no certifica el registro, la muestra o los datos.
- days admite 14, 28 o 42. effect_pct admite del 1 al 100 y delay_days del 0 al 13, enteros. Si faltan, se puede elaborar un guion cualitativo sin ejecutar el programa. Nunca presentes los valores de la plantilla como decisión del usuario.

Desde la carpeta de la skill, con Python 3.13 y requirements.txt instalados, ejecuta uno de estos comandos. La fecha es ilustrativa.

```bash
python3 scripts/decision.py "ficha.json"
python3 scripts/decision.py "ficha.json" --start 2024-01-01 --blocks 1 --explore < "serie.csv"
```

Por defecto se esperan dos tramos de 84 días. Consulta [datos](data.md). Si hay un error de lectura, revisa cabecera, filas duplicadas, fechas, formato y autorización. No descartes filas para forzar la lectura.

## Qué calcula decision.py

Comparte con [power.py](method.md) el filtro previo, el efecto Poisson, la semilla base, los límites del histórico y el criterio de potencia. Cambian los sorteos y la enumeración. Congela un único método antes de probarlo.

| method | Sorteo | Estadístico |
|---|---|---|
| paired_did | una tratada por pareja | diferencia de cambios diarios |
| balanced_did | dos mitades al azar | diferencia de cambios diarios |
| paired_adjusted | una tratada por pareja | diferencia de residuos |
| balanced_adjusted | dos mitades al azar | diferencia de residuos |

El ajuste estima una pendiente común del total posterior sobre el anterior centrado, sin mirar el grupo. La recalcula en cada réplica y conserva los residuos para cada permutación. Si la entrada es constante la pendiente es cero. El contraste usa sumas con signo equivalentes a diferencias de medias salvo escala. Preserva el sorteo original. No es un análisis observacional ni una implementación completa de CUPED.

Con menos de seis parejas o de ocho páginas en reparto libre, ni el resultado más extremo alcanza el 5 % bilateral. Hasta 4096 repartos se enumeran todos para el placebo y el contraste. Por encima se usan 999 reasignaciones más el observado por réplica. El placebo aproximado y la potencia usan 2000 réplicas. null.rate es bilateral y null.favorable solo cuenta positivas. Cuando exact es verdadero el placebo no lleva intervalo Monte Carlo. Solo pasan dos bloques completos con límite inferior Wilson del 95 % de detección positiva al menos del 80 % en cada uno y sin alerta de placebo. Los límites describen error de simulación. El placebo por reasignación verifica la calibración del cálculo. Con enumeración exacta no puede superar el nivel nominal por construcción. Una calibration_alert se refiere solo a la aproximación aleatoria. Un A/A operativo comprueba aparte la medición sin cambios reales. La estabilidad futura requiere juicio aparte.

exploration_only separa otros métodos, plazos, demora y, si faltan filas posteriores, imputaciones con cero o media previa del día de semana. Todas son exploratorias aunque aparezca passes. Ninguna sustituye a primary. Con fechas enteras ausentes, series planas, límites de cálculo o selección insuficiente revisa la fuente y el diseño. Si hay concentración, analiza la dependencia respecto a las páginas mayores antes de decidir.

## Modo económico opcional

Añade a la ficha un campo economics como el siguiente. Son cantidades hipotéticas en la misma moneda y horizonte. Sustitúyelas por rangos defendibles y repite con otros costes.

```json
{"economics":{"priors":[0.2,0.25,0.5],"gain":300,"loss":100,"study_cost":20,"waiting_cost":0}}
```

Compara mantener la situación (valor cero) con actuar. gain es beneficio neto si ocurre exactamente la mejora y loss la pérdida neta si no hay efecto SEO. Los costes comunes de investigar y esperar van aparte. Evita contar el tiempo dos veces. priors contiene de una a doce probabilidades de la mejora. No las deduzcas de la potencia. Si no hay base, vuelve al modo simple.

Para probabilidad p, el valor de actuar es p × gain − (1 − p) × loss. El umbral es loss / (gain + loss). La información perfecta vale p × gain menos la mejor decisión actual. Para la señal «positivo significativo», pondera los dos estados por la potencia positiva y la falsa alarma favorable. Haz lo mismo con sus complementos. En cada rama elige el mayor entre cero y el valor ponderado de actuar. Suma las ramas y resta la mejor decisión actual para obtener gross. Resta ambos costes para net. Las probabilidades posteriores condicionan a cada rama. Una rama imposible devuelve null. Si no se observaron falsas alarmas favorables en Monte Carlo, se omite la estimación puntual posterior favorable. conservative_net acerca las dos tasas hasta donde permiten sus intervalos Wilson marginales y descuenta los costes. Es una sensibilidad prudente, sin garantía de cobertura conjunta. Si algún bloque o escenario tiene ese saldo no positivo, revisa el gasto antes de recomendar el test.

Es una aproximación para una señal binaria por bloque. Una prueba que da un intervalo completo podría aportar más información. Quedan fuera las caídas de tráfico, los efectos intermedios y la incertidumbre de los parámetros. Si faltan bloques válidos no hay estimación de señal para ellos. No promedies bloques ni elijas el escenario más conveniente. Si cambia la decisión al variar los supuestos, recomienda precisar el coste o la probabilidad antes de gastar.

## Entregables y límites

1. Si hay señal suficiente, prepara un A/A con los dos grupos sin cambios, sorteo documentado y un único cierre. Si no la hay y el cambio es acotado y reversible, prepara un piloto para observar implementación y daños. Si el riesgo es alto o no está claro, revisa el alcance. Una mejora de bajo impacto y alto esfuerzo se puede aparcar.
2. Para research, presenta una búsqueda realista a personas del público objetivo. Alterna aleatoriamente la versión inicial, conserva posición, contexto, dispositivo y competidores. Permite no clicar. Pregunta qué esperaban encontrar después de elegir. Separa observaciones de interpretaciones. Para cambios técnicos inspecciona el renderizado, la canónica y la indexabilidad. No simules usuarios con IA ni conviertas preferencias en CTR.
3. Para watcher, completa en privado cada campo pending. Define responsable, población, fechas de despliegue y de datos maduros, métrica, umbral de daño y plan de vuelta. Vigila implementación, rastreo, exposición, clics y negocio por grupo. Si hay daño, alerta a la persona responsable. Mantén en el análisis las páginas según el sorteo original. Solo evalúa eficacia al cierre.
4. Selecciona una salida razonada entre ampliar, mantener, reformular, revertir o no actuar. Distingue un fallo técnico de evidencia de perjuicio. Si falta información, deja la decisión abierta. Cualquier acción externa requiere aprobación separada y herramientas autorizadas. Los borradores JSON no son instrucciones ejecutables.
