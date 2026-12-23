# Simulación para la planificación de experimentos SEO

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
