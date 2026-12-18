# Diagnóstico: ¿domina el efecto cluster?

## Hipótesis

El esfuerzo del B&B se concentra en un cúmulo de cajas cerca del minimizador. Si fuera así:
- los nodos crecerían como ε^(−n/2) al pedir más precisión;
- las cajas procesadas estarían cerca de x*.

## Método

29 instancias que la configuración completa resuelve con ≥300 nodos en ≤20 s (binario con el parche de la cota sin restricciones).

1. **Barrido de precisión:** `-r` y `-a` desde 1e-2 hasta 1e-7. Se ajusta la pendiente de log(nodos) frente a log(1/ε).
2. **Volcado por nodo** (`volcado-nodos.patch`, variable `IBEX_NODE_DUMP`). Para cada caja procesada se mide:
   - su distancia escalada a x*;
   - su ancho;
   - la brecha de su cota inferior con f*;
   - cuánta búsqueda ocurre después de que la cota superior ya es óptima (hasta 1e-6).

Scripts: `scripts/barrido_eps.py` y `scripts/analizar.py`. Tabla completa en `resultados/resumen.csv`.

## Resultados

**1. Los nodos casi no dependen de ε.**
- La pendiente mediana es ≈0,02. El efecto cluster predice n/2, es decir, entre 1,5 y 27 según la instancia.
- La razón pendiente/(n/2) es ≤0,05 en todas las instancias.
- Las únicas con crecimiento apreciable son ex8_4_4bis (0,23), chembis (0,20) y ex7_2_9 (0,15).

**2. La búsqueda es casi toda demostración.** En la mediana, el 99,8 % de los nodos se procesa cuando la cota superior ya es la óptima. Encontrar la solución no es el problema.

**3. Las cajas procesadas no están cerca de x*, en general.**
- En la mayoría de las instancias, menos del 10 % de los nodos está a distancia ≤1e-2 (escalada) del óptimo.
- La caja mediana sigue siendo ancha: 0,25 del dominio en su lado más largo. Su cota inferior queda lejos de f*, con una brecha relativa mediana entre 0,05 y 0,3.
- Excepciones con las cajas pegadas al óptimo: chembis, ex8_5_1bis, ex8_5_2_1, himmel16, ex7_3_4bis, ex8_2_4 y ship-1. Pueden ser óptimos degenerados, múltiples o con restricciones activas.

## Interpretación

- **Hipótesis rechazada** para estas instancias.
- **Corrección teórica:** las relajaciones lineales (afín, X-Taylor) ya tienen convergencia de orden 2. Según Du y Kearfott, eso basta para evitar el cluster en mínimos no degenerados. Los datos lo confirman.
- **Dónde está el costo:** en demostrar que cajas lejanas y medianamente anchas no contienen algo mejor que f*. Sus cotas inferiores son flojas, por sobreestimación y multimodalidad: styblinski tiene 2^n mínimos locales.
- **Consecuencias para las líneas:**
  - El orden de selección de nodos no influye, porque la cota superior ya es óptima casi desde el inicio.
  - Las regiones de exclusión (C) atacan un problema que aquí casi no existe.
  - Lo que cuenta es la calidad de la cota en cajas anchas: relajaciones más fuertes, subestimadores convexos y reducción de dominios basada en optimalidad.

## Siguiente diagnóstico propuesto: techo de una "cota perfecta"

Para una muestra de los nodos volcados, calcular una buena aproximación del mínimo real de f en la caja, con multiarranque local. Con eso, cada caja cae en uno de dos grupos:
- **Podable con una cota perfecta:** su mínimo real es > f* + ε, pero la cota actual no la descarta. Es margen para mejores relajaciones.
- **Intrínsecamente no podable:** su mínimo real es ≤ f* + ε. Solo se resuelve dividiendo.

La fracción del primer grupo es el techo de todo el trabajo sobre cotas, incluidas X2-Taylor y la multiplicación afín exacta.
