# Verificación de factibilidad y relevancia: línea A+B (cotas)

Fecha: 2026-12-16. Rama: `research/lucas/ml-initial`.

## A(i) — cota lagrangiana certificada sin restricciones

**Hallazgo: bug de una línea.** En `src/ipopt/ibex_LoupFinderIpopt.cpp` (`comp_ops()` y `cvx_bound()`),
`m = sys.f_ctrs.image_dim()` vale 1 cuando `nb_ctr == 0`. Eso no coincide con `lambda.size() == 0`,
así que la cota nunca se activa en problemas sin restricciones. El parche está en
`fase1/parches/cvx-sin-restricciones.patch` y fija `m = nb_ctr>0 ? image_dim() : 0`.

Familias escalables, timeout 60 s, `completo_fix` (con el parche) frente a `completo_r3` (sin el parche, mismo binario):

| familia | n máx resuelto (r3 → fix) | nodos |
|---|---|---|
| trid (cuadrática convexa) | 8 → **50** | 22178 → 0 (n=8); n=50 en 0.02 s |
| styblinski (no convexa) | 6 → 6 | ×0.61–0.93 (n=3..6), sin cambio de escala |
| rosenbrock, rastrigin, bola, esfera_eq | 50 → 50 | idénticos (ya triviales) |
| cadena (con restricciones; control) | 20 → 20 | idénticos |

- Media geométrica de nodos, con ambas resueltas: 0.63.
- Rigor: 0 contradicciones sobre 85 resueltas con óptimo conocido.

**Lectura:**
- El efecto es enorme en objetivos convexos, pero es una corrección y no una contribución.
- En los no convexos, el corrimiento αBB/Gershgorin rinde poco.
- Además, la cota es la contribución del paper en preparación de `ml-branching`, así que se solapa con ese trabajo y hay que coordinar y avisarles del bug.

## B — fila lagrangiana agregada

- **Antecedente:** Domes & Neumaier (2016), *Constraint aggregation for rigorous global optimization*, Math. Program. 155:375–401, ya construye una restricción redundante agregada con multiplicadores aproximados.
- **Redundancia con aritmética afín:** la fila agregada es igual a la combinación λ de las filas afines por restricción, que ya están en el LP.
- **X-Taylor:** solo da una ganancia menor, por el gradiente intervalar más ajustado de la suma.
- **X2-Taylor:** el paper la plantea con X2-Taylor, que no tenemos.

Conclusión: B tiene baja novedad y un valor esperado bajo sin X2.

## Lo que sigue abierto (candidatos con relevancia propia)

1. **Cota sin solver local (A(ii)):** construir la cota con los duales del LP del polytope hull en lugar de los multiplicadores de Ipopt. Aplicaría en cada nodo, sin el costo ni la fragilidad de Ipopt.
2. **Cotas convexas más fuertes en objetivos no convexos sin restricciones:** styblinski es el caso límite, porque el corrimiento αBB uniforme es débil. Opciones: αBB diagonal escalado (Hladík) o subdivisión.
3. **Mapa de margen ML (G):** documentar como resultado independiente que el margen está en cotas y relajaciones, no en decisiones.
