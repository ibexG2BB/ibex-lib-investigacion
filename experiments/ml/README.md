# Línea ML: aprendizaje en el B&B de IbexOpt

Rama `research/lucas/ml-initial`, creada desde `research/lucas/ibexopt-baseline`
(la exploración inicial queda en `experiments/complejidad/` y
`experiments/componentes/`).

**Pregunta:** ¿puede un modelo aprender *cuándo* y *qué* componente usar en cada
nodo (Ipopt, relajación, cota convexa) para cerrar antes la búsqueda, sin tocar
el rigor? Y, como banco de prueba escalable, ¿cómo se comporta IbexOpt en
problemas con redes neuronales embebidas (Sec. 10.7 del paper)?

El código usado es `upstream/ml-branching` (226c9712e), compilado en
`/home/user/wt-ml/build-fix/bin/ibexopt-ml`. Ver
`experiments/componentes/README.md` para el build.

## Antecedentes: lo que ya hizo `ml-branching`

La rama se creó para **aprender la regla de bisección** y trae la
infraestructura: recolección de muestras por nodo con etiquetas por *dives*
(`python/collect_dataset.py`), modo servidor, modelos lineales/GBDT evaluados en
C++ (`--model`), DAgger. Sus resultados (`results/headroom`, `oracle`,
`model-guard10`, `node-selection`, `ablation`):

| Experimento | Resultado |
|---|---|
| Margen por nodo (45 instancias) | La mejor variable ahorra ~1/3 del subárbol; LSmear acierta la mejor en el 40% de los nodos (regret 1.54) |
| Modelo de atención que imita las etiquetas | Regret por nodo 1.12×, pero árboles **2× más grandes**: el error se acumula en la trayectoria |
| GBDT sobre las 30 features del solver | No le gana a LSmear (1.268 vs 1.243) |
| Oráculo de un paso | Árboles 0.67× en instancias normales; falla en las "secuestradas" |
| Mirar un paso adelante (strong branching) | Cierra ~60% de la distancia al oráculo; cuesta 2 contracciones por candidato |
| Selección de nodos | Poco margen: el UB final aparece en los primeros nodos |
| **Calendario adaptativo de Ipopt** (`--ipopt-adaptive`) | Nodos 0.73, **tiempo 1.00 [0.95, 1.04]**; mejora la integral primal un 28% |
| **Reparto del tiempo** | Ipopt ≈ 5–6% del tiempo total; cota lagrangiana ≈ 0.3% |

Consecuencias para esta línea:

1. Aprender *qué variable bisecar* ya se intentó; no repetirlo desde cero.
2. Aprender *cuándo llamar a Ipopt* tiene poco margen **en tiempo de cierre**
   (Ipopt es ~5% del tiempo y la regla adaptativa ya existe). Su valor está en
   el lado primal (soluciones antes). Se reorienta la Fase 2.
3. El tiempo se va casi todo en la contracción: decidir **qué relajación correr
   en cada nodo** (o si correr el polytope hull) es donde más hay que ganar, si
   hay margen.
4. Lecciones de método: medir el margen con un oráculo antes de entrenar;
   evaluar árbol completo y tiempo, no precisión por nodo; validación agrupada
   por familia; modelo evaluado en C++.

## Plan

| Fase | Qué | Criterio |
|---|---|---|
| 0 | Reproducir la infraestructura de `ml-branching` | Mismos números o diferencias explicadas |
| 1 | **Oráculo de componentes**: en nodos muestreados, subárbol con y sin cada decisión (relajación `xtaylor`/`affine`/`both`, polytope hull sí/no, cota convexa sí/no) | Si el oráculo no gana ≳ 10–15%, cortar la línea (resultado negativo barato) |
| 2 | Aprender la decisión con más margen de la Fase 1 (modelo lineal/GBDT en el solver) | Tiempo total vs configuración fija, validación por familia |
| 3 | Segunda decisión / combinación | Ídem |
| 4 | Familias con redes embebidas (MLP `tanh` en Minibex, escaladas en ancho y profundidad) | n máximo resuelto por componente; ¿generalizan las reglas aprendidas? |

## Estado

| Fase | Estado | Resultado |
|---|---|---|
| 0 | Hecha | Infraestructura reproducida; diferencias explicadas por cambios posteriores del solver |
| P1, P2 | Hechos (`p1_redes/`, `p2_sb/`) | Ver mapa de margen |
| 1 | Hecha (`fase1/README.md`) | Ipopt y cota lagrangiana: sin margen en tiempo (el margen de Ipopt en subárboles era artefacto; verificado en el árbol real). Relajación: ~8–14% en el mejor caso, solo por costo por nodo. Confirmación en 275: `affine` sola no domina (≈1.00 con timeouts, −2 resueltas); techo de elegir bien ~8% por instancia |

## Replanteamiento (después de la fase 1)

La fase 1 mostró que, en COCONUT y con los componentes actuales, elegir mejor
entre componentes tiene un techo bajo (≤ 8–14%), y `ml-branching` mostró que
la bisección sí tiene margen (~1/3 del subárbol por nodo) pero los features
actuales no lo capturan. Razones probables: un selector solo ahorra el costo de
lo innecesario (Ipopt ~6% del tiempo, cota lagrangiana ~0.3%, `both` contiene
a `affine`); el tamaño mínimo del árbol lo fija la cota, no las decisiones;
COCONUT es heterogéneo y sus heurísticas llevan años ajustadas sobre él.

Nueva pregunta: **¿dónde hay margen para aprender en un B&B por intervalos?**
Se mide el techo con oráculo en los puntos donde podría rendir y después se
arma un mapa general (decisión × tipo de problema).

| Punto | Qué | Mide |
|---|---|---|
| **P1** (`p1_redes/`) | Familias homogéneas con redes embebidas (MLP `tanh` entrenados como sustitutos de Styblinski-Tang y Trid; problema `min` y `ctr`; profundidad 1–4, ancho 4–32, dimensión 2–8) | Techo de elegir relajación (por instancia y por región) y de la bisección, según el tamaño de la red |
| **P2** | Bisección por strong branching (`--oracle --oracle-score sb`), en la búsqueda completa | Si reduce el **tiempo**, no solo nodos (en `ml-branching` solo se midieron nodos en 10 instancias: 0.83) |
| P3 | Instancias difíciles, con brecha cerrada a presupuesto fijo | Techo donde el oráculo por subárbol no llega |
| P4 | Componentes caros (X2-Taylor, SC) | Bloqueado: no está el código |

### Mapa de margen (estado actual)

Techo de un selector perfecto sobre la mejor configuración fija, en tiempo de
cierre salvo que se indique:

| Decisión | COCONUT | Redes embebidas (P1) |
|---|---|---|
| Cuándo llamar a Ipopt | ~0 (Ipopt ~6% del tiempo; calendarios 1.01–1.02) | — |
| Cota lagrangiana sí/no | ~0 (1.01) | — |
| Qué relajación | ~8% por instancia, ~8–14% por región | **0**: la afín es siempre la mejor (regla fija) |
| Qué variable bisecar | Por nodo 1.54 (regret de LSmear); en la búsqueda, SB conservador **0.83 en nodos** pero ~10× el costo por nodo (P2) | Por nodo 1.09 (pocos candidatos en espacio reducido) |
| Selección de nodo | Poco (`ml-branching`) | — |

Solo la bisección en COCONUT llega al borde del criterio (~17% en nodos si
se predijera SB gratis), y los features baratos no la predicen. P3 (instancias
difíciles) sigue pendiente.

Criterio: si algún punto muestra un techo ≥ 15% (o que crece con el tamaño),
la línea ML sigue enfocada ahí; si todos quedan bajo ~10%, el margen está en
las cotas y la línea pivota hacia ellas, con el aprendizaje como apoyo.

## Fase 0: reproducción (`fase0/`)

    ML=/home/user/wt-ml JOBS=2 sh fase0/scripts/reproducir_headroom.sh
    python3 fase0/scripts/comparar_headroom.py

Repite `results/headroom/collect.sh` (mismos parámetros: `lsmear-guard:10`,
`--relax both --loup ipoptxn`, `--no-prune --budget 500`, 20 muestras, semilla
1) en 12 de las 45 instancias, y compara muestra a muestra.

**Resultado** (`fase0/resultados/comparacion_headroom.txt`):

- La infraestructura funciona: recolección, etiquetas y análisis corren igual.
- **No es bit a bit**: de 104 muestras emparejadas, 59% están en el mismo nodo y
  31% tienen las mismas etiquetas. Idénticas en `chenery-1`, `hs099`,
  `eigencco`; distintas en el resto.
- **Causa:** las muestras originales son del 2026-09-29 y el solver cambió
  mucho después (Ipopt: calendario, corrección en cascada, cuelgues; cota
  lagrangiana; arreglos del LP; ~25 commits en `src/` hasta 2026-11-14). En
  `launch`, por ejemplo, el binario actual encuentra el UB antes (26 nodos en
  total) y las dos primeras muestras originales, tomadas con UB = +∞, ya no
  existen; la tercera coincide exactamente.
- **La conclusión cualitativa se mantiene**: hay margen por nodo. Regret de
  `lsmear-guard:10` (media geométrica entre las 10 instancias informativas):
  2.02 nuestro, 2.44 original. Ambos mayores que el 1.58 del estudio completo
  porque el subconjunto se eligió con instancias de margen alto.
- Problema encontrado y corregido: varias corridas en paralelo escriben el
  mismo `ipopt.out` en el directorio actual y una (`launch`) terminó sin
  muestras. El script ahora corre cada instancia en su propio directorio y
  registra el código de salida (`resultados/headroom/estado.txt`).

Las muestras (`*.jsonl`, ~12 MB) no se versionan; se regeneran con el script.

### Advertencia sobre el alcance del mapa de margen (2026-12-16)

Los techos medidos dependen de los componentes disponibles, que son relajaciones de primer orden (afín, X-Taylor). No tenemos X2-Taylor ni la multiplicación afín exacta. Por eso, la conclusión válida es: "con relajaciones de primer orden, el margen está en las cotas". No se puede afirmar que "las decisiones no importan".

Con X2-Taylor podrían aparecer márgenes que hoy no se ven:
- **Fila lagrangiana agregada (B):** dejaría de ser redundante si la curvatura Σλᵢ∇²gᵢ se cancela.
- **Cuándo usar X2:** como X2 es más cara, decidir en qué cajas aplicarla pasa a ser una decisión de costo y beneficio.
