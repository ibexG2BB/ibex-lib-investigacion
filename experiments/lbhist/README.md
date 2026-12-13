# Experimento E1: registro pasivo de bisecciones (LSmear)

Rama: `exp/lsmear-lbhist`, creada desde `variables`. Commit base: `6d13d4ba96dc1377bbf474ec9889001c1dd748c0`.

**Objetivo.** Observar, sin cambiar ninguna decisión de IbexOpt, qué variable elige LSmear en cada bisección,
con qué puntajes y qué ocurre con las cotas de las dos cajas hijas. Así se podrán comparar después
distintas recompensas (Δmin, producto, fracción del gap, ...) sin repetir las ejecuciones.

Este experimento **no** modifica las puntuaciones, la selección de variables ni la estrategia de búsqueda.

## 1. Cambios en IBEX (solo aditivos y pasivos)

| Archivo | Cambio |
|---|---|
| `src/bisector/ibex_BisectionLog.h/.cpp` | **Nuevo.** Grabadora pasiva: guarda copias de valores ya calculados y escribe una fila CSV por bisección. |
| `src/bisector/ibex_SmearFunction.h/.cpp` | Puntero `blog` (NULL por defecto). `choose_var` anota el camino de decisión; `SmearSumRelative` anota sus puntajes. |
| `src/bisector/ibex_LSmear.cpp` | Anota el estado del LP, los puntajes LSmear de los candidatos y qué respaldo se usó. |
| `src/cell/ibex_Cell.h/.cpp` | Campo `id` (−1 por defecto), solo para reconstruir el árbol al analizar. |
| `src/optim/ibex_Optimizer.h/.cpp` | Puntero `bisection_log` (NULL por defecto), `set_bisection_log()`, asignación de `id` y anotación del resultado de cada hija en `contract_and_bound`. |

Garantías de diseño (verificadas con las pruebas de identidad, sección 4):
- con `bisection_log == NULL` no se registra nada;
- con el registro activo **no** se hacen contracciones extra, **no** se evalúan funciones y **no** se usa el
  generador aleatorio: solo se copian números.

## 2. Compilación

```bash
# IBEX base (sin modificar), desde el commit base exportado con git archive
cmake -S <fuente-base> -B build-base -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DCMAKE_INSTALL_PREFIX=<prefix-base>
make -C build-base -j4 && make -C build-base install
# IBEX instrumentado (esta rama)
cmake -S <repo> -B build-exp -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DCMAKE_INSTALL_PREFIX=<prefix-exp>
make -C build-exp -j4 && make -C build-exp install
# programas del experimento
make -C experiments/lbhist IBEX_BASE=<prefix-base> IBEX_EXP=<prefix-exp> OUT=<bin>
```

Configuración usada: IBEX 2.8.8, `Release` (`-O3 -DNDEBUG`), `LP_LIB=soplex` (4.0.2, incluido en el repositorio),
`INTERVAL_LIB=gaol` (valor por defecto en Linux), biblioteca estática, g++ 13.3.0, CMake 3.28.
Requiere `flex` y `bison`. **Importante:** el valor por defecto de CMake es `LP_LIB=none`, con el que
LSmear y la relajación lineal abortan; hay que compilar con `-DLP_LIB=soplex`.

## 3. Programas

- `lbhist_run.cpp`: hace lo mismo que `ibexopt` (mismo `System`, `DefaultOptimizerConfig`, semilla, `optimize`),
  pero imprime una línea `RESULT` con 17 dígitos significativos y acepta `--log archivo.csv`.
  - `lbhist_run_base`: compilado contra IBEX base (sin `--log`).
  - `lbhist_run_exp`: compilado contra IBEX instrumentado (`-DLBHIST`).
- `run_batch.sh`: ejecuta un programa sobre una lista de instancias y semillas, en paralelo.
- `analyze_e1.py`: calcula, a partir de los CSV crudos, las métricas candidatas y el resumen de E1.

## 4. Pruebas de identidad

Para cada instancia y semilla terminadas sin límite de tiempo se comparan **exactamente** (17 dígitos):
estado, número de celdas, LB global (`uplo`), UB (`loup`), precisiones y punto `loup`, entre:
1. `base`: IBEX sin modificar;
2. `exp` con el registro desactivado;
3. `exp` con el registro activado.

Script: `compare_identity.py <referencia.tsv> <candidato.tsv>`. Las corridas `TIME_OUT` se excluyen: con un
límite de tiempo, el número de celdas alcanzado depende de la velocidad, no de las decisiones.

Resultados (todas idénticas, 0 diferencias):

| Comparación | Corridas comparadas | Idénticas |
|---|---|---|
| grupo A, semillas 1–3: base vs exp-OFF | 57 | 57 |
| grupo A, semillas 1–3: base vs exp-ON | 57 | 57 |
| grupo A, semillas 1–3: exp-OFF vs exp-ON | 57 | 57 |
| 147 instancias, semilla 1, 30 s: base vs exp-OFF | 136 (11 TIME_OUT excluidas) | 136 |
| 147 instancias, semilla 1, 30 s: base vs exp-ON | 136 | 136 |
| determinismo: base (selección) vs base (grupo A, semilla 1) | 19 | 19 |

Además, en las 57 corridas registradas del grupo A, el número de filas del CSV coincide con `nb_cells/2`
(cada bisección suma 2 celdas) y con el contador interno `log_rows`.

## 4b. Selección de instancias

Selección previa: `lbhist_run_base`, semilla 1, 30 s, las 147 instancias de `benchs/optim/{easy,medium,hard,others}`
(`results/screen_base_s1_t30.tsv`).
- **Grupo A** (`instances_A.txt`, 19 instancias): terminan (`SUCCESS`) en ≤30 s con ≥1000 celdas. Son las que
  tienen suficientes bisecciones para estudiar la historia por variable y permiten pruebas de identidad exactas.
  Semillas 1, 2, 3; límite 300 s (ninguna lo alcanza).
- **Grupo B** (`instances_B.txt`, 5 instancias): difíciles, agotan el tiempo. Solo observación de una búsqueda
  parcial (60 s, semillas 1–3); no sirven para la prueba de identidad.
- **Todas** (147, semilla 1, 30 s): control de cobertura e identidad. La mayoría son instancias con muy pocas
  bisecciones, así que sus promedios por instancia están dominados por casos triviales.

## 5. Formato del registro (una fila por bisección)

La caja extendida tiene `nvar+1` componentes; la variable objetivo `y` tiene índice `nvar`.
`nvar` aparece en la línea `RESULT` de cada corrida.

| Columna | Significado |
|---|---|
| `row` | número de bisección (0, 1, 2, ...) |
| `node` | `id` de la caja padre (0 = raíz) |
| `depth` | profundidad del padre |
| `var` | variable bisectada (`nvar` = `y`) |
| `path` | cómo se eligió: 1 LSmear (LP); 2 SSR por caja no acotada; 3 SSR porque el LP no fue óptimo (incluye k<2 multiplicadores); 4 SSR porque el LP no dio variable usable; 5 LargestFirst por derivada infinita; 6 LargestFirst porque no hubo variable; 7 variante Smear directa |
| `lp_status` | estado del LP de LSmear según `LPSolver::Status`: 0 Optimal, 1 OptimalProved, 2 Infeasible, 3 InfeasibleProved, 4 Unbounded, 5 Timeout, 6 MaxIter, 7 Unknown (LSmear pone Unknown cuando hay menos de 2 multiplicadores no nulos); −1 si no se resolvió ningún LP |
| `lp_nb_mult` | número de multiplicadores de restricciones no nulos (`\|μ\|`>1e-10) cuando el LP de LSmear fue óptimo; −1 si no hubo LP óptimo. Permite separar en `path`=3 los dos casos: `lp_nb_mult`≥0 → LP óptimo pero k<2 (LSmear lo convierte en Unknown, `ibex_LSmear.cpp:106`); `lp_nb_mult`=−1 → el LP realmente no fue óptimo |
| `score_kind` | 1 = puntaje LSmear `\|λ_j+Σμ_i J_ij\|·w(x_j)`; 2 = puntaje SmearSumRelative; 0 = sin puntajes |
| `nb_cand` | número de candidatos con puntaje |
| `v1,s1 … v5,s5` | los 5 mejores candidatos (variable, puntaje), de mayor a menor; los empates conservan el orden de índice, igual que LSmear |
| `var_diam` | anchura de la variable bisectada en el padre |
| `max_diam_x` | mayor anchura entre las variables originales (sin `y`) |
| `y_lb`, `y_ub` | cotas de `y` en el padre: `y_lb` es la **LB del padre** |
| `loup`, `uplo` | UB y LB global en el momento de bisectar |
| `L_*`, `R_*` | hija izquierda / derecha (se procesan en ese orden) |
| `*_id` | `id` asignado a la hija |
| `*_status` | 0 viva; 1 podada por `y ≤ ymax` antes de contraer; 2 vaciada por el contractor; 3 vaciada tras encontrar un UB en ella misma; 4 caja-ε; 5 otra |
| `*_ymax` | cota impuesta a `y` antes de contraer la hija |
| `*_lb_ctc` | `y.lb()` justo después del contractor (NaN si se vació antes o durante) |
| `*_lb` | **LB final de la hija** (viva o caja-ε); NaN si se vació |
| `*_loup_before`, `*_loup_after` | UB al empezar y al terminar de procesar la hija |

Valores no finitos: `inf`, `-inf`, `nan`.

## 6. Análisis (`analyze_e1.py`)

```bash
python3 -I analyze_e1.py results/expon_A.tsv data/A results/e1_A
```

Todo se calcula **después**, a partir de los CSV crudos; ninguna de estas métricas influye en la búsqueda.

- `gap = L_ymax − y_lb`: distancia entre la LB del padre y la cota `ymax` (UB menos la precisión) usada al
  procesar la primera hija. Si todavía no hay UB, `gap = inf` y las fracciones quedan indefinidas (NaN).
- Fracción cerrada por cada hija: 1 si la hija se eliminó (estados 1, 2, 3); si sigue viva,
  `min(1, (lb_hija − y_lb)/gap)`.
- Recompensas candidatas, por bisección: `dmin_frac` (mínimo de las dos hijas, la propuesta original),
  `dmax_frac`, `prod_frac = max(L,ε)·max(R,ε)` con ε = 1e-6 (regla del producto), `n_closed` (0, 1 o 2 hijas cerradas).
  Como los valores crudos están guardados, se puede definir cualquier otra recompensa sin repetir corridas.
- Casi-empate con tolerancia τ: `s2/s1 ≥ 1 − τ` (los dos mejores puntajes); `_x` excluye `y`; `_lp` solo
  decisiones tomadas por LSmear con su LP.
- Señal por variable (descriptiva, con sesgo de selección): `eta2` (varianza de la recompensa explicada por la
  variable bisectada) frente a `eta2null` (etiquetas barajadas); `predrho` (Spearman entre la media histórica
  de la variable y la recompensa actual), `predrhoglob` (lo mismo con la media histórica de todas las
  variables, que solo captura la deriva temporal) y `predrhoexc` (lo que la historia propia añade a esa deriva).
- Promedios: `pooled` junta todas las bisecciones (pesan más las instancias grandes); `macro` promedia por
  instancia (cada instancia pesa lo mismo).

Salidas: `e1_per_run.csv`, `e1_per_instance.csv`, `e1_overall.csv`, `e1_gain_quantiles*.csv`, `e1_signal_per_run.csv`.

## 7. Sobrecosto de la instrumentación

`overhead.sh <bin> instances_overhead.txt 3 results/overhead.tsv`: 6 instancias del grupo A, semilla 1,
3 repeticiones, **una corrida a la vez** y alternando las variantes. Tiempo medido por el propio `Optimizer`.

| Variante | Tiempo total relativo a base | Rango por instancia (mediana de 3) |
|---|---|---|
| exp, registro desactivado | +1,7 % | +0,9 % a +2,3 % |
| exp, registro activado | +2,7 % | +0,9 % a +4,0 % |

En las 54 corridas, `nb_cells` fue el mismo en todas las variantes y repeticiones. El ruido entre repeticiones de
una misma variante llega a 1–4 % del tiempo, así que estas diferencias son pequeñas y del mismo orden que el ruido,
aunque siempre en la misma dirección.

## 8. Datos crudos

`data/A`, `data/B`, `data/all`: un `.csv.gz` por instancia y semilla (`<categoría>__<instancia>__s<semilla>.csv.gz`),
unos 100 MB comprimidos en total (≈550 MB sin comprimir). `analyze_e1.py` los lee directamente.
Líneas `RESULT` de cada tanda en `results/*.tsv`; resúmenes en `results/e1_{A,B,all}/summary.txt`.

**`data/` no está en Git** (ver `.gitignore`). Para guardar una copia fuera de la máquina:

```bash
./export_data.sh export 45M   # export/lbhist_data_<commit>.tar (+ partes de 45 MB) con sumas SHA-256
```

Para restaurar (desde `experiments/lbhist`):

```bash
cat lbhist_data_<commit>.tar.part_* > lbhist_data_<commit>.tar   # solo si se usaron partes
sha256sum -c lbhist_data_<commit>.tar.sha256
tar -xf lbhist_data_<commit>.tar                                 # recrea data/
```

Regenerar en lugar de copiar: las corridas terminadas (grupo A y las terminadas de `all`) son deterministas
(misma semilla, mismo binario → mismo árbol), así que sus registros se pueden volver a producir con
`run_batch.sh … data/A`. Los del grupo B y las corridas con `TIME_OUT` **no**: con límite de tiempo, la parte
del árbol registrada depende de la velocidad de la máquina.

## 9. Problemas de medición conocidos (ver resumen E1)

1. `path`=3 mezcla dos causas; se separan con `lp_nb_mult` (columna añadida para ello).
2. Bisecciones de `y`: la ganancia es mecánica (p. ej. hija derecha con LB = punto medio → fracción 0,5 exacta).
3. Saturación: si las dos hijas se cierran, toda recompensa vale 1 (≈25–40 % de las bisecciones según el grupo).
4. Sin UB todavía: `gap = inf` y las fracciones no están definidas (84 % de las bisecciones de `bearing`, 74 % de `ex7_3_5bis`).
5. Padre "desactualizado": el UB cambió desde que se procesó el padre; parte de la ganancia de las hijas viene del
   nuevo UB y no de la variable elegida.
6. Cuantización: muchas ganancias son múltiplos exactos de `gap/10`, coherente con el afeitado de `y` en 10
   rebanadas de ACID/3BCID (`default_s3b = 10`, `ibex_Ctc3BCid.h:138`).
7. Sesgo de selección: solo se observa la ganancia de la variable elegida.
8. Variabilidad por semilla (esquinas aleatorias de X-Taylor): el árbol cambia con la semilla.
