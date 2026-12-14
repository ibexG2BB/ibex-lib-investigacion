# F2b — Prerregistro: C1, conservar la fila del objetivo en el LP de LSmear

Rama `exp/lsmear-f2`. Documento escrito **antes** de implementar C1 y antes de cualquier corrida con C1.
Su SHA-256 queda en `prereg_hashes.txt`. Los análisis agregados después se marcarán como **no planificados**.
C1 y D2 **no** se combinan. Por defecto se usa la estrategia original; C1 es una opción desactivada por defecto.

## 1. Mecanismo (código real)

- `ExtendedSystem` codifica el objetivo como la restricción 0: `goal(x) − y`, con `op = EQ`
  (`src/system/ibex_NormalizedSystem.cpp:86-99`, `ibex_ExtendedSystem.h:104`). Su fila del jacobiano es
  `(∂goal/∂x, −1)`.
- En `LSmear::getdual` (`ibex_LSmear.cpp:68-71`) la fila del objetivo entra en el LP solo si
  `goal_to_consider(J2,0) || image_dim == 1`. Si no entra, se pone `nb_lctrs[0] = 0`.
- `goal_to_consider` (`ibex_SmearFunction.cpp:51-60`) cuenta dos cosas en la fila 0:
  - `nvar0` = número de entradas con mag > 1e-10;
  - `nvar1` = número de entradas con diam == 0 y mag == 1.

  Devuelve **falso** solo si `nvar0 == 2 && nvar1 == 2`, es decir, si el gradiente del objetivo tiene exactamente
  una entrada de magnitud > 1e-10 y esa entrada es exactamente el punto [1,1] o [−1,−1].
  - **Activan la omisión**: `minimize x`, `minimize -x`, `minimize x + c` (constante), y cualquier expresión
    cuyo gradiente intervalar en la caja (en `getdual`, en la caja punto medio ±1e-8) sea exactamente ±1 en una
    variable y de magnitud ≤ 1e-10 en las demás. Por ejemplo, `x + 1e-12*z`. Depende de la caja, aunque en la
    práctica casi siempre lo decide la forma del objetivo.
  - **No la activan**: `minimize 2*x`, `minimize 0.5*x`, `minimize x + z`, `minimize x + 1e-9*z`, ni objetivos
    no lineales.
  - Expresiones como `1*x` o `0.5*(2*x)` dependen de la simplificación simbólica; se verificarán con la
    auditoría de §3.
- Consecuencia cuando se omite: en el LP, y queda desacoplada (cotas ±1e10, sin filas). El LP da
  `min = −1e10`, la cota de y recibe el multiplicador y las restricciones quedan con duales nulos. Entonces
  k = 0 < 2, el estado pasa a Unknown y se usa SmearSumRelative.

  Por eso el LP de LSmear nunca se usa en esas instancias: en F1, 0 % LP en las instancias con objetivo de
  una variable.

## 2. Variante C1

Única diferencia: en `getdual`, la fila del objetivo se agrega también cuando `goal_to_consider` es falso.
La condición pasa a ser `goal_to_consider(J,i) || image_dim==1 || keep_goal_row`.

No cambian:
- el respaldo SSR (sigue ignorando el objetivo cuando `_goal_to_consider` es falso);
- la elegibilidad;
- la regla k ≥ 2;
- la regla de y;
- los contractores y el resto del optimizador.

Contadores pasivos, en ambas variantes:
- llamadas a `var_to_bisect`;
- llamadas a `getdual`;
- omisiones de la fila objetivo (base) o filas conservadas por C1;
- decisiones tomadas con el LP.

## 3. Ejemplos y auditoría (diagnóstico, antes de evaluar)

- **Juguete minimax**, `minimize u` con `u ≥ (x−1)²` y `u ≥ (x+1)²`: LP original y LP con C1 paso a paso, a mano
  y con IBEX.
- **Auditoría de `goal_to_consider`**: variantes del juguete con distintos objetivos (`u`, `-u`, `2*u`, `u+1`,
  `1*u`, `0.5*(2*u)`, `u+1e-12*x`, `u+1e-9*x`). Para cada una se cuentan las omisiones de la fila en la raíz y
  en una corrida completa.

## 4. Población (definida solo con la línea base, antes de correr C1)

- **Conjunto candidato**: las 147 instancias de `benchs/optim/{easy,medium,hard,others}` (el mismo cribado que E1).
  `coconutbenchmark-library2` está en formato `.nl` y no se usa.
- **Afectadas**: omisiones de la fila objetivo > 0 en el **cribado base** (C1 desactivado, semilla 1, 30 s,
  contador pasivo). Si una instancia de A o B muestra omisiones en sus corridas base, también cuenta como afectada.
  Control: el análisis estático (`minimize <var>;`) predice 28 afectadas. Las que aparezcan en el cribado y no
  estén en esa lista se incluyen por la regla.
- **Triviales** (excluidas de la evaluación y descritas aparte): celdas < 50 en el cribado base.
- **Diagnóstico**: los juguetes y las afectadas de A ∪ B, que no son independientes porque se usaron en E1, E2
  y F1. Esperadas: `medium/ex14_2_7` y `medium/ex7_3_5bis`.
- **Evaluación**: afectadas, no triviales y fuera de A ∪ B. Esperadas, según los números base de E1 (13):
  - `easy/ex14_2_9`, `easy/ex7_3_1`, `easy/ex7_3_2`, `others/ex14_1_6`, `easy/ex7_3_3`;
  - `easy/ex14_1_2`, `easy/ex14_2_4`, `easy/ex14_2_6`, `easy/ex14_2_1`, `medium/ex7_3_4`;
  - `easy/ex14_2_5`, `medium/ex14_2_3`, `medium/ex7_3_4bis`.
- **Triviales esperadas** (13):
  - ex7_3_6, exbaron, ex14_1_5, ex14_1_8, wall, ex14_1_3, ex14_1_4;
  - ex14_1_9, ex14_2_2, ex14_1_1, ex8_1_8bis, ex8_1_8, ex14_2_8.
- **Desviación declarada respecto de F1**: F1 proponía dividir al azar las afectadas en dos mitades. Como C1 no
  tiene parámetros que ajustar, el conjunto de diagnóstico solo sirve para verificar el mecanismo y congelar la
  implementación. Para eso bastan los juguetes y las dos instancias de A, que ya no son independientes.
  Dividir en mitades dejaría unas 6 instancias de evaluación. Por eso se usan todas las afectadas no triviales
  y fuera de A ∪ B.
- La lista final se fija en `population.tsv` (con SHA-256) después del cribado base y **antes** de toda corrida
  con C1. Las instancias de evaluación no se corren con C1 antes del bloque de medición.

## 5. Congelamiento

Tras el diagnóstico se registra el SHA-256 del diff de `src/` y de `lp_lib_wrapper/` frente a 107fe04. Si en el
diagnóstico apareciera un error de implementación, se corrige, se repite el diagnóstico y se documenta, siempre
antes de evaluar.

## 6. Protocolo de medición

- **Común**: IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL; `DefaultOptimizerConfig` con precisión absoluta 1e-7 y
  relativa 1e-3 (valores por defecto); semillas 1, 2 y 3.
- **Mismo binario** para ambas variantes: base = `--c1` desactivado; C1 = `--c1`. Sin registros.
- **Límites de tiempo** (CPU medido por IBEX):
  - A: 300 s;
  - B: 60 s;
  - evaluación, diagnóstico y triviales: 300 s.
- **Ejecución secuencial**: una corrida a la vez, en esta máquina y sin otros trabajos pesados en paralelo.
  - Por cada (instancia, semilla) se corre el par base/C1, alternando el orden (base primero en los pares
    pares, C1 primero en los impares).
  - Orden de bloques: evaluación, triviales, A, B.
- **Métricas por corrida**:
  - estado, celdas y tiempo de CPU;
  - LB (`uplo`), UB (`loup`), brecha `loup − uplo` y brecha relativa `(loup − uplo)/|loup|`;
  - punto loup;
  - contadores pasivos.

## 7. Análisis y criterios (los de F1, más los agregados planificados en F1)

Definiciones:
- **Terminada**: estado distinto de TIME_OUT y de CRASH. **Resueltas**: corridas terminadas.
- **Razón por semilla**: `cells_C1 / cells_base`, solo si ambas terminaron.
- **Razón por instancia**: media geométrica sobre las semillas en que ambas variantes terminaron. Lo mismo para
  el tiempo.
- **Ganar/empatar/perder por instancia**:
  - si difiere el número de semillas terminadas, gana la variante con más;
  - si no, gana C1 con razón < 0,95, pierde con razón > 1,05, y en otro caso empata (banda de 5 %);
  - si ninguna semilla termina en ambas variantes, es empate no resuelto y se describen las brechas.
- **GM_cells y GM_time**: medias geométricas de las razones por instancia, sobre las instancias de evaluación en
  que ambas variantes terminan las 3 semillas.

Criterios sobre el **conjunto de evaluación**:
- **Prometedor (continuar)** si se cumplen todos:
  - GM_cells ≤ 0,85;
  - C1 gana ≥ 60 % de las instancias no empatadas;
  - ninguna instancia empeora más de 1,5× en las 3 semillas (contando como peor un TIME_OUT de C1 donde la base
    terminó);
  - GM_time ≤ 0,95;
  - corridas resueltas con C1 ≥ corridas resueltas con base.
- **Cerrar** si GM_cells ≥ 0,95.
- **Inconcluso** en cualquier otro caso.

Además:
- No se afirma que C1 mejore LSmear fuera de lo que estos criterios permitan.
- Las razones de tiempo con tiempos de pocos milisegundos se informan, pero son ruidosas.

## 8. Identidad (no afectadas)

- Grupo A: las 17 instancias no afectadas × 3 semillas deben dar resultados idénticos con base y con C1
  (estado, celdas, uplo, loup, punto loup).
- Cribado C1 (semilla 1, 30 s) **solo sobre las no afectadas**: las corridas terminadas deben ser idénticas a
  las del cribado base.
- B: si alguna instancia de B no está afectada, solo se comprueba con el prefijo de registros. Con límite de
  tiempo, las celdas dependen de la velocidad.

## 9. Descriptivo (no decide)

- A y B por instancia.
- Diagnóstico (juguetes, ex14_2_7 y ex7_3_5bis): fracción de decisiones que usan el LP con C1, distribución de k
  y caminos de respaldo, con el registro E1 en corridas aparte, no cronometradas.
- Triviales.
- Brechas en los TIME_OUT.

## 10. Limitaciones previstas

- Las instancias de evaluación son pequeñas (50–830 celdas en la línea base); las razones de celdas son
  sensibles a pocas bisecciones.
- Hay solo 13 instancias, casi todas reformulaciones minimax de la misma familia (ex14_*, ex7_3_*).
- Las celdas no son el tiempo.
- La semilla solo afecta a las esquinas aleatorias de X-Taylor.
