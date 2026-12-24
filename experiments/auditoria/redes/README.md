# Piloto: auditoría de resolvedores globales sobre redes neuronales embebidas

Línea 10.2 (auditoría con un árbitro riguroso) aplicada a la 10.7 (optimización con
modelos aprendidos). Pregunta: cuando SCIP y MAiNGO declaran "óptimo global" en un
problema que contiene una red `tanh`, ¿es correcto?, ¿el error crece con la profundidad
y los pesos?, ¿depende de la formulación?

## Diseño

* **Redes** (`scripts/generar.py`, 40 redes, 2 entradas, x ∈ [−1,1]²):
  * `rand`: 4 neuronas por capa, L = 1..4 capas, ganancia de pesos s ∈ {0,5; 1; 2; 4}, 2 semillas.
  * `styb`, `trid`: MLP entrenado como sustituto de styblinski/trid (8 neuronas, L = 1..4), igual que P1.
* **Problemas:** `min` = minimizar NN(x); `ctr` = minimizar x₁+x₂ s.a. NN(x) ≤ q (q = cuantil 20 %).
  80 instancias.
* **Resolvedores** (`scripts/resolver.py`, 30 s): SCIP 10.0, MAiNGO 0.10.3 y Gurobi 14, cada uno en
  * espacio reducido (`red`: la red como una expresión) y
  * espacio completo (`full`: una variable por neurona y una igualdad z = tanh(a), como OMLT).
  Tolerancias de factibilidad por defecto (10⁻⁶); brechas de optimalidad 10⁻⁹.
  SCIP no tiene `tanh` nativa: se escribe 1 − 2/(exp(2a)+1).
* **Árbitro:** IbexOpt (`--relax both`, precisión 10⁻⁸, espacio reducido; `--loup ipoptxn` en `ctr`).
  Su cota inferior se verificó con una grilla de 2001×2001 evaluada en float64
  (`scripts/verificar_arbitro.py`) y con un segundo IbexOpt solo con X-Taylor.
* **Métricas** (`scripts/analizar.py`): `bajo` = cota certificada − óptimo declarado
  (> 0: declara algo imposible); `viol` = NN(x_rep) − q, violación real de la restricción
  en el punto reportado.

## Resultados

### 1. El árbitro tenía un error: la relajación afín de `tanh` no era rigurosa

En `rand_L1_s1_r2_ctr` IbexOpt declaró cota inferior −1,233603, pero x = (−1; −0,23687)
es factible (margen 1,5·10⁻⁴, verificado con 50 dígitos) y vale −1,23687. Con
`--relax xtaylor` IbexOpt da −1,236995, igual que SCIP y MAiNGO.

Causa (`src/affine/arithmetic/ibex_AffineMain.h`, `Atanh`): para acotar el error de la
aproximación lineal se busca el punto interior con tanh′(u) = α, pero el código resuelve
`cosh(u) = −2/α − 1` (siempre < −1 → `acosh` vacío) en vez de `cosh(u) = 1/√α`.
El error se mide solo en los extremos y se subestima en intervalos asimétricos
(en [−2, 1]: declara 0,246, el real es 0,268). Parche: `afin-tanh.patch`.

| IbexOpt | completas | nodos (media geom. de 1+n) | t mediano | cota > mejor solución conocida |
|---|---|---|---|---|
| `both` con el error | 80/80 | 17,8 | 0,0075 s | 1 |
| `xtaylor` | 80/80 | 28,4 | 0,0112 s | 0 |
| `both` corregido | 80/80 | 15,2 | 0,0072 s | 0 |

Con el parche: 0/80 inconsistencias contra la grilla. Todo lo que sigue usa el árbitro corregido.

**Consecuencia para P1:** P1 usó la relajación afín en las 44 redes. Hay que repetir
sus corridas con el parche: pueden haberse podado cajas que no se debían.

### 2. Los resolvedores declaran "óptimo global" con errores mucho mayores que su tolerancia

| resolvedor | declara óptimo | bajo > 10⁻⁶ | máx bajo | viol > 10⁻⁶ | máx viol | t mediano |
|---|---|---|---|---|---|---|
| SCIP reducido | 63/80 | 12 | 6,4·10⁻³ | 0 | 1,0·10⁻⁶ | 0,38 s |
| SCIP completo | 74/80 | 37 | 3,0·10⁻³ | 16 | 6,0·10⁻⁵ | 0,40 s |
| MAiNGO reducido | 79/80 | 20 | 6,2·10⁻³ | 11 | 2,0·10⁻⁶ | 0,02 s |
| MAiNGO completo | 33/80 | 19 | 1,2·10⁻² | 29 | 1,2·10⁻⁴ | 30 s (límite) |

(Las columnas `bajo` y `viol` cuentan solo las corridas que declaran óptimo global; los máximos incluyen todas.)

Aparecen **dos mecanismos distintos**:

* **Condicionamiento (ambas formulaciones).** El punto viola la restricción solo
  10⁻⁶ (dentro de la tolerancia), pero la restricción es casi plana y el objetivo mejora
  mucho más. Peor caso: `rand_L4_s4_r2_ctr`, SCIP y MAiNGO declaran −1,46257 cuando el
  óptimo certificado es −1,45621: un error de 6,4·10⁻³, unas 6 000 veces la tolerancia.
  Es el mismo fenómeno que el ejemplo de juguete x² ≤ 10⁻¹², ahora dentro de una red.
* **Amplificación por capas (solo espacio completo).** En espacio reducido la violación
  real de la restricción nunca pasa de ~10⁻⁶. En espacio completo cada igualdad
  z = tanh(a) puede violarse 10⁻⁶ y los errores se propagan: la restricción de la red
  queda violada hasta 6·10⁻⁵ en corridas que declaran óptimo (SCIP), 60× la tolerancia; MAiNGO llega a 1,2·10⁻⁴, pero en corridas que no terminaron.
  * En las redes **entrenadas** pasa siempre: 7/7 corridas `ctr` de SCIP completo violan
    > 10⁻⁶ (mediana 2·10⁻⁵), y 5/5 corridas `min` declaran un mínimo 0,8–2,7·10⁻⁵ por debajo del
    certificado. En espacio reducido ninguna pasa de 2·10⁻⁶.
  * La violación crece con la cota de amplificación Σ_k Π‖W‖ (Spearman ρ = +0,54,
    p < 0,001 en SCIP completo; ρ = +0,28 y +0,19, no significativos, en reducido).
  * La cota teórica es muy holgada: llega a 2 281 en `styb_L3`, mientras el factor observado es ~60.

### 3. Velocidad (la pregunta original de la 10.7)

En estas redes chicas IbexOpt (afín corregida) resuelve todo a 10⁻⁸ con mediana 0,007 s
(máx. 0,35 s), frente a 0,02 s de MAiNGO reducido y 0,38 s de SCIP reducido
(17/80 sin terminar en 30 s; desventaja por no tener `tanh` nativa). MAiNGO en espacio
completo no termina en 47/80. Confirma, a escala chica, que el espacio reducido es lo que conviene.

### 4. Gurobi (agregado después)

Gurobi 14 con la licencia restringida que trae `pip install gurobipy` (≤ 2 000 variables y
restricciones), `tanh` nativa, `FeasibilityTol` por defecto (10⁻⁶), brecha 10⁻⁹.

| piloto (80) | declara óptimo | bajo > 10⁻⁶ | máx bajo | viol > 10⁻⁶ | máx viol | t mediano |
|---|---|---|---|---|---|---|
| Gurobi reducido | 76/76 | 19 | 7,5·10⁻⁵ | 7 | 1,6·10⁻⁵ | 0,05 s |
| Gurobi completo | 80/80 | 25 | 5,1·10⁻⁵ | 11 | 2,1·10⁻⁵ | 0,04 s |

* Gurobi linealiza por dentro (una variable auxiliar por operación), así que su "espacio
  reducido" se comporta como espacio completo: también amplifica (ρ = +0,35 en reducido, +0,56 en completo).
* En espacio reducido Gurobi expande la red como árbol, sin compartir subexpresiones: las
  redes de 4×8 superan el límite de la licencia (4 instancias del piloto, 16 de escala:
  `limite_licencia`).

### 5. Separación de mecanismos (`scripts/mecanismos.py`)

En los problemas `ctr`, el error en el objetivo se descompone como

  bajo ≈ λ · viol,   λ = ‖c_F‖ / ‖∇NN_F‖ (condicionamiento),   viol = 10⁻⁶ · A (A: amplificación)

La relación se cumple: bajo / (λ·viol) tiene mediana 0,99 [p10–p90: 0,81–1,00] en el piloto
(92 casos) y 0,96 [0,48–0,99] en escala (50 casos).

| A = viol / 10⁻⁶ en `ctr` que declaran óptimo | piloto: mediana / p90 / máx | escala: mediana / p90 / máx |
|---|---|---|
| SCIP reducido | 0,09 / 1,0 / 1,0 | 0,00 / 0,2 / 0,3 |
| MAiNGO reducido | 0,97 / 1,0 / 2,0 | 1,01 / 1,5 / 2,4 |
| SCIP completo | 0,53 / 20 / 60 | 0,02 / 34 / 80 |
| Gurobi reducido | 0,01 / 1,8 / 16 | 0,57 / 37 / 76 |
| Gurobi completo | 0,04 / 13 / 21 | **5,0 / 76 / 213** |

λ tiene mediana ~12–18 en el piloto (máx ~6 400, la restricción casi plana) y ~2 en escala.

### 6. Escala (`instancias_escala/`, 64 instancias, 60 s)

d ∈ {4, 6} entradas, w ∈ {8, 16}, L ∈ {2, 3}; `rand` (s ∈ {1, 4}) y `styb`/`trid` entrenadas.
Árbitro verificado con 2·10⁶ puntos aleatorios + búsqueda local: 0/64 inconsistencias
(es una verificación más débil que la grilla; IbexOpt terminó 48/64, en el resto se usa su cota al cortar).

* **La amplificación crece con el tamaño.** Gurobi completo declara óptimo en 53/64 y en
  las redes entrenadas `ctr` viola la red en 14/15 casos, hasta 2,1·10⁻⁴ (**213× la
  tolerancia**; `styb_d4_w16_L3_ctr`). Spearman con la cota de amplificación: ρ = +0,75
  (p < 0,001). SCIP completo llega a 80×. En espacio reducido SCIP y MAiNGO no pasan de 2,4×.
* **Velocidad (terminadas / tiempo mediano):**

| | d = 4 | d = 6 |
|---|---|---|
| IbexOpt | 29/32, 2,7 s | 19/32, 28 s |
| MAiNGO reducido | 30/32, 1,2 s | 21/32, 9,3 s |
| Gurobi completo | 26/32, 1,8 s | 27/32, 1,3 s |
| Gurobi reducido | 21/32, 2,0 s | 19/32, 2,6 s |
| SCIP reducido / completo | 4/32, 6/32 | 4/32, 7/32 |
| MAiNGO completo | 2/32 | 4/32 |

  Al escalar, MAiNGO reducido es 2–3× más rápido que IbexOpt, y Gurobi es el más rápido
  en d = 6, pero con las violaciones de arriba. SCIP sufre por no tener `tanh` nativa.

### 7. BARON, Couenne y Gurobi vía AMPL (corrida en un computador propio)

BARON 25.12, Couenne y Gurobi 14 como drivers de AMPL (`ampl-<solver>`), con brecha 10⁻⁹,
tolerancias de factibilidad por defecto; Gurobi forzado a óptimo global
(`alg:optimalitytarget=0`) y funciones exactas (`pre:funcnonlinear=1`). `tanh` escrita como
1 − 2/(exp(2a)+1). Piloto: 30 s; escala: 60 s; 2 corridas en paralelo. Resultados:
`resultados/corridas_local.jsonl`, `corridas_escala_local.jsonl`; resúmenes `resumen_local.txt`,
`resumen_escala_local.txt`, `mecanismos_escala_local.txt`.

**Amplificación A = viol/10⁻⁶ (máximo en corridas que declaran óptimo):**

| solver | piloto reducido | piloto completo | escala reducido | escala completo |
|---|---|---|---|---|
| BARON | 1,0 | 13 | 0,6 | 0 |
| Couenne | 62 | 92 | 74 | 49 |
| Gurobi vía AMPL | 50 | 50 | **265** | 192 |

* **BARON** es el único de los nuevos que, en espacio reducido, respeta la tolerancia (A ≤ 1),
  como SCIP y MAiNGO. Pero en escala declara óptimo solo 7–8/64 dentro de 60 s.
* **Couenne y Gurobi vía AMPL amplifican también en espacio reducido**: reescriben la red con
  variables auxiliares (el registro de Gurobi muestra que AMPL lleva el modelo de 2 a 132
  variables). La amplificación crece con la cota Σ Π‖W‖ (Spearman ρ ≈ +0,65 en ambos).
* **Gurobi** declara "Optimal solution found (tolerance 1e-09)" en las redes entrenadas `ctr`
  de escala con la red violada en 13/14 casos, hasta 2,6·10⁻⁴; en `min`, el óptimo declarado
  queda hasta 1,6·10⁻⁴ bajo el certificado.
* **Condicionamiento:** en `rand_L4_s4_r2_ctr` BARON y Couenne también declaran un óptimo
  ~4·10⁻³ bajo el certificado con violación < 10⁻⁶. La descomposición bajo ≈ λ·viol se
  mantiene (mediana 0,96 en escala con todos los solvers).
* **Error de tipo C (Couenne):** en `rand_d6_w16_L3_s4_ctr` Couenne declara el problema
  **infactible** en ambas formulaciones; es holgadamente factible (20 % de la caja; el óptimo
  (−1,…,−1) cumple con margen 0,61, verificado con 40 dígitos; IbexOpt certifica −6). Posible
  causa: propagación de cotas de `exp` con pesos grandes (escala 4); sigue siendo un veredicto
  falso sobre el modelo entregado. Además, Couenne terminó sin salida en `styb_d4_w16_L2_ctr`.
* **Limitación:** Couenne no informa su objetivo en el mensaje final; en `min` reducido se usa el
  valor recalculado en su punto (no se puede medir el declarado).

**Velocidad en escala (terminadas de 32 / tiempo mediano, límite 60 s).** Ojo: IbexOpt, MAiNGO y
Gurobi (gurobipy) corrieron en el servidor y los solvers vía AMPL en otro computador.

| | d = 4 | d = 6 |
|---|---|---|
| IbexOpt | 29, 2,7 s | 19, 28 s |
| MAiNGO reducido | 30, 1,2 s | 21, 9,3 s |
| Gurobi (gurobipy) completo | 26, 1,8 s | 27, 1,3 s |
| Gurobi vía AMPL reducido / completo | 24 / 24 | 25 / 26 |
| BARON reducido / completo | 3 / 3 | 5 / 4 |
| Couenne reducido / completo | 3 / 5 | 6 / 6 |

### 8. Métricas adicionales (`scripts/metricas_extra.py`, sin corridas nuevas)

IbexOpt da [lb, ub] con lb ≤ f* ≤ ub. **ub** es el valor de un punto con factibilidad verificada
(lado confiable); **lb** depende de que no se haya podado mal (lado frágil). B1 y B2 usan solo ub.

* **B1 — cota dual inválida** (declara óptimo y su cota dual > ub): la prueba de optimalidad del
  solver es falsa, aunque lb estuviera mal.
  * SCIP completo, `rand_d4_w16_L3_s4_ctr`: dual = −2,3577 > ub = −2,5109 (**0,153**).
  * MAiNGO reducido: 25 casos, casi todos en `min` (sin restricciones), de 10⁻⁸ a 1,4·10⁻⁶. Su cota
    inferior no es rigurosa a ese nivel (relajaciones en punto flotante, sin redondeo dirigido).
  * Gurobi reducido: 2 casos de 3,6·10⁻⁹ (ruido numérico).
* **Falso óptimo global (tipo C), verificado sin Ibex:** en `rand_d4_w16_L3_s4_ctr`, SCIP completo
  declara óptimo −2,3577 y Couenne completo −1,9600; el punto x_SCIP-red + 10⁻⁶ cumple la
  restricción con margen 4,7·10⁻⁷ (40 dígitos) y vale −2,5108846. Errores ≥ **0,153** y ≥ **0,551**
  (6 % y 22 %). Ambos en espacio completo; en reducido SCIP encuentra el óptimo. En total, 8
  corridas declaran óptimo con un valor > 10⁻⁶ peor que ub; solo estas 2 superan 10⁻⁴.
* **B2 — pérdida real** f(x_rep) − ub en corridas que declaran óptimo con punto realmente
  factible: Gurobi (ambas interfaces) pierde > 10⁻⁶ en 5–9 casos por configuración, hasta
  8,1·10⁻⁵, todos en `min`. Es un error doble: declara un valor mejor que el posible y entrega
  un punto peor que el óptimo. BARON, MAiNGO, SCIP reducido y Couenne reducido: ≤ 1,4·10⁻⁶.
* **A4 — signo de la violación** (`ctr`): solo ~25 % de los puntos devueltos son realmente
  factibles; el resto viola por arriba. En espacio reducido SCIP y BARON nunca pasan la tolerancia
  y se acumulan bajo ella (BARON reducido, piloto: 17/40 entre ½ tol y tol): **aprovechan el
  margen de forma sistemática**, no es ruido. En espacio completo, Gurobi y Couenne, muchas > tol.
* **A5 — saturación:** no explica el condicionamiento. Spearman entre fracción de neuronas
  saturadas y λ: +0,07 (n.s.) en el piloto y −0,65 en escala (signo opuesto al esperado). λ
  depende del gradiente en el punto de la frontera, más ligado a los pesos que a la saturación.
  Hipótesis descartada en esta forma.

### 9. Causas: el falso óptimo de SCIP y la forma de escribir `tanh`

**Falso óptimo de SCIP** (`scripts/caso_scip.py`, `resultados/caso_scip.txt`;
`rand_d4_w16_L3_s4_ctr`, espacio completo, 120 s). Con los parámetros por defecto, SCIP
declara −2,3577 en el nodo raíz (1 nodo, dual = primal). El óptimo verificado es −2,5109.

| variante | resultado |
|---|---|
| defecto; tolerancia de factibilidad 10⁻⁹; sin presolve; sin separación; semilla 1 | **falso óptimo −2,3577** |
| permutación de variables; sin `nlhdlr convex`; sin `nlhdlr concave` | óptimo correcto −2,5109 |
| sin heurísticas; sin propagación; sin OBBT; sin `pseudoobj`; semilla 2 | no cierra en 60–120 s (dual ≈ −4) |
| corte explícito `sum x ≤ c`, c ∈ [−2,50, −2,3577] | óptimo correcto −2,5109 |

Qué está establecido:
* No es un problema de tolerancia: con 10⁻⁹ el error se repite.
* Es un error de la **prueba de optimalidad**: la cota dual −2,3577 es inválida (B1).
* El error requiere los manejadores de no linealidad `convex` y `concave`, que construyen las
  relajaciones de las tanh. Al apagar cualquiera de ellos desaparece.
* La raíz se cierra porque OBBT/`pseudoobj` aprietan cotas usando esas relajaciones. Sin ellos
  no se cierra, ni bien ni mal.
* Depende del camino de búsqueda: con otra permutación, o con un corte que excluya la
  solución −2,3577, SCIP encuentra el óptimo.

Hipótesis, sin aislar: tras hallar la solución −2,3577, alguna relajación de los manejadores
`convex`/`concave` deja fuera la región del óptimo verdadero. La poda se hace al apretar cotas.
No se identificó qué estimador falla. Haría falta depurar SCIP o reportarlo a sus
desarrolladores con esta instancia. Lo de Couenne en el mismo caso debe reproducirse aparte,
con su registro en el computador propio.

**Control A2: tanh nativa vs `1 − 2/(exp(2a)+1)` en Gurobi** (`scripts/control_a2.py`,
`resultados/control_a2.txt`; mismo resolvedor y opciones, `AUD_TANH=exp`). Las cifras son
A máx: la violación máxima en `ctr` en unidades de 10⁻⁶, en corridas que declaran óptimo.

| | piloto red | piloto full | escala red | escala full |
|---|---|---|---|---|
| gurobipy, tanh nativa | 16 | 21 | 76 | 213 |
| gurobipy, forma exp | 38 | 50 | 76 | 307 |
| Gurobi vía AMPL (forma exp; sección 7) | 50 | 50 | 265 | 192 |

* Escribir tanh con exp **sube la amplificación** en 3 de 4 configuraciones, hasta ×2,4. Con el
  mismo modelo, la expresión cambia la reformulación interna, y la tolerancia se cumple sobre
  más variables auxiliares.
* Gran parte de la diferencia entre Gurobi-AMPL y gurobipy se explica por la forma de tanh, no
  por el driver. El piloto completo da 50 en ambos. En "red", el driver AMPL aplana a espacio
  completo (sección 7), por eso se acerca a los valores de "full".
* Con la forma exp hay más estados SUBOPTIMAL (13) en escala red (4 → 7). Un caso `min` queda
  1,2·10⁻⁴ peor que ub (`styb_d4_w8_L3_min`); con tanh nativa, ninguno.
* Consecuencia para la comparación: parte de la amplificación de Couenne (y de Gurobi-AMPL) viene de la
  forma exp que se les entrega, no solo del resolvedor. Una comparación justa entre resolvedores
  debe fijar la misma expresión o reportarla.

### 10. Barrido de tolerancia de factibilidad δ (`scripts/barrido_tol.py`, `resultados/barrido_tol.txt`)

δ = 10⁻⁶ es el valor por defecto de los tres resolvedores (corridas base). El piloto se probó con
10⁻⁷, 10⁻⁸ y 10⁻⁹ (30 s) y escala con 10⁻⁹ (60 s). Variables: `AUD_FEASTOL` → SCIP
`numerics/feastol`, Gurobi `FeasibilityTol`, MAiNGO `deltaIneq`/`deltaEq`. Las cifras son de
corridas que declaran óptimo.

| piloto | δ | declara óptimo | viol máx / δ | bajo máx |
|---|---|---|---|---|
| SCIP red | 10⁻⁶ → 10⁻⁹ | 63 → 49 | 1 → 3,9 | 6,4·10⁻³ → 5,8·10⁻⁶ |
| SCIP full | 10⁻⁶ → 10⁻⁹ | 74 → 44 | 60 → 3,9 | 3,0·10⁻³ → 6,2·10⁻⁶ |
| Gurobi red | 10⁻⁶ → 10⁻⁹ | 76 → 76 | 16 → 1,4 | 7,5·10⁻⁵ → 1,2·10⁻⁸ |
| Gurobi full | 10⁻⁶ → 10⁻⁹ | 80 → 79 | 21 → 15 | 5,1·10⁻⁵ → 5,7·10⁻⁸ |
| MAiNGO red | 10⁻⁶ → 10⁻⁹ | 79 → 80 | 2 → **963** | 6,2·10⁻³ → 6,8·10⁻⁷ |

* **El error por condicionamiento (tipo A) es la tolerancia explotada.** "bajo" baja casi en
  proporción a δ: 10⁻⁶ → 10⁻⁹ lo reduce unas 1000 veces en SCIP. Con δ más chico desaparece. El
  costo es resolver menos: SCIP declara óptimo en 49 instancias en vez de 63 (red) y en 44 en vez
  de 74 (full). El tiempo mediano de SCIP full sube de 0,4 a 9 s.
* **La amplificación (tipo B) en espacio completo es estructural en Gurobi:** viol/δ se mantiene
  en 15–21 en el piloto y en 110–213 en escala, para todo δ. Es un factor de la reformulación, no
  de la tolerancia. En SCIP full baja de 60 a 4, pero con menos instancias resueltas.
* **MAiNGO no respeta δ < 10⁻⁶.** La violación máxima se queda en ~10⁻⁶ aunque se pida 10⁻⁹. En
  `styb_L3_ctr` es 9,6·10⁻⁷ con `deltaIneq` = 10⁻⁹, 10⁻¹⁰ y 10⁻¹² (verificado aparte). Su
  tolerancia efectiva tiene un piso que no controla ese parámetro. La causa probable es la
  tolerancia del resolvedor local del cálculo de cotas superiores, no confirmada.
* **Bajar δ genera falsos óptimos nuevos (tipo C)**, verificados sin Ibex con
  `scripts/verificar_punto.py`. Este script repara un punto devuelto hasta factibilidad estricta,
  evaluado con mpmath a 40 dígitos.
  * SCIP red, `rand_d6_w8_L3_s4_ctr`, δ = 10⁻⁹: declara óptimo −4,0492 (dual = primal). Un punto
    con margen 4·10⁻⁶ vale −4,98417: error 0,935 (19 %). Con δ = 10⁻⁶ SCIP no terminaba (60 s).
    Gurobi, MAiNGO, Couenne, BARON e Ibex coinciden en −4,98417.
  * MAiNGO red, `rand_L4_s4_r2_ctr`, δ = 10⁻⁸ y 10⁻⁹: declara −1,456138 y −1,456080. El punto
    (−1, −0,4562099132) es estrictamente factible (margen 2,5·10⁻¹³ a 40 dígitos) y vale
    −1,4562099. La cota dual de MAiNGO es inválida en 7·10⁻⁵ y 1,3·10⁻⁴, y empeora al
    bajar δ.
  * El falso óptimo de SCIP full en `rand_d4_w16_L3_s4_ctr` (sección 9) se mantiene con δ = 10⁻⁹.
* **Lectura:** pedir más precisión no hace más confiable al resolvedor. Cambia qué error aparece:
  menos condicionamiento, a cambio de más casos sin resolver y, en SCIP y MAiNGO, falsos óptimos
  que con δ por defecto no aparecían. SCIP avisa que sin GMP no puede bajar ciertas tolerancias
  internas de 10⁻¹⁰.

### 11. Estabilidad entre semillas (`scripts/semillas.py`, `resultados/semillas.txt`)

Escala, 32 instancias `ctr`, 60 s, δ por defecto. Semilla 0 = corrida base; semillas 1–3 con
`AUD_SEMILLA` (SCIP `randomization/randomseedshift`, Gurobi `Seed`).

| | declara óptimo (de 128) | veredicto cambia según semilla | óptimos contradictorios | falso óptimo (> 10⁻⁴ peor que ub) |
|---|---|---|---|---|
| SCIP red | 32 | 3 instancias | 0 | 0 |
| SCIP full | 48 | 5 instancias | 1 | 3 corridas en 2 instancias |
| Gurobi full | 116 | 0 | 0 | 0 |

* **Contradicción interna, sin árbitro:** en `rand_d4_w16_L3_s4_ctr`, SCIP full declara "óptimo
  global" −2,3577 con las semillas 0 y 1, y −2,5109 con la 3. Ambos no pueden ser óptimos.
* **Segundo falso óptimo con δ por defecto:** SCIP full, semilla 3, `rand_d6_w8_L3_s4_ctr`,
  declara −4,2525. Un punto verificado (sección 10) vale −4,98417: error 0,73 (15 %). Es la misma
  instancia donde SCIP red falla con δ = 10⁻⁹. Con las otras semillas SCIP no termina en 60 s.
* Los dos falsos óptimos de SCIP aparecen en redes aleatorias con ganancia s = 4 y 3 capas: pesos
  grandes, funciones muy empinadas.
* **Consecuencia metodológica:** con una sola semilla se habría visto 1 de 2 casos. La tasa de
  falsos óptimos de SCIP en este conjunto es baja (3 de 80 declaraciones en full), pero no es
  nula ni estable. Una auditoría debe correr varias semillas.

### 12. Couenne en detalle (`scripts/couenne_detalle.py`; en curso)

El script llama al ejecutable `couenne` directamente: escribe el `.nl` con nombres simbólicos y
un `couenne.opt` por corrida, y lee el `.sol` a mano. El registro completo se guarda comprimido
en `resultados/<salida>_logs/`. Una caída queda registrada con su código de salida. Cada fila
guarda la versión del ejecutable.

| etapa | qué prueba | corridas |
|---|---|---|
| E1 | Reproducir las 3 anomalías y 5 controles con registro detallado; 2 repeticiones; 120 s | 16 |
| E2 | Apagar una componente por vez (FBBT, OBBT, ABT, RCBT, FBBT en ramificación, heurística local) y `feas_tolerance` 10⁻⁶/10⁻⁷/10⁻⁹ | 45 |
| E3 | Escritura de tanh: f1 = 1−2/(e^{2a}+1) (la usada), f2 = 2/(1+e^{−2a})−1, f3 = (e^{2a}−1)/(e^{2a}+1) | 16 |
| E4 | Semillas (`random_generator_seed` 1–3) y permutaciones del modelo (orden de entradas y neuronas, 1–3); piloto `ctr` 30 s y casos 120 s | 510 |
| E5 | Misma tolerancia nominal que los demás (`feas_tolerance` 10⁻⁶) en todo `ctr`: piloto 30 s, escala 60 s | 144 |

Las 3 anomalías son: falso infactible en `rand_d6_w16_L3_s4_ctr` (red y full), falso óptimo
−1,96 en `rand_d4_w16_L3_s4_ctr` full y caída en `styb_d4_w16_L2_ctr` red. Los controles son el
mismo problema en la otra formulación, `rand_d6_w8_L3_s4_ctr` (falso óptimo de SCIP) y
`rand_L4_s4_r2_ctr` (mal condicionado).

Hallazgos previos a correr en el computador propio:
* **La tolerancia por defecto de Couenne es 10⁻⁵** (`feas_tolerance`, según el código fuente),
  diez veces más laxa que la de SCIP, Gurobi, BARON y MAiNGO (10⁻⁶). Las corridas de la
  sección 7 la usaron. En sus propias unidades, la amplificación de Couenne de 49–92 veces 10⁻⁶
  equivale a 5–9 veces su tolerancia. E5 lo compara a igual tolerancia nominal.
* **Caída por lectura de nombres (corregida en el script).** La primera corrida de E1–E3 en el
  computador propio abortó en todas las instancias de escala (SIGABRT, 0 s), con
  `BonColReader.cpp:56: Assertion 'i==indices_[names_[i].c_str()]' failed`. Si junto al `.nl` hay
  un `.col` con los nombres, Bonmin los lee y guarda punteros a strings de un `std::vector` que
  se realoja al crecer. Esos punteros quedan colgando, y la compilación de AMPL tiene los `assert`
  activos. Es un error de Bonmin, no de la red ni del modelo. El script ahora borra `.col`/`.row`
  antes de llamar a Couenne. Esas corridas se descartaron. Las corridas de la sección 7 (vía Pyomo,
  sin nombres) no estaban afectadas.
* **Una opción desconocida en `couenne.opt` hace abortar a Couenne** (`IpoptException`, código
  134). `couenne_detalle.py version` prueba cada opción antes de correr.
* **Compilación de referencia en el servidor:** Couenne 0.5 compilado desde el código fuente
  (rama stable/0.5; Bonmin 1.8, Cbc 2.10, Ipopt 3.14, MUMPS 5.9.2). El E1 en el servidor
  (`resultados/couenne_detalle_servidor.jsonl`) **no reproduce ninguna de las 3 anomalías**:
  * resuelve `rand_d6_w16_L3_s4_ctr` (−6, el óptimo) en 0,2 s;
  * en `rand_d4_w16_L3_s4_ctr` full llega al límite sin declarar un óptimo falso;
  * no se cae en `styb_d4_w16_L2_ctr`.

  Las anomalías dependen de la compilación de AMPL o del sistema. Por eso E1–E5 deben correrse
  con el Couenne de AMPL.
* **En la compilación del servidor**, `rand_L4_s4_r2_ctr` red declara óptimo −1,5495 con un
  punto que viola 1,9·10⁻⁵, casi el doble de su propia tolerancia. Es 0,093 (6 %) mejor que lo
  posible: el óptimo verificado es −1,4562. Es un error tipo A/B grande, con la tolerancia por
  defecto.

**Resultados E1–E3 con el Couenne de AMPL (0.5.8; `resultados/couenne_detalle.jsonl`, 77 corridas).**
Cada caso se repitió 2 veces y dio lo mismo: el comportamiento es determinista.

| caso | f1 (por defecto) | variantes que lo cambian | f2 / f3 |
|---|---|---|---|
| `rand_d6_w16_L3_s4_ctr` red y full | **falso infactible** (óptimo −6) | sin FBBT o sin heurística local → óptimo −6; la tolerancia no influye | correcto / correcto |
| `rand_d4_w16_L3_s4_ctr` full | **falso óptimo −1,960** (real −2,511) | sin FBBT → falso óptimo −2,3577 (el mismo valor falso de SCIP); tolerancia 10⁻⁹ → falso infactible (cota −2,001); sin heurística local → límite sin punto | falso −1,920 / falso −2,3577 |
| `rand_d4_w16_L3_s4_ctr` red | límite, con el óptimo como mejor punto | sin FBBT, sin OBBT o sin RCBT → óptimo correcto −2,511 en 4–6 s | límite / límite |
| `rand_d6_w8_L3_s4_ctr` full | límite (−4,984) | — | límite / **falso óptimo −3,914** (error 1,07, 21 %) |
| `styb_d4_w16_L2_ctr` red | límite; **la caída anterior no se reproduce** | — | límite / límite |
| `rand_L4_s4_r2_ctr` red | óptimo −1,46007, violación 6·10⁻⁷ | — | violación 4,4·10⁻⁷ / 1·10⁻⁸ |

La caída de `styb` ocurrió leyendo la salida vía Pyomo (`JSONDecodeError`). Con el lector propio
no aparece. Lo más probable es que fuera de esa lectura y no de Couenne, aunque no está
confirmado.

**Mecanismo del falso infactible (registros de E1, `couenne_detalle_logs/`):**
1. Antes del branch-and-bound, la heurística local (Ipopt) encuentra −6,0000001, en la esquina
   x = −1, que es el mínimo de sum x en la caja. Couenne fija la cota de corte en −6.
2. Con ese corte, la relajación lineal de la raíz no tiene ningún punto *mejor* que −6, así que
   Clp la declara infactible. Esto es correcto: −6 es el óptimo.
3. Ese punto no se le entregó al árbol de Cbc. Cbc ve "raíz infactible y sin incumbente" y
   termina "infactible". Couenne transmite ese estado: el `.sol` dice `Infeasible problem`
   (código 220).
4. Mientras tanto, el mismo registro informa cota inferior = cota superior = −6, y el `.sol` trae
   el punto óptimo.

**El error está en el estado informado, no en la búsqueda.** Con f2, la heurística "Couenne
Rounding NLP" registra −6 *dentro* de Cbc, que entonces termina con "best objective −6", y el
estado es óptimo. Sin FBBT o sin heurística local, el orden de los eventos cambia y tampoco
falla. En la compilación del servidor tampoco falla.

**Mecanismo de los falsos óptimos:** en la raíz, la cota inferior es mejor que el valor declarado
(−2,71 en `rand_d4_w16_L3_s4_ctr` full; −6 en `rand_d6_w8_L3_s4_ctr` f3). Después de 2–6 nodos,
Cbc termina con cota igual al incumbente: **podó como infactibles nodos que contienen el óptimo
verdadero.** La poda viene de la relajación lineal (Clp "Primal infeasible"). Persiste sin OBBT,
sin ABT, sin RCBT y sin FBBT en ramificación, de modo que no la causa un apriete de cotas sino
los cortes de linealización. Hipótesis, no aislada: cortes inválidos en punto flotante para
`exp` y cocientes con rangos amplios. En las redes con ganancia 4, el argumento 2a llega a
decenas y e^{2a} a ~10³⁰; en la raíz se ven infactibilidades duales de 4·10¹¹.

**Lectura:**
* **"Infactible" en Couenne no es un veredicto confiable por sí solo.** Hay que contrastarlo con
  las cotas del registro y con el punto del `.sol`.
* **Los falsos óptimos son reproducibles y no dependen de la tolerancia.** Aparecen en redes con
  pesos grandes, casi siempre en espacio completo.
* **El resultado depende de escrituras equivalentes de tanh y de la compilación.** Ninguna
  escritura es segura: cada una falla en un caso distinto. Una comparación entre solvers debe
  fijar la formulación (estándar común, pendiente) y no atribuir al "solver" lo que es de la
  escritura o de la compilación.

**E4 y E5 con el Couenne de AMPL** (`scripts/couenne_e45.py`, `resultados/couenne_e45.txt`):
* **Semilla y orden del modelo.** `random_generator_seed` casi no cambia nada. Permutar el orden
  de entradas y neuronas, que da un modelo equivalente, sí cambia el resultado:
  * El falso infactible de `rand_d6_w16_L3_s4_ctr` se repite en las 12 variantes (red y full ×
    3 semillas y 3 permutaciones).
  * El falso óptimo de `rand_d4_w16_L3_s4_ctr` full aparece en 5 de 6 variantes (−1,960 o −2,3577).
  * **Falsos óptimos nuevos, solo bajo permutación y en espacio reducido:**
    `rand_d4_w16_L3_s4_ctr` p2 declara −1,920 (real −2,511), y `styb_d4_w16_L2_ctr` p2 declara
    −2,071 (real −3,074: error 1,0, 33 %). Esta última es una **red entrenada**, no aleatoria.
    El espacio reducido tampoco está a salvo.
* **Tolerancia propia (piloto, por defecto 10⁻⁵):** 140 de 444 óptimos declarados violan más que
  la propia tolerancia de Couenne, hasta 18,5 veces.
* **E5, todo `ctr` con `feas_tolerance` 10⁻⁶:**
  * los falsos veredictos persisten (falso infactible en `rand_d6_w16_L3_s4_ctr` red y full; falso
    óptimo en `rand_d4_w16_L3_s4_ctr` full);
  * 12 de 94 óptimos declarados violan más de 10⁻⁶, hasta 22 veces (`trid_d6_w8_L3_ctr`, entrenada);
  * en escala, 43 de 64 corridas llegan al límite de 60 s.
  * Bajar la tolerancia no hace que Couenne la respete. El exceso viene de la reformulación con
    auxiliares (tipo B), como en Gurobi.


### 13. Estándar de formulación y protocolo común (`scripts/estandar.py`, `estandar/`; v1, en curso)

Objetivo: comparar resolvedores sobre **los mismos bytes**, con el mismo protocolo y el mismo
criterio de juicio, para no atribuirle al resolvedor lo que es de la escritura, de la interfaz o
de la compilación.

* **Modelos:** un archivo AMPL `.nl` por (instancia, formulación, escritura), generado una vez y
  versionado comprimido en `estandar/modelos/` con su sha256 en `estandar/manifiesto.csv`: 864
  modelos, 8 MB. `estandar.py comprobar` verifica los bytes en cualquier máquina. Los nombres de
  las variables van en `.nombres`, no en `.col`, para evitar el error de Bonmin de la sección 12.
* **Formulación:**
  * `red` = espacio reducido como DAG: cada neurona es una expresión compartida (variable
    definida del `.nl`).
  * `full` = una variable y una igualdad por neurona.
  * Hasta ahora, el "reducido" vía AMPL/Pyomo se escribía como árbol: cada neurona se repetía en
    cada uso (986 KB frente a 21 KB en `rand_d6_w16_L3_s4_ctr`). Los resolvedores lo detectan en
    parte; Couenne crea 242 auxiliares en red y 290 en full. Igual es una diferencia que el
    estándar fija.
* **Escritura de tanh como factor obligatorio** (f1, f2, f3; todas con `exp`). No hay `tanh`
  nativa común: el lector `.nl` de SCIP la rechaza ("unsupported: tanh") y Couenne la reescribe
  internamente como (e^a − e^{−a})/(e^a + e^{−a}). Como ninguna escritura es segura (sección 12),
  se corren las tres y un resolvedor se considera robusto solo si acierta en las tres.
* **Protocolo:**
  * límite de 30 s (piloto) o 60 s (escala), 1 hilo, brecha absoluta y relativa 10⁻⁹;
  * tolerancia de factibilidad 10⁻⁶ fijada explícitamente en todos (Couenne trae 10⁻⁵);
  * semilla cuando existe (BARON no tiene).
  * La traducción a cada resolvedor está en `opciones()`. `estandar.py verificar --solver S` prueba
    versión, opciones y lectura en un modelo chico y en uno de escala, con y sin semilla.
* **Juicio común:**
  * veredicto desde los códigos `solve_result_num` de AMPL, iguales para todos los drivers (SCIP
    vía pyscipopt se traduce a los mismos nombres);
  * punto evaluado aparte en doble precisión;
  * falso infactible si existe un punto factible verificado (ub de Ibex);
  * falso óptimo si el valor declarado es más de 10⁻⁴ peor que ese punto.
* **Lectores:**
  * SCIP 10 lee `.nl` directamente (pyscipopt `readProblem`), así que corre en el servidor con
    los mismos bytes;
  * Couenne, BARON y Gurobi lo leen vía sus drivers AMPL;
  * MAiNGO no lee `.nl`. `estandar.py --solver maingo` arma el mismo modelo desde el `.npz`, con
    la misma formulación (red como DAG o full), la misma escritura f1/f2/f3 y el mismo protocolo.
    Se marca como `lectura: api (npz)`. gurobipy e Ibex quedan fuera del estándar.
  * Para comparar tiempos, todos los resolvedores del estándar deben correr en la misma máquina.
* **Resultados:** `resultados/estandar_<etiqueta>.jsonl`, con la etiqueta por máquina (p. ej.
  `couenne-servidor` frente a `couenne`). La tabla común se genera con `estandar.py analizar`
  (`estandar_resumen.csv`).


### 14. ibex_best como árbitro (`scripts/ibex_best.py`, `resultados/ibex_best.{jsonl,txt}`)

`ibex_best` (repositorio privado `rilianx/ibex_best`, commit `a7d8c94`) es Ibex `develop` con
X2-Taylor, linealización afín ART con multiplicación exacta, CtcSC, Ipopt para la cota superior y
una cota lagrangiana certificada. Aquí solo se usa su binario `ibexopt` (variable `IBEX_BEST`); su
código no se copia a este repositorio. Se corrieron 4 configuraciones en las 144 instancias, con
30 s en piloto y 60 s en escala, y la misma precisión que antes (10⁻⁸):

| config | opciones | piloto cerradas | escala cerradas | tiempo vs árbitro anterior* |
|---|---|---|---|---|
| árbitro anterior | `ibexopt-ml --relax both` (+ `--loup ipoptxn` en `ctr`) | 80/80 | 48/64 | 1 |
| `defecto` | ninguna (en ibex_best ya trae Ipopt + `--cvx`) | 80/80 | 30/64 | ×3,65 en escala |
| `full` | `--lin=art+x2 --arith=exact --hull=sc --loup=ipoptxn --cvx` (la mejor de su ablación) | 80/80 | 50/64 | ×0,58 en escala |
| `full-parche` | `full` con `afin-tanh.patch` aplicado | 80/80 | 50/64 | ×0,65 en escala |

\* media geométrica del cociente de tiempos, sobre las instancias que cierran ambos.

* **ibex_best trae el mismo error de `Atanh` de la sección 1** (`src/affine/ibex_AffineMain.h`,
  línea 2122: `acosh(-2/alpha - 1)`), y `full` usa la linealización afín.
  * En `rand_L1_s1_r2_ctr`, `full` declara f* ∈ [−1,233603, −1,233603] sin ramificar.
  * Pero x = (−1, −0,2369950) es factible verificado a 40 dígitos (NN(x) − q = −1,0·10⁻⁹) y vale
    −1,236995. La cota inferior es inválida y el óptimo declarado es falso.
  * Aislado: ocurre con `--lin=art`, `art+x2` y `art+xt`; no ocurre con `--lin=x2` ni
    `--hull=sc` solos.
  * Con el parche, el mismo binario da [−1,236995, −1,236995] y no queda ninguna otra contradicción.
* **Con el parche, `full-parche` pasa a ser el árbitro:** cierra 2 instancias más en escala
  (`styb_d4_w16_L3_min`, `trid_d6_w8_L3_min`), es más rápido y no contradice al árbitro anterior.
* **Ipopt da mejores puntos factibles en 13 instancias `min` de escala**, hasta 0,25 mejores
  (`rand_d6_w16_L3_s4_min`). Ninguno revela falsos óptimos nuevos en los otros resolvedores: ellos
  también los hallaban o no declaraban optimalidad.
* La configuración por defecto de ibex_best es peor que la anterior en estas redes (30 frente a
  48 en escala): para auditar hay que dar las opciones de `full` explícitamente.
* Reportar el error de `Atanh` a los autores de ibex_best y de Ibex es decisión del grupo.
* El parche para ibex_best, como commit listo para `git am`, está en `afin-tanh-ibex_best.patch`.
  Se sube a la rama `auditoria/atanh-fix` del fork privado `ibexG2BB/ibex_best`; ese commit es el
  árbitro de aquí en adelante (`IBEX_BEST_PARCHE=<fork>/build/bin/ibexopt`). Subido como commit
  `bfee81b`; verificado en WSL (Ipopt 3.14.19): `rand_L1_s1_r2_ctr` da [−1,236995, −1,236995].
  Las corridas del servidor usan la misma corrección sobre `a7d8c94`, con Ipopt 3.11.9. Ipopt solo
  propone candidatos que Ibex certifica, así que la versión no afecta el rigor, pero sí puede
  cambiar tiempos y puntos encontrados: cada corrida registra commit y versión de Ipopt.
* **Control de entorno** (`entorno/`, `resultados/ibex_best_u2604.jsonl`). El árbitro se repitió
  en el servidor dentro de una imagen Ubuntu 26.04 con las mismas versiones que el WSL (GCC 15.2,
  Ipopt 3.14.19, MUMPS 5.8.2, BLAS/LAPACK 3.12.1) y se comparó con la corrida en Ubuntu 24.04
  (GCC 13.3, Ipopt 3.11.9, MUMPS 5.6.2):
  * Mismo estado en las 144 instancias: 130 cierran en ambos, 14 llegan al límite en ambos.
  * De las 130 cerradas, 126 son idénticas en nodos y cotas. En las otras 4 cambian entre 2 y 28
    nodos, y las cotas difieren a lo más en 10⁻¹¹.
  * En las 14 que llegan al límite, el punto factible es idéntico; difieren la cota inferior y los
    nodos alcanzados.
  * Ninguna contradicción. Tiempos 26.04/24.04: ×0,94 (media geométrica, 27 instancias > 0,5 s).
  * El entorno de software no cambia los resultados del árbitro. La referencia sigue siendo la
    corrida de 24.04 (`ibex_best.jsonl`); `AUD_ARBITRO` permite cambiarla.


**Cambio de árbitro (desde 2026-12-23).** Todos los análisis leen la referencia desde
`scripts/referencia.py`:
* **Árbitro principal:** ibex_best `full` con el parche de Atanh (`full-parche`).
* **Combinación con el árbitro anterior (ibexopt-ml):** se toma el mejor punto factible verificado
  y la mejor cota inferior de los dos. Si las cotas se contradicen, el análisis se detiene.
  `AUD_ARBITRO=<config>` elige otra configuración de `ibex_best.jsonl`.
* **Efecto al rehacer todos los resúmenes** (`resumen*.txt`, `metricas_extra.txt`,
  `barrido_tol.txt`, `control_a2.txt`, `couenne_e45.txt`):
  * **Piloto:** sin cambios en los conteos; solo se afina la última cifra de las cotas.
  * **Escala:**
    * Ibex cierra 50/64 (antes 48).
    * Se detecta una cota inválida más (B1 "bajo") en `styb/trid` `min` para gurobi/red y para
      ampl-gurobi red y full.
    * B2 (punto devuelto peor que el mejor conocido) sube, por los mejores puntos de Ipopt:
      gurobi/red 7→10, gurobi/full 12→15, maingo/red 1→3, ampl-gurobi 12→15 y 11→14.
    * En el control A2, Gurobi con `exp` en full declara óptimo en `styb_d6_w8_L3_min` un valor
      1,4·10⁻⁴ peor que el punto de ibex_best.
  * No cambia ninguna conclusión: los falsos óptimos y falsos infactibles de las secciones 9–12
    se confirman con el árbitro nuevo.


### 15. Piloto estándar en una misma máquina (WSL, `scripts/estandar_piloto.py`)

Cinco resolvedores, las 80 instancias piloto, `red` (DAG) y `full`, escrituras f1/f2/f3 (240 corridas
por fila), 30 s, protocolo de la sección 13. Corrido en un mismo computador:
* SCIP 10 (pyscipopt 6.3.0), MAiNGO (maingopy 0.10.3).
* BARON 25.12.10, Gurobi 14.0.0 y Couenne 0.5.8, todos vía AMPL.

Árbitro: `scripts/referencia.py` (sección 14). Tabla completa en `resultados/estandar_piloto-wsl.txt`.

```
solver   form    n   ok  lím  FO  FI caída ópt.inf viol/δ máx  t med t med ok  cambia con la escritura
scip     red   240  158   82   0   0     0       0        1.0    2.9     1.08            27 de 80
scip     full  240  167   43   0   0     0      30       71.3    1.8     1.18            17 de 80
maingo   red   240  205   10   0   0     0      25        2.0    0.4     0.39            10 de 80
maingo   full  240   81  142   0   0     2      15       34.5   30.4     0.56            19 de 80
baron    red   240  121  118   0   0     0       1        1.1   13.3     0.13            10 de 80
baron    full  240  115  121   1   0     0       3        1.9   30.0     0.10            17 de 80
gurobi   red   240  177   30   0   0     0      33       60.3    0.2     0.10            32 de 80
gurobi   full  240  183   19   0   0     0      38       62.0    0.2     0.10            22 de 80
couenne  red   240  125   41  19  28    10      17  5185902.8    1.6     0.39            41 de 80
couenne  full  240  184   48   1   0     0       7        1.8    1.6     0.85            12 de 80
```

Columnas:
* `ok`: óptimo correcto.
* `FO` / `FI`: falso óptimo / falso infactible.
* `ópt.inf`: declara óptimo con un punto que viola la red y vale menos que la cota del árbitro.
* `t med ok`: mediana del tiempo en las corridas correctas.
* "cambia con la escritura": pares instancia × formulación cuyo resultado difiere entre f1, f2 y
  f3. Incluye pasar de óptimo a límite de tiempo.

* **BARON: primer falso óptimo en todo el estudio.** `rand_L3_s4_r2_ctr`, full, f2.
  * Declara "optimal within tolerances" con 0,363823 tras 1 iteración. Su punto es factible
    (viol 1,2·10⁻¹⁰).
  * El óptimo es 0,099280: el árbitro da [0,0992800, 0,0992800] y su punto es factible a 40 dígitos
    (NN − q = −2,6·10⁻¹⁰).
  * Con f1 y f3, en full y en red, BARON da 0,09928. Es decir, depende de cómo se escribe tanh.
* **Couenne en espacio reducido: error de lectura del `.nl`, no de su algoritmo.**
  * 19 falsos óptimos, 28 falsos infactibles, violaciones de hasta 5 en la restricción de la red,
    y 10 caídas con f3 (aserción de Clp `thisObj <= COIN_DBL_MAX`).
  * El mismo modelo escrito como árbol, sin variables definidas, lo resuelve bien. Ejemplos con el
    Couenne compilado en el servidor:
    * `rand_L3_s0.5_r1_ctr`: infactible con DAG, −1,78414 con árbol (árbitro −1,78411).
    * `rand_L4_s1_r1_ctr`: −0,52579 con viol 0,02 con DAG, −0,16485 con árbol (árbitro −0,16484).
  * SCIP, BARON y Gurobi leen bien los mismos bytes. Couenne 0.5.8 maneja mal las variables
    definidas (expresiones comunes) del `.nl`; pasa en las dos compilaciones.
  * En espacio completo, Couenne tiene 1 falso óptimo (`styb_L1_min`, f3).
  * **Causa exacta** (`resultados/couenne_nl_dag.txt`): al leer una referencia a otra expresión
    común, Couenne calcula su índice restando punteros (`nl2e.cpp`, caso `OPVARVAL`), y el propio
    código lo marca como pendiente (`TODO: fix! ... should return v51=y44 but returns v52=y44`).
    * Con 3 o más capas, la capa 2 queda conectada a la capa 3 en vez de a la capa 1: en
      `rand_L3_s0.5_r1_min`, v_6 depende de x_3, x_4, x_5 y **x_11**, en lugar de x_2 a x_5.
    * El modelo que Couenne resuelve es otra red, con un ciclo.
    * Con x fijo, donde el problema es solo evaluar la red, Couenne evalúa bien con 1 y 2 capas y
      declara infactible con 3 y 4.
* **MAiNGO** aborta en `rand_L1_s2_r2_ctr` full con f2 y f3. Su propio control detecta "upper
  bound < lower bound" (UBD −1,9018183 < LBD −1,9018183; el óptimo es −1,901793): falla de forma
  segura en vez de declarar un resultado inválido.
* **Óptimos con punto infactible bajo la cota del árbitro (error tipo A/B, por tolerancia):**
  * Gurobi: 33 en red y 38 en full, con viol hasta 62δ.
  * SCIP full: 30, con viol hasta 71δ.
  * MAiNGO: 25 y 15. Couenne: 17 y 7. BARON: 1 y 3, con viol ≤ 1,9δ.
* **Tiempos** (misma máquina): en las corridas correctas, Gurobi y BARON tardan una mediana de
  0,1 s; MAiNGO red 0,4 s; Couenne 0,4–0,9 s; SCIP 1,1 s. Pero BARON llega al límite en la mitad
  de las corridas (118 y 121 de 240) y MAiNGO full en 142.
* **Ningún resolvedor es indiferente a la escritura de tanh:** entre 10 y 41 de 80 pares cambian
  de resultado entre f1, f2 y f3.
* La fila `scip` del servidor (`estandar_scip.jsonl`) es parcial y de otra máquina: no entra en
  esta comparación.

### 15b. Variante `arbol`: espacio reducido sin variables definidas (`--form arbol`)

* **Qué es.** El mismo modelo que `red`, pero cada neurona se escribe en línea en cada uso. Se
  generaron 432 modelos nuevos; los 864 anteriores no cambian (mismo sha256).
* **Costo del árbol.** El tamaño crece como w^L, y como (2w)^L con f3, que escribe `a` dos veces.
  60 de los 432 modelos pasan de 1 MB, hasta 10,8 MB (`trid_L4` f3).
* **Corrida preliminar en el servidor** (`resultados/estandar_couenne-servidor.jsonl`,
  `estandar_piloto-servidor.txt`). Usa un Couenne compilado desde la rama de desarrollo (Couenne
  d3a09f3, Cbc y Clp de master, Ipopt 3.14.20), no el 0.5.8 de AMPL que se usa en WSL.

  | Couenne del servidor | ok | lím | FO | FI | ópt.inf | cambia con la escritura |
  |---|---|---|---|---|---|---|
  | red | 107 | 28 | 43 | 12 | 50 | 42/80 |
  | arbol | 144 | 37 | 22 | 5 | 32 | 38/80 |
  | full | 156 | 45 | 5 | 1 | 33 | 19/80 |

* **Lectura.**
  * Sacar las variables definidas reduce a la mitad los falsos veredictos de Couenne (de 55 a 27);
    esa parte se explica por el error de lectura.
  * **No los elimina.** Quedan 22 falsos óptimos y 5 falsos infactibles, 19 de ellos con f3, incluso
    con una sola capa, donde el error de lectura no interviene. Ejemplo: `styb_L1_min`, f1, declara
    óptimo −1,26636 en 0,15 s; el árbitro tiene un punto verificado de −1,50284.
  * Es decir, Couenne también tiene falsos veredictos de algoritmo en el espacio reducido. Su
    formulación más confiable es la completa.
  * **La compilación importa.** Con el mismo modelo y opciones, el binario de AMPL comete menos
    falsos óptimos en `red` que el del servidor (19 frente a 43), pero cae 10 veces. Las cifras
    oficiales de `arbol` deben salir del mismo binario de WSL que el resto del piloto.

### 16. Modo "verificar afirmación" en las 14 instancias que el árbitro no cierra (`scripts/verificar_afirmacion.py`)

**Idea.** Para auditar no hace falta resolver hasta 10⁻⁸: basta juzgar la afirmación "v es el
óptimo con tolerancia ε".
* Se le da a `ibex_best` (`full`, con la corrección) la cota inicial `--initial-loup = v − ε·max(1,|v|)`.
* Si termina diciendo `no feasible point found`, descartó todas las cajas: queda **demostrado
  f* ≥ v − ε**. Lo comprobé en una instancia cerrada (f* = −2,5108885): con −2,5109 responde así; con
  −2,5108 encuentra el óptimo.
* Refutar es más barato todavía: basta un punto factible verificado mejor que v − ε.

**Cómo se eligió v.** Es el mejor valor verificado conocido, tomado del punto de Ibex o de cualquier
resolvedor, evaluado con 40 dígitos; en `ctr` se exige además NN(x) ≤ q. Un multistart de 300
arranques (L-BFGS-B) llega al mismo v en las 13 instancias `min`.

**Corrida.** 14 instancias × ε ∈ {10⁻³, 10⁻², 10⁻¹} (relativo), 300 s por corrida, 4 en paralelo,
servidor Ubuntu 24.04. Resultados en `resultados/verificar_afirmacion.{jsonl,txt}`, la
caracterización en `verificar_afirmacion_casos.json` y los rasgos del paisaje en
`verificar_afirmacion_rasgos.json`.

| instancia | d | w | L | s | árbitro 60 s [lb, ub] | mín. locales | % arranques al mejor | saturadas | ε=0,1 % | ε=1 % | ε=10 % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| trid_d6_w16_L2_min | 6 | 16 | 2 | entr. | [−1,934, −1,9341] | 1 | 100 | 0,20 | ✔ 72 s | ✔ 22 s | ✔ 14 s |
| styb_d6_w16_L3_ctr | 6 | 16 | 3 | entr. | [−4,731, −4,7310] | – | – | 0,18 | ✔ 31 s | ✔ 6 s | ✔ 0 s |
| styb_d6_w8_L2_min | 6 | 8 | 2 | entr. | [−4,081, −1,7813] | 8 | 5 | 0,43 | ✔ 280 s | ✔ 156 s | ✔ 151 s |
| rand_d4_w8_L3_s4_min | 4 | 8 | 3 | 4 | [−3,263, −2,8162] | 25 | 58 | 0,50 | lb −2,970 | ✔ 183 s | ✔ 37 s |
| trid_d6_w16_L3_min | 6 | 16 | 3 | entr. | [−2,900, −1,9456] | 1 | 100 | 0,02 | lb −2,311 | lb −2,072 | ✔ 108 s |
| rand_d4_w16_L3_s4_min | 4 | 16 | 3 | 4 | [−3,646, −2,2663] | 55 | 14 | 0,53 | lb −3,645 | lb −3,644 | lb −3,575 |
| rand_d6_w8_L2_s4_min | 6 | 8 | 2 | 4 | [−2,653, −1,9324] | 41 | 16 | 0,42 | lb −2,615 | lb −2,530 | lb −2,362 |
| rand_d6_w8_L3_s4_min | 6 | 8 | 3 | 4 | [−2,685, −1,7484] | 88 | 11 | 0,53 | lb −2,685 | lb −2,685 | lb −2,685 |
| rand_d6_w16_L2_s4_min | 6 | 16 | 2 | 4 | [−3,116, −1,9156] | 39 | 41 | 0,45 | lb −3,115 | lb −3,115 | lb −3,113 |
| rand_d6_w16_L3_s4_min | 6 | 16 | 3 | 4 | [−2,707, −1,6603] | 96 | 16 | 0,49 | lb −2,707 | lb −2,707 | lb −2,707 |
| rand_d6_w16_L3_s1_min | 6 | 16 | 3 | 1 | [−1,873, −0,3989] | 2 | 69 | 0,00 | lb −1,457 | lb −1,408 | lb −0,920 |
| styb_d6_w8_L3_min | 6 | 8 | 3 | entr. | [−6,174, −1,8485] | 8 | 26 | 0,31 | lb −4,173 | lb −2,976 | lb −3,485 |
| styb_d6_w16_L2_min | 6 | 16 | 2 | entr. | [−10,13, −2,7142] | 63 | 2 | 0,23 | lb −7,655 | lb −6,628 | lb −6,227 |
| styb_d6_w16_L3_min | 6 | 16 | 3 | entr. | [−16,89, −2,2239] | 16 | 15 | 0,18 | lb −12,56 | lb −11,16 | lb −12,68 |

✔ = confirmada (f* ≥ v − ε demostrado), con el tiempo usado. "lb" = sin decidir en 300 s, con la
cota demostrada. "entr." = red entrenada. "saturadas" = fracción de neuronas con |preactivación| > 2
en 2000 puntos al azar.

**Lectura.**
* **Cobertura.** El modo confirma 3 instancias más (`rand_d4_w8_L3_s4`, `styb_d6_w8_L2` y
  `trid_d6_w16_L3`), además de las 2 que ya tenían brecha casi nula a los 60 s. Con ε = 10 %, el
  arbitraje completo en escala sube de 50 a **55 de 64**; las 9 restantes quedan arbitradas solo en
  parte.
* **Lo que dice de las afirmaciones de los resolvedores** en estas 14 instancias: solo Gurobi y
  MAiNGO declararon "óptimo"; las otras 213 corridas terminaron por límite.
  * De esos 44 óptimos, 23 quedan confirmados con algún ε y 16 sin decidir. Ninguno es un falso óptimo.
  * Los otros 5 son de Gurobi en `trid_d6_w16_L2`: declaran un valor 1–5×10⁻⁵ por debajo de la cota
    demostrada, es decir, un punto que viola la red dentro de su tolerancia (tipo A), no un veredicto falso.
* **Qué distingue a las instancias que no se confirman.**
  1. **Redes aleatorias con pesos de escala 4:** 39–96 mínimos locales y alrededor de la mitad de
     las neuronas saturadas. En 4 de ellas la cota no se mueve entre 60 y 300 s, ni con ε = 10 %: la
     búsqueda se estanca, no le falta tiempo.
  2. **Redes entrenadas `styb` con d = 6:** brechas enormes, con cotas de −6 a −17 frente a óptimos
     de −1,8 a −2,7. Es la relajación la que falla, no la búsqueda.
  3. **`rand_d6_w16_L3_s1`:** casi lineal (sin saturación, 2 mínimos), y aun así no se confirma
     (cota −0,92 frente a −0,40 con ε = 10 %). La dificultad no viene solo de la no convexidad: con 6
     entradas y 48 neuronas, la sobreestimación acumulada capa a capa basta para impedir el descarte.
* **Contraste con Gurobi.** Declara óptimo en 60 s en instancias donde Ibex no prueba ni el 10 %
  en 300 s, como `rand_d6_w16_L2_s4` y `rand_d6_w8_L2_s4`. Con su propia tolerancia, su relajación
  de `tanh` es mucho más ajustada que la de Ibex en estas redes. Esas afirmaciones quedan sin
  verificar de forma rigurosa.
* **Cuando procede, la confirmación es barata**: entre 0 y 280 s, frente a
  ninguna conclusión con la resolución completa en 60 s.


## Lectura

* **Corrección:** hay errores reales y medibles. El caso más fuerte es el de espacio
  completo, la formulación estándar en OMLT, donde la red declarada "segura" (NN ≤ q) en
  realidad se viola hasta 60× más de lo que el resolvedor promete. La magnitud es moderada.
* **El árbitro también se audita:** el único error grave de "rigor" encontrado fue de
  IbexOpt. Sin la verificación cruzada (grilla, X-Taylor) habríamos culpado a SCIP y
  MAiNGO de un error que no tenían. Hace falta un protocolo de verificación del propio árbitro.
* **Limitaciones:** 2 entradas y redes de ≤ 32 neuronas; pesos aleatorios o sustitutos
  de funciones de prueba; un solo límite de tiempo; tolerancias por defecto.

## Siguiente

1. ~~Repetir P1 con el parche~~: hecho, conclusiones iguales (ver `experiments/ml/p1_redes/README.md`).
2. ~~Escalar a 4–6 entradas~~: hecho (sección 6). Falta un sustituto realista (proceso químico).
3. ~~Separar condicionamiento de amplificación~~: hecho (sección 5).
4. ~~BARON~~: hecho vía AMPL en un computador propio (sección 7).
5. ~~Variar la tolerancia de factibilidad~~: hecho (sección 10).
6. Reportar el error de `Atanh` a los mantenedores (decisión del grupo).
7. ~~Estabilidad entre semillas~~: hecho para SCIP y Gurobi (sección 11).
8. Couenne: repetir con registro detallado su falso infactible y su falso óptimo (en el
   computador propio). Repetir también BARON y Couenne con varias semillas.
9. Llevar los falsos óptimos de SCIP (`rand_d4_w16_L3_s4_ctr`, `rand_d6_w8_L3_s4_ctr`) y el piso
   de tolerancia y la cota inválida de MAiNGO a sus desarrolladores (decisión del grupo).
10. Un caso de decisión: que el error cambie la decisión que se tomaría con el modelo.
11. Estándar de formulación (sección 13): correr BARON, Gurobi y Couenne vía AMPL en el computador propio.

## Reproducir

```bash
python3 scripts/generar.py                       # necesita scikit-learn
PY=<venv con pyscipopt y maingopy>/bin/python IBEX=<ibexopt-ml con afin-tanh.patch> \
  python3 scripts/correr.py --tlim 30 --jobs 4   # resultados/corridas.jsonl
python3 scripts/verificar_arbitro.py             # resultados/arbitro.csv
IBEX_BEST=<ibex_best/build/bin/ibexopt> IBEX_BEST_PARCHE=<ibex_best con afin-tanh.patch> \
  python3 scripts/ibex_best.py correr --config full-parche   # árbitro: resultados/ibex_best.jsonl
python3 scripts/analizar.py                      # resultados/auditoria.csv, resumen.txt
```

`resultados/ibex_both_bug.jsonl` guarda el árbitro con el error y `ibex_xtaylor.jsonl` la
verificación con X-Taylor.

## Correr en un computador propio (solvers vía AMPL; instrucciones para WSL Ubuntu, aún sin probar ahí)

Los resultados de IbexOpt (árbitro), SCIP y MAiNGO ya están en `resultados/`; solo hay que
correr los resolvedores nuevos y subir sus archivos. Los solvers se usan como drivers de AMPL
(`ampl-<solver>` en los scripts), llamados desde Pyomo con archivos `.nl`.

1. Entorno (terminal de VS Code conectada a WSL, en la raíz del repositorio):

```bash
sudo apt install -y python3-venv
git fetch origin research/lucas/ml-initial && git checkout research/lucas/ml-initial && git pull
cd experiments/auditoria/redes && python3 -m venv .venv && source .venv/bin/activate
pip install amplpy numpy scipy pyomo
```

2. Solvers y licencia de AMPL (el UUID de la licencia está en portal.ampl.com; no se sube al repositorio):

```bash
python -m amplpy.modules install coin baron gurobi scip
python -m amplpy.modules activate <UUID-de-tu-licencia>
```

   `coin` trae Couenne (además de Ipopt, Bonmin y CBC).

3. Prueba rápida (cada línea debe imprimir un JSON con `status`, `obj` y `x`):

```bash
python scripts/resolver.py instancias/styb_L2_ctr.npz ampl-couenne red 30
python scripts/resolver.py instancias/styb_L2_ctr.npz ampl-baron red 30
python scripts/resolver.py instancias/styb_L4_min.npz ampl-gurobi red 30
```

4. Corridas (reanudables; reintentan errores y límites de licencia):

```bash
S=ampl-baron:red,ampl-baron:full,ampl-couenne:red,ampl-couenne:full,ampl-gurobi:red,ampl-gurobi:full
python scripts/correr.py --dir instancias --salida resultados/corridas_local.jsonl --tlim 30 --jobs 2 --solvers $S
python scripts/correr.py --dir instancias_escala --salida resultados/corridas_escala_local.jsonl --tlim 60 --jobs 2 --solvers $S
```

5. Subida (el análisis lo hace `analizar.py` con `corridas.jsonl,corridas_local.jsonl`):

```bash
git add resultados/*local* && git commit -m "Auditoría x redes: solvers vía AMPL (corrida local)" && git push
```

Notas:
* Si un solver no está instalado, la corrida queda como `error_sin_ejecutable`; si la licencia
  no lo cubre o el modelo excede la versión demo, como `limite_licencia` o con el mensaje del driver.
* Sin AMPL también sirven `baron` (ejecutable propio de BARON, formato `.bar`), `couenne` y
  `gurobi` (gurobipy, lee `gurobi.lic`). En WSL, una licencia de Gurobi instalada en Windows no
  se ve: hay que instalarla dentro de WSL.
* `tanh` se escribe 1 − 2/(exp(2a)+1) para todos los drivers de AMPL.
* Los tiempos de este computador no son comparables con los del servidor.
