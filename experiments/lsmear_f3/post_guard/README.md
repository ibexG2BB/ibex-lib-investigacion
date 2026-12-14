# Diagnóstico posterior a F3: ¿cuándo actuaría V2-Guard y qué haría?

**Análisis posterior, NO prerregistrado.** Se hizo después de ver los resultados de F3 y de aceptar su veredicto
(INCONCLUSO, que no cambia). Solo usa registros existentes:
- trayectoria V2: corridas de verificación de F3, `../data/verif`;
- trayectoria V1: corridas de F2a, `../../lsmear_f2/data/f2a/{A,B}`.

No hubo corridas nuevas ni cambios de código. El veredicto, los criterios y los resultados de F3 no cambian.

- Script: `guard_diag.py`. Ejecutarlo con `python3 -I guard_diag.py <raíz del repo> results`.
- Salida completa: `results/guard_diag.txt` y los CSV de `results/`.

El registro dual de F2a (`ibex_LSmearDualLog.cpp:205-253`) calcula en **cada** decisión con LP óptimo las
selecciones pasivas V1, V0, V2 y V3 sobre **el mismo LP**. Usa el filtro `> 1e-10` y las reglas de y del código
real (`ibex_LSmear.cpp:185,195`). Por eso puede saberse qué habría elegido cada variante en las cajas que se
recorrieron de verdad.

Definiciones:
- V0 = `w·mag(Σ_i π_i J_ij)`: el lagrangiano sin las filas de cota. Es canónico y de primer orden: contiene
  `−μ_j`.
- V1 = `w·mag(π_row_j + Σ π_i J_ij)`: el original, que depende del reparto de SoPlex.
- V2 = `w·mag(π_row_j + r_j + Σ π_i J_ij)`: el de F3.

Para x: `V1 = w·mag(−r_j + Σπ(J−a))`, `V0 = w·mag(−μ_j + Σπ(J−a))` y `V2 = w·mag(Σπ(J−a))`. V1 coincide con V0 o
con V2 según dónde ponga SoPlex el multiplicador de la cota.

## 1. Resultados

### G1. ¿Dónde actuaría la protección en la trayectoria V2? (`results/g1_v2_trajectory.csv`)

"Protección" significa: LP óptimo y V2 sin ganador. En el registro E1 es el camino 4, "SSR sin lvar".

| Instancia | Semillas | Actuaciones de la protección |
|---|---|---|
| ex2_1_7, ex2_1_8, ex2_1_9, himmel16 | 3/3 | **0** |
| ex8_5_1bis, ex6_2_12 (L) | 3/3 | **0** |
| ex7_2_3, sambal (D, 60 s) | 3/3 | **0** (sambal: en la parte registrada de la búsqueda) |
| bearing | s1 / s2 / s3 | **1 807 / 1 807 / 1 699** de 2 344 / 2 344 / 2 270 decisiones con LP óptimo |

- En las 24 corridas sin actuaciones, V2-Guard toma **exactamente** las mismas decisiones que V2, así que
  produce el mismo árbol. Esto se deduce por determinismo, sin necesidad de correr. V2-Guard conserva por
  construcción las ganancias de V2 en ex2_1_*, himmel16 y ex7_2_3, y no cambia nada en L.
- bearing, s1 (s3 es análogo):

  | Caso | Decisiones | Qué elige V1 en el mismo LP | Qué elige V0 |
  |---|---|---|---|
  | y es la única candidata (`k==1 && y`) | 1 696 | y en 1 639, x en 7, ninguna en 50 | |
  | ninguna candidata (`k==0`, y no admisible) | 111 | x en 90, ninguna en 21 | |
  | total | 1 807 | **y en el 91 %** | siempre hay ganador (1 807/1 807); y en el 91 %; igual a V1 en 1 652/1 807 |

  SSR (lo que V2 hizo) nunca eligió y. La protección cambiaría la variable en 1 731 de 1 807 decisiones, **casi
  siempre para bisecar y en lugar de una x**.

### G2. Estructura de bearing

- **Primera actuación**: en la bisección 93 (profundidad 32) en s1 y s2; en la 202 (profundidad 28) en s3.
- **Frontera** (primera actuación de cada rama): 56 a 58 celdas, a profundidad mediana 38–40. Por debajo de la
  frontera hay 2 083 de las 2 891 bisecciones de V2 (s1).
- **Perfil por profundidad** (s1):

  | Profundidad | V1 | V2 |
  |---|---|---|
  | ≤ 30 | 513 bisecciones; y elegida en 23–68 % | 597 bisecciones; y elegida en 22–72 % |
  | 31–40 | 151 bisecciones | 264 bisecciones; 45 % por respaldo SSR |
  | 41–60 | 226 bisecciones | 1 130 bisecciones; **92 % por respaldo SSR**; y elegida en 0 % |

  Parte del exceso de V2 ya está por encima de la frontera (597 frente a 513 bisecciones hasta la profundidad 30).
  Esa parte viene de las elecciones válidas de V2, no del umbral.
- **Primer punto factible (loup)**: aparece **al final de la búsqueda**, en la bisección 934 de 935 (V1) y en la
  2 890 de 2 891 (V2). En bearing, el número de celdas es esencialmente cuántas celdas se procesan antes de
  certificar un punto factible.
  - Esto lo hace muy sensible al orden de proceso.
  - Además, impide acotar el árbol de una variante protegida con estos registros: la parte de V2 por encima de
    la frontera **no** es una cota inferior.
- **Robustez de V1 frente al reparto** (trayectoria V1, columna `robust` del registro dual): V1 eligió y donde
  V2 habría caído al respaldo en 72 decisiones (s1) y 120 (s3). **Ninguna** de esas elecciones es robusta al
  reparto de los multiplicadores de cota: con otro reparto igualmente válido, V1 también habría caído a SSR.
  - De todas las elecciones de y de V1, solo 53 de 299 son robustas.
  - El buen comportamiento de V1 en bearing depende, en parte, de la base que devuelve SoPlex.

### G3. Trayectoria V1 (`results/g3_v1_trajectory.csv`)

V2-Guard se aparta de V1 exactamente donde V2 tiene un ganador distinto del de V1:

| Instancia | Decisiones distintas de V1 |
|---|---|
| ex2_1_* | 54–77 % |
| himmel16 | 19–20 % |
| bearing | 1 % (7 decisiones) |
| L | 0–0,1 % |

### G4. Ruido de redondeo (todas las instancias, ambas trayectorias)

Muestras crudas: las primeras 5 decisiones y una de cada 1000, con el LP y el jacobiano completos. 428 decisiones
y 5 212 filas de x.

El umbral de ruido de cada variable es `ε_j = (m+3+R)·u·w_j·S_j`, con:
- `S_j = |π_row_j| + |r_j| + Σ_i |dual_i|·mag(J_ij)`;
- `u = 2⁻⁵³`;
- `R` = filas del LP.

Es la cota de peor caso del error de redondeo de los m+2 términos del puntaje, más el error del `r_j = c_j − Aᵀπ`
que calcula SoPlex. No se ajustó con datos.

| Comprobación | Resultado |
|---|---|
| x solo lineales (V2 exacto = 0): V2 > ε | **0 de 689** filas; máximo V2/ε = 0,038 |
| x no lineales en decisiones de respaldo de V2: V2/ε | mediana 3,2·10⁶, **mínimo 4,9·10⁴** (V2 mediana 7,8·10⁻¹⁶) |
| Candidatas que el filtro original acepta y ε rechazaría (`1e-10 < V2 ≤ ε`) | **0** |
| Ganador de V2 bajo ε | 0 |
| Decisiones donde "alguna x pasa" cambia entre 1e-10 y ε | 11, **todas** decisiones de respaldo de V2 (6 en bearing, 5 en ex7_2_3 sobre la trayectoria V1) |
| Decisiones sin ninguna x no lineal sobre ε | 0 |

- Los puntajes diminutos de V2 (≈1e-13) **no son ruido**: son errores de linealización reales, de segundo
  orden.
- Entre los ceros estructurales y los valores genuinos hay una separación de más de 6 órdenes de magnitud. Las
  decisiones de la muestra no dependen de la constante elegida para ε: cualquier valor entre unas 0,04 y 5·10⁴
  veces ε da lo mismo.

### G5. Escala de y frente a x en las decisiones de la protección (bearing, filas `.var` muestreadas)

- El puntaje V2 de y es `w_y`: mediana 5,7·10⁻⁷.
- La mejor x tiene mediana 2,4·10⁻¹³.
- La razón y/mejor x es, como mínimo, 2,9·10⁴.

**Si la mejor x se acepta como candidata, el argmax elige y en el 100 %** de las 546 decisiones muestreadas.
Cualquier regla de aceptación decide, en la práctica, entre "bisecar y" y "SSR".

## 2. Lectura crítica

1. **Mecanismo de las decisiones: demostrado.**
   - V2 cae al respaldo porque ninguna x supera 1e-10, aunque sus puntajes son genuinos; y queda sola y la regla
     `k==1 && y` manda a SSR.
   - V1 se salva porque sus x tienen puntajes de primer orden, `w·|r_j|` ≈ 1e-8. No ganan, pero hacen que k sea
     ≥ 2, y entonces y gana por argmax.
   - Lo que V1 "aporta" en esas decisiones no es una clasificación de las x: es el **permiso para bisecar y**. Y
     ese permiso depende del reparto (0 de 72 y 0 de 120 elecciones robustas).
2. **Causa de la regresión en celdas: hipótesis plausible, no demostrada.**
   - El 72 % de las bisecciones de V2 está por debajo de la frontera.
   - Pero V2 también es más grande por encima, y en bearing el tamaño del árbol depende de cuándo se certifica el
     primer punto factible.
   - Solo una corrida activa puede decir si bisecar y en esas cajas recupera el desempeño de V1.
3. **Qué no resuelve ninguna regla de aceptación.** El desajuste de escala entre y (O(w)) y x (O(w²)) sigue ahí:
   una vez aceptada alguna x, y gana casi siempre en las cajas pequeñas. Que convenga bisecar y es un supuesto
   heredado del comportamiento de V1, no un resultado.

## 3. Comparación de alternativas (sin implementar)

| | V2-Guard (V2 → V1 → SSR) | V2-Guard canónico (V2 → V0 → SSR) | **V2-N** (V2 → V2 con umbral de ruido ε → SSR) |
|---|---|---|---|
| Donde V2 tiene ganador | idéntico a V2 por construcción | idéntico por construcción | idéntico por construcción (la segunda pasada solo ocurre sin ganador) |
| Decisiones de la protección en bearing (s1) | y en 1 639, x de V1 en 97, SSR en 71 | y en 1 653; siempre hay ganador | y en las 1 696 decisiones "solo y"; x de mayor no linealidad en las 111 "k==0" |
| Dependencia del reparto de SoPlex | **sí**, justo en esas decisiones | no | no |
| Prueba de "puntaje nulo" | 1e-10 absoluto (depende de unidades) | 1e-10 | `ε_j`: homogénea con el puntaje, invariante a escalar objetivo, restricciones y variables |
| Parámetros nuevos | 0 | 0 | 0 ajustables. La constante de ε sale del análisis de error y la muestra no es sensible a ella |
| Coherencia | mezcla dos criterios, uno arbitrario | mezcla dos criterios canónicos (2.º y 1.er orden) | un solo criterio; solo se corrige la prueba de cero |
| LP adicional, cambio de contractores | no / no | no / no | no / no; ε solo se calcula en el respaldo, sin costo en el resto |

**Recomendación: V2-N.** Ataca directamente el defecto identificado: un "cero" absoluto aplicado a puntajes de
segundo orden. Es canónica, no depende del reparto y no deja ninguna constante para ajustar con bearing. Conserva
V2 intacto donde V2 decide.

Lo que no hace: no fundamenta la preferencia por y. Hereda el desajuste de orden y debe medirse. V2-Guard
canónico es una alternativa razonable. V2-Guard con V1 no se recomienda, porque reintroduce el reparto
justamente en las decisiones que importan.

La propuesta de piloto está en `PROPUESTA_F4.md`: borrador, no ejecutado.

Decisión del equipo (2026-12-14): V2-N es la variante principal de F4, sin brazos V2-Guard. F4 se desarrolla en
la rama `exp/lsmear-f4`, con un prerregistro propio que reemplaza a este borrador.

## 4. Limitaciones

- No prerregistrado. Las muestras crudas son pocas: 428 decisiones, solo 6 de respaldo en bearing.
- El efecto contrafactual en celdas no se puede inferir de los registros: la trayectoria cambia en la primera
  actuación.
- En D (60 s), las trayectorias están cortadas por tiempo.
- Una sola instancia (bearing) motiva toda la propuesta.
