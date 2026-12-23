# Qué estima el motor

Pregunta de planificación: si la historia observada representara la evolución sin intervención y la mejora esperada fuera la indicada, ¿con qué frecuencia detectaríamos una subida significativa?

Cada bloque de 84 días reserva 42 para emparejar y hasta 42 para evaluar. Se exigen filas todos los días previos y algún clic previo. Se ordenan las páginas por clics previos, con desempate por ID, y se emparejan vecinas. Si sobra una se aparta la última, que puede concentrar tráfico. Audita esa exclusión y la cuota de la mayor página retenida (`max_pre_share`). La segunda ventana temporal puede contener otra cohorte. No constituye una réplica independiente de webs.

Se sortea una tratada por par. A sus clics se suman clics Poisson con media igual al porcentaje solicitado de los clics observados tras el retraso. Un crecimiento del 5 % es una expectativa relativa, no cinco puntos de CTR. Los ceros no crecen. No se simulan cambios de demanda, contagio entre páginas, daños ni heterogeneidad de respuesta más allá del modelo. El estimador compara cambios de clics diarios medios por página entre los dos brazos. Los días de retraso siguen dentro del plazo.

El contraste bilateral invierte signos por par bajo la hipótesis estricta de ningún efecto. Cuenta empates. Con hasta diez pares enumera todas las asignaciones. Con más usa 999 reasignaciones y el observado, con corrección de uno en numerador y denominador. Con cinco pares el mínimo bilateral es 2/32, superior al 5 %. Seis pares permiten alcanzar el umbral pero no garantizan potencia. Esta restricción es propia del diseño emparejado.

Cada escenario usa 2000 sorteos. El placebo cuenta rechazos en ambas direcciones sin inyectar señal. La potencia cuenta solo rechazos con signo positivo cuando hay mejora simulada. Cada estimación proporciona aciertos, frecuencia y límites Wilson del 95 % (`hits`, `rate`, `low`, `high`). Estos intervalos solo cuantifican error de simulación condicional al histórico. Una frecuencia nula observada no prueba que el riesgo sea cero.

| Estado | Interpretación |
|---|---|
| missing_day | Ninguna unidad tiene dato en alguna fecha necesaria. Revisar la extracción. |
| flat_history | Todas las series retenidas son constantes en el periodo. Revisar la fuente y el riesgo de potencia artificialmente alta. |
| insufficient_pairs | Menos de seis pares. Aumentar el número de unidades comparables o cambiar de diseño. |
| compute_limit | Más de mil pares. Predefinir una cohorte manejable sin mirar resultados. |
| missing_observations | Faltan días posteriores. Conservar la asignación y revisar la fuente. |
| exploratory | Con --explore-missing se imputaron ausencias posteriores como cero. Nunca habilita esa ventana. |
| placebo_excess | El límite inferior del placebo supera el 5 %. Investigar antes de elegir plazo. |
| below_target | El límite inferior de potencia está por debajo del 80 %. |
| passes_window | Se supera el umbral en ese bloque sin alerta de placebo. |

Un plazo solo es candidato si supera los controles en ambos bloques. El placebo reutiliza el mecanismo de aleatorización del contraste. Sirve como control del cálculo y puede dar alertas por azar. No valida estacionalidad ni predice el ruido futuro. Si la variación histórica es atípica o mínima, considera el resultado exploratorio incluso aunque pase los umbrales. Congela los criterios antes de analizar el segundo bloque y usa su fecha ficticia para comprobar si la conclusión se mantiene. Un diseño reajustado después de mirar ambos requiere otro periodo reservado. Las duraciones de 14, 28 y 42 días se solapan. Usarlas solo para planificar una fecha fija. Simular una mejora frente a cero no demuestra que un resultado real supere el umbral de negocio. La coincidencia entre el diseño simulado y el futuro es imprescindible.

Lecturas técnicas: [pruebas por permutación](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html) y [generación Poisson](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.poisson.html).
