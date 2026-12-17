# F5-1, paso 1: implementación, piloto técnico y verificación

- **Fecha**: 2026-12-17. Rama `exp/lsmear-f5`, sobre `5b05025` (prerregistro, diseño y plan congelados).
- **Autorización**: solo el paso 1 de F5-1 (mensaje del 17-12):
  - implementar el programa de sondas y el analizador;
  - compilar;
  - ejecutar las pruebas de integridad y el piloto técnico de 50 cajas;
  - registrar los hashes en la enmienda F5-1-A.
- **Estado**:
  - **Paso 1 terminado.**
  - **Las sondas principales no se ejecutaron.**
  - **No se calculó ninguna Δ entre V1 y V2 con las etiquetas reales**, ni del piloto ni de nada.
  - El analizador solo se ejecutó sobre datos sintéticos y sobre el piloto con etiquetas permutadas.
- **Documentos relacionados**:
  - `PREREG_F5-1.md` (manda) y `DISENO_F5-1.md`;
  - `ENMIENDA_F5-1-A.md`, con los hashes y las pruebas I1-I8;
  - salidas de las comprobaciones en `results/f51_pilot/`.

---

## 0. Resumen

1. **Implementación completa.** Componentes:
   - registro forzado en la biblioteca: pasivo, 2 condiciones y 1 método;
   - programa de sondas `f51_run.cpp` y su `Makefile`;
   - `f51_drive.py`, que prepara y ejecuta las corridas;
   - `f51_checks.py`, con I1-I8 y las comprobaciones técnicas;
   - el analizador `f51_analyze.py`;
   - dos baterías de pruebas del analizador.
2. **Integridad.** En la ejecución definitiva (corrida 3), **I1-I8 dan PASS**.
   - Cajas: 50/50 alcanzadas, 49 sondeadas y 1 con Δ ≡ 0 porque e1 = e2.
   - **0 cajas excluidas.**
3. **Analizador:**
   - 17 grupos de pruebas sintéticas: 0 fallos. Cubren todas las categorías de veredicto, las notas, la atribución, las
     reglas de robustez, la salvaguarda A/A y las reglas de pérdida.
   - Piloto con etiquetas permutadas: ejecución de principio a fin.
   - 20 reetiquetados nulos: nunca dan FAVORABLE ni DESFAVORABLE.
   - Reglas de exclusión sobre tablas reales: 0 fallos.
4. **Problema principal: un diagnóstico erróneo de I3 por mi parte** (§5.4).
   - Un fallo aparente se debía a la herramienta de comprobación, no al programa.
   - Lo atribuí a un sorteo aleatorio que no existe y cambié el programa.
   - I3 detectó el error real que introduje (corrida 2) y lo revertí.
   - La corrida definitiva es idéntica a la primera salvo la CPU.
5. **Hay 4 decisiones de implementación que afectan las métricas** en puntos que el prerregistro no fija
   (§6, puntos B1-B4). **Pido tu confirmación antes de las sondas principales.**
   - B1-B3 afectan a la métrica principal P-B (nivel 2).
   - B4 afecta a una métrica secundaria.
   - Ninguna afecta a P-A.
6. **Estimación para las sondas principales:**
   - CPU: ≈ 6-7 h.
   - Reloj: ≈ 1,7-2 h con 4 procesos.
   - Disco: ≈ 0,5 GB de datos más su respaldo.
7. **Recomendación**: preparados desde el punto de vista técnico, **condicionado** a que confirmes las decisiones del §6.

---

## 1. Alcance y restricciones

| Restricción del 17-12 | Cumplimiento y evidencia |
|---|---|
| V1, V2 y V2-N intactas | Único cambio de la biblioteca: qué filas por variable se escriben en el registro dual (§2.1). I2: `RESULT` idéntico a F4 en 41/41 corridas, y los registros E1 y duales también, byte a byte. I6: los registros de la búsqueda son idénticos con y sin sondas |
| Sin heurísticas ni variantes nuevas; sin V0, V3 ni las opciones B-E | El programa solo observa. Las copias trabajan con `fork` y terminan con `_exit`. El proceso principal nunca cambia su estado (I6) |
| Muestra, semillas, métricas, criterios e interpretación congelados | Los hashes del prerregistro, el diseño y el plan no cambian (`ENMIENDA_F5-1-A.md` §1.3). El analizador recalcula el conjunto principal del plan: 35 (instancia, árbol), 18 instancias, 14 familias y 1329 cajas, igual a `primary_X` del plan |
| `bearing` excluida | No está en `instances_F5-1.txt` ni se ejecutó |
| Las 153 instancias reservadas para F5-2 no se usan | En el paso 1 se ejecutaron 22 instancias, todas de la lista de F5-1: las 21 de I2, que incluyen ex2_1_6 y launch, más harker. Ninguna está en `reserve_F5-2.csv` |
| Resultados y veredictos anteriores intactos | Solo hay cambios en `experiments/lsmear_f5/` y en `src/bisector/ibex_LSmearDualLog.{h,cpp}` (§2.1) |
| El piloto, solo para el funcionamiento técnico | No se calcularon ni se miraron Δ con las etiquetas reales. Lo que se compara del piloto es técnico: la reproducción frente a F4, réplicas frente a originales y conteos de estados |

---

## 2. Implementación

### 2.1 Cambio de la biblioteca (registro forzado, pasivo)

`PREREG_F5-1.md` §3.1 pide forzar el registro `.var` y `.v2nvar` en las filas del plan, para tener las covariables.

- `src/bisector/ibex_LSmearDualLog.h:99` declara `force_var_rows(long d)`.
- La implementación está en la línea 120. Inserta `d` en `std::set<long> forced_var` (línea 115).
- `src/bisector/ibex_LSmearDualLog.cpp:318` y `:452`: la condición de muestreo sistemático pasa a ser
  `dec < var_first || (var_every>0 && dec % var_every == 0) || forced_var.count(dec)`.
- **Solo cambia qué filas se escriben.** No cambia los valores escritos, los demás archivos ni la búsqueda.
  - Sin `--plan`, el conjunto está vacío y el comportamiento es el de F4.
  - Lo verifican I2 (41/41) e I1: los registros de la reproducción solo difieren de F4 en las filas forzadas.

### 2.2 Programa de sondas `f51_run.cpp`

- **Sin `--plan`**: es `f4_run` (V1 por defecto, V2 con `--v2`), con la misma línea `RESULT`. Lo usa la prueba I2.
- **Con `--plan`** (requiere `--log` y `--dual-log`, y no admite `--timeout`): reproduce la corrida registrada de F4 y
  se detiene tras la fila de parada (`finish("STOPPED")`, línea 288). Es una regla determinista, sin límite de tiempo.
- **Gancho**: `F51Probe::probe` (línea 199). Lo llama `BisectionProbe` en `src/optim/ibex_Optimizer.cpp:471-474`, entre
  `bsc.bisect(*c)` (línea 464) y `buffer.pop()` / `handle_cell` (líneas 476-483).
- **Validación de la fila (I5, en línea)**, líneas 212-216:
  - nodo = `parent.id`;
  - variable elegida;
  - camino 1 o 4;
  - número de decisión = `nb_decisions()-1`.
  - Si falla, la caja se marca como no válida y no se sondea.
- **Estado común**: ambas elecciones y todas las copias salen del mismo proceso, en el mismo punto de la búsqueda.
  Comparten el padre, el estado aleatorio de la repetición y el ymax congelado.
  - ymax es el que la búsqueda pasa a `probe`: `compute_ymax()+1e-15`, o +∞.
  - Verificado bit a bit frente a E1 en 50/50 cajas (§4, I3).
- **Repeticiones**:
  - **Proceso de repetición** (`run_rep`, línea 373). Hay uno por repetición:
    - fija el estado aleatorio una sola vez: `RNG::srand(s_r)` si r ≥ 1; en r = 0 conserva el estado de la búsqueda;
    - lanza sus copias: 2 elecciones × 2 hijas en el nivel 1, y 2 elecciones en el nivel 2 si r < 4.
  - Así **la misma semilla vale para e1 y e2** (números aleatorios comunes).
  - Semillas: `s = int(sha256("F5-1|rng|inst|tree|seed|row|r"),16) & 0x7FFFFFFF`, con r = 1..7. Se comprobaron 50/50
    filas del plan frente a la fórmula.
- **Copia** (`child_start`, línea 320):
  - redirige a `/dev/null` todos los descriptores salvo la tubería y stderr;
  - desactiva los registros de la búsqueda;
  - termina con `_exit`;
  - un error dentro de la copia acaba en `_exit(3)` y cuenta como fallo (I8).
- **Nivel 1** (`contract_only`, línea 114): reproduce literalmente `Optimizer::contract_and_bound`
  (`ibex_Optimizer.cpp:238-264`) hasta el contractor inclusive:
  - y ≤ ymax;
  - evento CONTRACT;
  - impacto {variable bisecada, y};
  - `ctc.contract`.
  - Sin buscador de UB.
- **Nivel 2**:
  - Contracción: `contract_roll` (línea 136) y el bucle de las líneas 468-549.
  - Montículo local por LB, con desempate por orden de entrada y la hija izquierda antes que la derecha.
  - Hace 16 bisecciones con el bisector del árbol (`o.bsc`, LSmear V1 o V2) en el punto medio.
  - Puntos de control: k = 0, 1, 2, 4, 8, 16.
  - Las diferencias con el nivel 1 están en el §6 (B1-B3).
- **Estrato N** (líneas 336-370): e2 = `SmearSumRelative` sobre el padre, en una copia.
  - Usa el mismo `ExtendedSystem`, `eps_x` y `OptimLargestFirst` que la caída de LSmear.
  - Si e1 = e2, la caja no se sondea y Δ ≡ 0 (`coincide`).
- **Salidas** por corrida:
  - `.box.csv`: una fila por caja, con validación, padre, ymax, máscara de anchos > 0 y fallos;
  - `.l1.csv`: (caja, elección, repetición, réplica, hija), con estado, LB, UB de y y log-volumen;
  - `.l2.csv`: (caja, elección, repetición, réplica), con min LB, celdas abiertas y terminales, bisecciones y
    log-volumen en cada punto de control, k de cierre y estado de las hijas iniciales.

### 2.3 Scripts

- **`f51_drive.py`**:
  - `prepare` crea un plan por corrida con las semillas;
  - `run` ejecuta con sondas o con `--no-probe`, con N procesos;
  - `i2` ejecuta la prueba I2.
  - Comprime los registros con `mtime=0`, para que los `.gz` sean reproducibles.
- **`f51_checks.py`**: I1-I8, las comprobaciones técnicas y los tiempos. Escribe `checks.txt`.
  - **Lee los CSV con `float_precision="round_trip"`** (§5.4).
- **`f51_analyze.py`**: `PREREG_F5-1.md` §4 y §6-§11 completos:
  - métricas;
  - Δ por caja;
  - θ jerárquica con igual peso por instancia;
  - bootstrap en dos etapas (B = 10 000, semilla del §6);
  - prueba exacta de cambio de signo;
  - Holm;
  - R1-R5;
  - tabla del §8;
  - A/A;
  - M1 y M2;
  - secundarias, estrato Y, estrato N y cajas sin UB;
  - reglas de pérdida.
  - Opciones: `--exclusions`, `--permute`, `--min-x`, `--min-inst` y `--B`.
- **`f51_analyze_tests.py`** (datos sintéticos) y **`f51_pilot_null.py`** (piloto con etiquetas permutadas): §7.

**Reproducción**, desde `experiments/`:

```
make -C lsmear_f5 IBEX_F5=<prefijo> OUT=<bin> f51_run
python3 -I lsmear_f5/f51_drive.py prepare lsmear_f5/results/f51_plan/plan_pilot.csv lsmear_f5/results/f51_plan/pilot_stops.csv lsmear_f5/data/f51_pilot
python3 -I lsmear_f5/f51_drive.py i2  <bin>/f51_run lsmear_f5/data/f51_pilot --jobs 4
python3 -I lsmear_f5/f51_drive.py run <bin>/f51_run lsmear_f5/data/f51_pilot --jobs 4
python3 -I lsmear_f5/f51_drive.py run <bin>/f51_run lsmear_f5/data/f51_pilot --no-probe --jobs 4
python3 -I lsmear_f5/f51_checks.py lsmear_f5/data/f51_pilot lsmear_f5/results/f51_plan/plan_pilot.csv lsmear_f5/results/f51_pilot
python3 -I lsmear_f5/f51_analyze.py lsmear_f5/data/f51_pilot lsmear_f5/results/f51_plan/plan_pilot.csv lsmear_f5/results/f51_pilot/permuted --permute 20261217 --min-x 1 --min-inst 1
python3 -I lsmear_f5/f51_analyze_tests.py
python3 -I lsmear_f5/f51_pilot_null.py lsmear_f5/data/f51_pilot lsmear_f5/results/f51_plan/plan_pilot.csv
```

---

## 3. Piloto: corridas y cajas

| Corrida | Cajas (X/Y/N) | Fila de parada | Filas E1 | Reloj con sondas | Reloj sin sondas |
|---|---|---|---|---|---|
| ex2_1_6, V1, s1 | 10 (5/5/0) | 294 | 295 | 74,4 s | 0,5 s |
| ex2_1_6, V2, s1 | 10 (5/5/0) | 283 | 284 | 69,4 s | 0,5 s |
| harker, V1, s1 | 10 (5/5/0) | 18 346 | 18 347 | 136,3 s | 66,2 s |
| harker, V2, s1 | 10 (5/5/0) | 22 264 | 22 265 | 141,9 s | 68,5 s |
| launch, V1, s1 | 5 (0/0/5) | 79 | 80 | 43,1 s | 1,6 s |
| launch, V2, s1 | 5 (0/0/5) | 107 | 108 | 44,4 s | 1,8 s |

El reloj se midió con 4 procesos en paralelo, en 4 núcleos.

**Cajas:**
- 50 en el plan; 50 alcanzadas.
- **49 sondeadas**: X 20, Y 20, N 9. De ellas, 40 tienen UB finita y 9 no.
- **1 con e1 = e2**: launch, árbol de V1, estrato N. SSR coincide con V1, así que Δ ≡ 0 por definición (prereg §3.4).
- **Excluidas: 0.** Por I1: 0 corridas; por I5: 0 cajas; por I8: 0 cajas.
- No se reemplazó ninguna caja.
- En el piloto todas las cajas son `det1` y `det2`.

**Filas producidas:**
- nivel 1: 1960 filas (1568 originales y 392 réplicas);
- nivel 2: 588 filas (392 originales y 196 réplicas).

---

## 4. Resultados de I1-I8 (corrida 3, definitiva)

Salida completa: `results/f51_pilot/checks.txt`.

**I1: reproducción frente a F4. PASS.**
- En las 6 corridas, E1, `.dec`, `.v2n` y `.raw.jsonl` de la reproducción son **prefijos exactos byte a byte** de los
  registros de F4 hasta la fila de parada. Ejemplo: harker V2, 22 265 filas de E1.
- `.var` y `.v2nvar` coinciden con F4 al quitar las filas forzadas.
- Las filas forzadas están presentes en las 50/50 decisiones del plan, en ambos archivos.

**I2: binario nuevo sin sondas. PASS.**
- Alcance: 41 corridas de F4 con registro, semilla 1, ambos árboles, instancias de F5-1, terminadas sin límite de
  tiempo, con el mismo límite.
- `RESULT` idéntico salvo el tiempo: 41/41.
- Además, E1 y los registros duales son idénticos byte a byte en 41/41.

**I3: repetición 0, elección del propio árbol. PASS.**
- Hija izquierda: estado y `lb_ctc` iguales bit a bit a E1 en **49/49**. Fallo 0 %; el umbral de parada es 1 %.
- Hija derecha (solo se informa): 47/49.
  - En los dos casos, el ymax de E1 es el mismo para ambas hijas y la UB no cambió entre ellas.
  - La diferencia es coherente con que la búsqueda contrae la hija derecha después de la izquierda **y de ejecutar el
    buscador de UB** sobre ella. Ese buscador consume números aleatorios: `LoupFinderInHC4` termina en
    `LoupFinderProbing`, que usa `box.random()` (`src/loup/ibex_LoupFinderInHC4.cpp:129`,
    `src/loup/ibex_LoupFinderProbing.cpp:30`). La sonda no lo ejecuta, por diseño (§3).
  - La contracción también usa el generador: la esquina aleatoria de `src/numeric/ibex_LinearizerXTaylor.cpp:243`.
  - No lo verifiqué más allá de eso. El prerregistro prevé esta diferencia: por eso solo se informa.
- Padre: y.lb **50/50** y ymax congelado **50/50**, iguales bit a bit a E1 (`y_lb`, `L_ymax`).
- División de la propia elección idéntica a la de la búsqueda: 98/98.

**I4: réplicas `det1`/`det2`. PASS.**
- Un proceso de repetición nuevo vuelve a ejecutar las repeticiones 0 y 1.
- Nivel 1: **392/392** sondas idénticas (196 de la repetición 0 y 196 de la 1).
- Nivel 2: **196/196** trayectorias idénticas en todos los campos salvo la CPU.

**I5: validación del plan. PASS; 0 excluidas.**
- En línea: nodo, variable elegida, camino y decisión coinciden en 50/50.
- Fuera de línea: `v1_win` y `v2_win` del `.dec` de la reproducción coinciden con e1 y e2 del plan en 50/50.

**I6: independencia de la búsqueda. PASS.**
- En las 6 corridas, los 6 registros de la búsqueda tienen el mismo hash con y sin sondas.
- El `RESULT` también coincide: estado, filas y decisiones.

**I7: SSR. PASS.**
- Árboles de V2, estrato N: el SSR calculado en la copia es igual al registrado en 5/5.
- Árboles de V1, sin referencia registrada: SSR calculado y bisecable en 5/5. De ellas, 1 coincide con e1.

**I8: fallos de copia o de tubería. PASS; 0 excluidas.**
- 0 cajas con fallos; 0 copias fallidas en los niveles 1 y 2.
- 0 elecciones no bisecables.

### 4.1 Puntos que pediste verificar especialmente

| Punto | Evidencia |
|---|---|
| Reproducción de los árboles y de las cajas registradas | I1: prefijos exactos de E1 y de los registros duales. I2: 41/41. I3: y.lb del padre 50/50 y ymax 50/50 bit a bit |
| Variables seleccionadas = plan congelado | I5: 50/50 en línea y fuera de línea. Los hashes del plan no cambian |
| Independencia de las sondas respecto de la búsqueda | I6: 6/6 corridas con registros idénticos con y sin sondas. Las copias usan `fork` y `_exit` y no escriben en los registros. I1 sobre la corrida con sondas |
| Mismo estado inicial, misma UB congelada y mismas condiciones de contracción para ambas decisiones | Ambas elecciones se copian del mismo proceso en el mismo punto (§2.2), con el mismo ymax (50/50 = E1), el mismo código de contracción y la misma semilla por repetición. En la repetición 0, la propia elección reproduce la búsqueda bit a bit (I3, 49/49) |
| Reproducibilidad de las sondas y semillas emparejadas | I4: 392/392 y 196/196. **Las corridas 1 y 3 son idénticas salvo la CPU, en 18/18 tablas.** Semillas: 50/50 = fórmula. El LB de alguna hija varía entre repeticiones en 27/154 tríos (caja, elección, hija), así que las semillas sí cambian el estado aleatorio. La repetición 1 es idéntica a la 0 en 131/154 |
| Nivel inmediato | 1568 hijas: ALIVE 1119 y CTC_EMPTY 449. Todas las vivas tienen lb ≥ LB_P (1119/1119) |
| Horizonte de 16 bisecciones | 392 trayectorias: todas hacen 16 bisecciones o cierran el subárbol antes (392/392). El min LB no decrece entre puntos de control (392/392). Bisecciones en cada punto de control = k, o el paso de cierre (392/392). El bisector del árbol está activo: la primera continuación de la hija izquierda biseca la misma variable que la sondeada solo en 14/290 |
| Subárboles cerrados | 218/392 trayectorias cierran el subárbol, con k de cierre entre 0 y 16. En ese caso d_k = 1, y el analizador censura k_cierre en 16. Hubo 0 celdas terminales y 0 `NoBisectable` (§6, B3) |
| Cajas sin UB finita | 9 cajas, 288 hijas: PRUNED_YMAX 0, como debe ser con ymax = +∞. El analizador las deja fuera del análisis principal y calcula la parte descriptiva del §11 con G′ (prueba sintética 14) |
| Casos en que V2 recurre a SSR | I7: 5/5. La caja con e1 = e2 (1/10 del estrato N) queda con Δ ≡ 0 sin sondear |

---

## 5. Problemas encontrados y cómo se abordaron

### 5.1 `DefaultOptimizerConfig::get_ext_sys()` es protegido

Se resolvió con una subclase `F51Config` (`f51_run.cpp:568`) con un acceso público. No cambia la configuración.

### 5.2 Buffers de stdio heredados por las copias

Una copia que termina con `_exit` no vacía los buffers. Pero una excepción, o una salida normal, podría vaciar en los
registros datos que heredó de la búsqueda.

**Solución**, en `child_start`:
- redirigir a `/dev/null` todos los descriptores salvo la tubería y stderr;
- envolver cada copia en `try/catch(...)` → `_exit(3)`.

I1 e I6 confirman que los registros no se contaminan.

### 5.3 El costo de `RNG::srand(s)` crece con s

`src/tools/ibex_Random.cpp:90-106` itera `rand()` s veces.
- Costo medido: ≈ 0,82 ns por iteración, es decir, ≈ 0,9 s por semilla de 31 bits.
- Con un `srand` por copia, la prueba inicial tardó más de 2 min en 10 cajas.

**Solución sin tocar la biblioteca ni la semántica:**
- un proceso por repetición llama a `srand` una sola vez;
- sus copias heredan ese estado.

Ahora el costo es de ≈ 7,4 s por caja, y `srand` es ≈ 60 % del costo total (§8).

### 5.4 Diagnóstico erróneo de I3 (corridas 1 y 2)

Este es el problema más importante del paso 1 y lo informo completo.

1. **Corrida 1** (binario intermedio; su hash no se conservó).
   - La comprobación leyó los CSV con el lector de números por defecto de pandas y dio fallos:
     - **I3**: hija izquierda 43/49 (12,2 %);
     - **I4**: nivel 1, 279/392; nivel 2, 114/196.
   - Está en `results/f51_pilot/run1/checks_old_parser.txt`.
2. **Mi diagnóstico, que fue erróneo.**
   - Supuse que la búsqueda sacaba un número aleatorio entre la bisección y la contracción: `DoubleHeap::pop`, en
     `ibex_DoubleHeap.h:334`.
   - Según eso, la repetición 0 no partiría del estado exacto.
   - Añadí una emulación de ese sorteo en la repetición 0.
   - **Error de método: cambié el programa antes de validar la herramienta de comprobación.**
3. **Corrida 2** (con el sorteo añadido).
   - Ya con lectura exacta, **I3 dio FAIL de verdad**: hija izquierda 45/49 (8,2 %). Está en `run2/checks.txt`.
   - El cambio había introducido un error real, y **la prueba I3 lo detectó**.
4. **Causa real.** Encontré dos cosas:
   - **El buffer por defecto no sortea nada.**
     - Es `CellBeamSearch` sobre dos `CellHeap` (`ibex_DefaultOptimizerConfig.cpp:206-208`).
     - Su `pop` no saca ningún número aleatorio. `DoubleHeap` no se usa en la configuración por defecto.
   - **Los fallos de la corrida 1 eran de la comprobación**, por dos razones:
     - el lector por defecto de pandas no es de ida y vuelta exacta, y cambia algunos valores `%.17g` en 1 ulp;
     - las comparaciones como texto trataban mal los NaN.
5. **Corrección.**
   - En la comprobación:
     - lectura con `float_precision="round_trip"` en `f51_checks.py` y `f51_analyze.py`;
     - igualdad que trata bien los NaN.
   - En el programa: se retiró el sorteo.
   - Con la lectura exacta, la corrida 1 da PASS en I1-I8 (`run1/checks.txt`), con las mismas cifras que la definitiva.
6. **Corrida 3** (binario definitivo).
   - I1-I8: PASS.
   - Sus tablas de sondas son **idénticas a las de la corrida 1 en 18/18**, salvo la CPU.
   - La corrida 2 difiere en todas las tablas de los niveles 1 y 2, como cabía esperar.

**Consecuencias:**
- **El sorteo de la corrida 2 habría desviado el protocolo**: la repetición 0 ya no sería el estado exacto de la
  búsqueda. Se revirtió antes de cualquier análisis.
- El binario definitivo cumple el §3 del prerregistro.
- Los datos de las corridas 1 y 2 se conservan en `data/f51_pilot/{probe,noprobe}_run{1,2}/` y en el respaldo.
- No intervienen en ningún análisis.

### 5.5 Problemas menores

- `gzip.open` no admite `mtime`. Se usa `gzip.GzipFile(..., mtime=0)`.
- En `f51_checks.py`:
  - una variable tapaba una función, lo que causaba un error de tipo;
  - y había un choque de nombres de columnas entre el plan y E1.
  - Ambos se corrigieron antes de la corrida 3.
- **Prueba sintética 2: el fallo era del generador, no del analizador.**
  - El generador de datos sintéticos aplicaba la asimetría de M1 de forma que bajaba d = min(f_L, f_R), y la prueba
    salía EQUIVALENTE.
  - Se corrigió el generador; el analizador no se tocó.

---

## 6. Decisiones de implementación en puntos que el prerregistro no fija (pendientes de confirmación)

Ninguna se tomó mirando resultados con las etiquetas reales, porque no se calcularon. Todas se aplican igual a e1 y a
e2. **No cambié el prerregistro.** Si prefieres otra lectura en alguno de los puntos B, hay que cambiar el programa o el
analizador, recompilar, repetir el piloto y actualizar los hashes de la enmienda.

### B. Afectan la definición de alguna métrica (pido confirmación explícita)

**B1. Hijas iniciales del nivel 2.** Afecta a P-B, no a P-A.
- **Implementación**: en cada copia del nivel 2 se contraen las dos hijas una tras otra, primero la izquierda y luego la
  derecha, como hace la búsqueda.
- En el nivel 1, en cambio, cada hija se contrae en su propia copia desde el estado de la decisión.
- **Consecuencia**: la hija derecha del nivel 2 parte de otro estado aleatorio que la del nivel 1.
  - Repetición 0: difiere en 11/98 pares (caja, elección).
  - Repeticiones 1-3: difiere en 40/294.
  - La hija izquierda es idéntica: 392/392.
  - Frente a la búsqueda, ambas versiones coinciden en 47/49.
- **Alternativa**: partir exactamente de las hijas del nivel 1. Exigiría guardar y restaurar el estado de `RNG`, cuyos
  miembros son privados. Haría falta cambiar la biblioteca o transferir la caja y sus propiedades entre procesos.
- **Recomiendo mantener la implementación.**
  - El prerregistro (§3.5) dice "desde las hijas contraídas de cada (e, r)" y no fija el orden.
  - La lectura secuencial imita la búsqueda.

**B2. Contracción del nivel 2.** Afecta a P-B.
- **Implementación**: además de los pasos hasta el contractor (§3), incluye otros dos pasos de `contract_and_bound`
  que no usan la UB:
  - el **evento CHANGE** (`ibex_Optimizer.cpp:276`);
  - la **prueba de caja ε** (`:303`).
- **Por qué:**
  - La búsqueda notifica CHANGE a toda celda antes de guardarla. Con él, `BxpActiveCtr::update` marca las
    restricciones como activas (`ibex_BxpActiveCtr.cpp:45-48`), y `BxpLinearRelaxArgMin` y `BxpSystemCache` actualizan
    sus cachés.
  - Sin CHANGE, las descendientes se contraerían con propiedades que la búsqueda nunca tiene.
  - La búsqueda descarta las cajas ε y su LB pasa a `uplo_of_epsboxes`. Sin esa prueba, la trayectoria intentaría
    bisecarlas.
  - La UB sigue congelada y no hay buscador de UB.
- **En el piloto**:
  - 0 cajas ε;
  - el efecto de CHANGE no se midió, porque no ejecuté ninguna variante sin él.
- **Recomiendo mantenerla.** Es la lectura de "contraer como en el §3" que reproduce lo que la búsqueda haría con esas
  celdas. En el nivel 1 no influye, porque CHANGE va después del contractor.

**B3. Celdas terminales en el nivel 2** (cajas ε o `NoBisectable`). Afecta a P-B.
- **Implementación**:
  - salen del montículo, pero **cuentan en el min LB**;
  - un subárbol con alguna celda terminal **no se considera cerrado**.
- El §4 dice "min LB de las abiertas" y "1 si no quedan celdas abiertas".
- **Riesgo de la lectura literal**: daría d = 1 a un subárbol que solo tiene cajas ε. Esas cajas no están eliminadas:
  la búsqueda conserva su LB.
- **En el piloto: 0 casos.**
- **Recomiendo mantener la implementación.**

**B4. −log Vrem cuando las dos hijas quedan eliminadas** (métrica secundaria).
- Vrem = 0, así que −log Vrem = +∞.
- **Implementación**:
  - ese trío (caja, elección, repetición) queda como NaN;
  - la pareja (caja, repetición) se omite en la Δ de esa caja;
  - la media de la caja usa las repeticiones restantes;
  - el número se informa (`n_both_eliminated_L1`).
  - En el nivel 2 se hace lo mismo con −log Vrem_k cuando el subárbol está cerrado.
- **En el piloto**: 115 de los 784 tríos del nivel 1 (14,7 %). Este conteo no distingue V1 de V2.
- **Sesgo**: se omiten justo los casos en que una elección elimina ambas hijas. La métrica `elim` sí los recoge.
- **Alternativas**: un tope para −log Vrem, o tratarlo como categoría aparte.
- Es secundaria y no entra en ningún veredicto.
- **Recomiendo mantenerla, informando el conteo**, pero es la decisión más discutible de las cuatro.

### A. Concreciones sin efecto en las métricas (para tu información)

- **A1.** Registro forzado mediante `force_var_rows`. Lo pide el §3.1; es pasivo (I1, I2, I6).
- **A2.** Un proceso por repetición, por el costo de `srand`. La semántica es la misma: cada copia parte del estado
  `srand(s_r)`. Lo comprueban I4 y la igualdad entre las corridas 1 y 3.
- **A3.** Cadena exacta de la semilla: `"F5-1|rng|{inst}|{tree}|{seed}|{row}|{r}"`, r = 1..7, con los 31 bits bajos del
  digest completo.
- **A4.** Réplicas `det1`/`det2` de las repeticiones 0 y 1. Así se prueban el estado exacto y el sembrado. En la
  muestra principal son 232 y 125 cajas.
- **A5.** Una elección no bisecable excluiría la caja, sin reemplazo y contando para las reglas de pérdida. Es una
  causa de exclusión que el §12 no prevé; en el piloto hubo 0 casos.
- **A6.** I5 se hace en línea (nodo, variable, camino, decisión) y fuera de línea (`v1_win` y `v2_win` del `.dec`).
- **A7.** SSR con un objeto `SmearSumRelative` nuevo, con el mismo sistema, `eps_x` y `OptimLargestFirst` (I7, 5/5).
- **A8.** Detalles fijos del analizador, ya incluidos en el hash de `f51_analyze.py`:
  - en M2, la estandarización por rangos se hace sobre los datos originales, y en cada réplica del bootstrap se
    vuelven a estimar los efectos fijos por (copia de instancia, árbol);
  - el orden de consumo del generador del bootstrap;
  - la tolerancia de 1e-12 en la prueba de cambio de signo.
- **A9.** En el piloto, el conjunto principal se forma con `--min-x 1`, solo para ejercitar el código, porque el piloto
  tiene 5 cajas X por (instancia, árbol). En las sondas principales se usa el valor por defecto 20, como dice el
  prerregistro.
- **A10.** El análisis exige lectura exacta de los CSV (§5.4).

---

## 7. Pruebas del analizador

### 7.1 Datos sintéticos

`f51_analyze_tests.py`, con B = 2000. Salida en `results/f51_pilot/analyze_tests.txt`. **0 fallos.** Una segunda
ejecución dio una salida idéntica.

| # | Escenario | Resultado esperado y obtenido |
|---|---|---|
| 1 | Pruebas unitarias | Cambio de signo exacto (2/8 y 1); Holm en 3 casos; tabla del §8 con sus 16 celdas; notas "patrón diferido" y "ventaja inmediata que se invierte" |
| 2 | Efecto favorable con mecanismo (M1 y M2 > 0) | FAVORABLE en P-A, P-B y global; "atribuible a la presión de cota"; \|θ\| ≥ SESOI; las secundarias se ejecutan |
| 3 | Favorable sin mecanismo | FAVORABLE, "no atribuible" |
| 4 | Desfavorable con M2 < 0 | DESFAVORABLE, "la presión de cota engaña" |
| 4b | Desfavorable con M2 > 0 | DESFAVORABLE, "sin atribución" |
| 4c | Significativo pero dentro de ±SESOI | EQUIVALENTE, "diferencia detectable pero trivial" |
| 5 | Δ = 0 con poco ruido | EQUIVALENTE |
| 6 | Instancias heterogéneas con media 0 | INCONCLUSO (no significativo) |
| 7-10 | Fallan R1 (signo opuesto por árbol), R4 (8 < 11 instancias), R3 sin R4 (una familia arrastra el signo) y R5 (el signo solo viene de `num_flag`) | INCONCLUSO o no FAVORABLE, con la regla correcta marcada |
| 11 | A/A descalibrado | FAVORABLE pasa a INCONCLUSO (inferencia mal calibrada) |
| 12 | P-A desfavorable y P-B favorable | INCONCLUSO, "patrón diferido" |
| 13 | Pérdidas | 11 % → se detiene; 5 % → continúa sin reemplazo; (instancia, árbol) entera → se detiene; < 15 instancias → se detiene; la lista de exclusiones se aplica y se cuenta |
| 14 | Sin UB y G ≤ 0 | Fuera del análisis principal; parte descriptiva con G′; se cuentan |
| 15 | Datos favorables con etiquetas permutadas | Ni FAVORABLE ni DESFAVORABLE |

### 7.2 Piloto con etiquetas permutadas (prereg §12)

- **Orden**: `f51_analyze.py --permute 20261217 --min-x 1 --min-inst 1`, con B = 10 000.
- **Salida**: `results/f51_pilot/permuted/`. Una segunda ejecución dio JSON y texto idénticos.
- **Cobertura**: el programa se ejecuta de principio a fin sobre tablas reales.
  - 4 (instancia, árbol), 2 instancias, 20 cajas principales;
  - pérdidas 0;
  - A/A, atribución, secundarias, estratos Y y N, y cajas sin UB.
- **Salida obtenida**:
  - P-A: INCONCLUSO (no significativo);
  - P-B: EQUIVALENTE;
  - global: EQUIVALENTE;
  - A/A sin rechazo.
- **Esto no se interpreta.**
  - Las etiquetas son nulas por construcción.
  - Con 2 instancias, la prueba de cambio de signo no puede rechazar: p ≥ 0,5.
  - El conjunto principal del piloto no es el del prerregistro.
  - El JSON solo contiene agregados de datos con el signo cambiado al azar.

### 7.3 Nulos y exclusiones sobre el piloto

`f51_pilot_null.py`, con B = 2000. Salida en `results/f51_pilot/pilot_null.txt`. **0 fallos.** Una segunda ejecución dio
una salida idéntica.

- 20 reetiquetados al azar (semillas 1-20): EQUIVALENTE 9 e INCONCLUSO 11. **Nunca FAVORABLE ni DESFAVORABLE.**
- Reglas de exclusión sobre tablas reales con etiquetas permutadas:
  - 1 de 20 cajas excluida (5 %): continúa con 19;
  - 3 de 20 (15 %): se detiene;
  - (harker, V2) entera: se detiene;
  - menos instancias que el mínimo: se detiene;
  - una caja con una copia fallida (I8): se excluye y no se reemplaza.

---

## 8. Estimación de tiempo y almacenamiento para las sondas principales

**Volumen:** 148 corridas de reproducción y 2218 cajas.
- Cajas por estrato: X 1429, Y 709, N 80.
- Cajas con réplica `det1` o `det2`: 335.

**CPU:**
- Reproducción hasta la fila de parada: ≈ 0,5 × la duración de la corrida registrada. En el piloto, la razón fue
  0,41-0,60. Total ≈ **2,0 h**.
- Sondas: ≈ **4,9 h**, un valor conservador.
  - `srand`: 7 semillas por caja, más 1 en las cajas con réplica. Unos 0,88 s cada una, en total ≈ 3,9 h.
  - Contracciones: unas 300 por caja, al costo medio por celda de cada corrida. Este modelo sobreestima el piloto en
    harker y launch.
  - En el piloto, el costo medido fue de 6,9-8,5 s por caja.
- **Total ≈ 6-7 h de CPU.**

**Reloj:**
- **≈ 1,7-2 h con 4 procesos**, en 4 núcleos.
- La corrida más larga dura ≈ 9 min (qp2, V1, s1), así que el reparto no la alarga.

**Almacenamiento:**
- Registros de la reproducción, comprimidos: ≈ 0,5 GB. Los de F4 de esas 148 corridas ocupan 536 MB, y la
  reproducción se detiene antes del final.
- Tablas de sondas: ≈ 7,1 KB por caja, ≈ 16 MB.
- El respaldo en `export/` duplica el total: **≈ 1 GB**.
- Espacio libre: 54 GB.

**Piloto:**
- Datos: 114 MB, incluidas las corridas 1 y 2, las dos ejecuciones de I2 y la prueba inicial.
- Respaldo: §10.

---

## 9. Hashes e integridad del prerregistro

**Hashes exigidos por el §0** (`ENMIENDA_F5-1-A.md`):

| Objeto | sha256 |
|---|---|
| `f51_run.cpp` | `311997c0…1ac1ae5` |
| Binario | `5b2a141b…6567e5e` |
| `f51_analyze.py` | `46197ab0…a54e08` |

- Al recompilar, el binario dio el mismo hash.
- Los hashes complementarios (biblioteca, diffs y scripts) están en la enmienda y en `HASHES_F5-1-A.txt`.

**Integridad, comprobada el 2026-12-17:**
- `HASHES_F5-1.txt` da OK en todos sus archivos, entre ellos `PREREG_F5-1.md` (`4a0793c0…`) y `DISENO_F5-1.md`
  (`fd724ef3…`).
- `plan_hashes.txt` da OK en 13/13.
- `git diff 5b05025` no muestra cambios en el prerregistro, el diseño, `f51_plan.py` ni `results/f51_plan/`.

---

## 10. Respaldo de los datos

- **Datos del piloto**: en `data/f51_pilot/` (fuera de git). Incluyen:
  - las corridas 1, 2 y 3, con y sin sondas;
  - I2 y I2 de la corrida 1;
  - los planes por corrida;
  - la prueba inicial;
  - los registros de los tres lanzamientos.
- **Copia en `export/`** (fuera de git):
  - `f51_pilot_data_5b05025be.tar`, con su `.sha256`;
  - `f51_build_5b05025be.tar.gz`: el binario definitivo, el prefijo de IBEX compilado (`libibex.a` y cabeceras) y
    los registros de compilación, para usar **el mismo binario** en las sondas principales;
  - `MANIFEST.txt`, con el sha256 y el tamaño de cada archivo respaldado.
- En git solo se publican el código, los scripts, la enmienda, este informe y las salidas de texto pequeñas de
  `results/f51_pilot/`.

---

## 11. Distinciones metodológicas (se mantienen para toda F5-1)

- Un beneficio inmediato de la bisección (P-A, nivel 1) **no implica** una mejora del rendimiento global.
  - F5-1 mide la calidad local de la decisión en la misma caja, con la UB congelada y sin buscador de UB.
  - No mide tiempo, nodos ni el efecto sobre el resto del árbol.
- Las repeticiones y las cajas de una instancia **no son problemas independientes**.
  - La unidad de inferencia es la instancia (θ con igual peso por instancia, bootstrap en dos etapas y cambio de signo
    por instancia).
  - Las repeticiones solo se promedian dentro de la caja.
- Un resultado **INCONCLUSO no demuestra equivalencia**. La equivalencia exige que el IC90 esté dentro de ±SESOI.
- Un resultado **significativo no implica una magnitud relevante**. Por eso existe la categoría "diferencia
  detectable pero trivial" (prueba 4c).
- Si M1 y M2 resultan favorables, se leerán como **evidencia coherente con el mecanismo** de presión de cota, no como
  una demostración causal.
- La marca `num_flag` usa una estimación del error de SoPlex. **No es una cota demostrada.**

---

## 12. Recomendación

**Desde el punto de vista técnico, estamos preparados para las sondas principales:**
- I1-I8 dan PASS y no hubo cajas excluidas.
- Las sondas son reproducibles entre réplicas y entre dos ejecuciones completas.
- La búsqueda no se altera.
- El analizador cubre todas las ramas de decisión y no produce veredictos favorables ni desfavorables bajo el nulo.

**Antes de ejecutarlas necesito:**
1. **Tu confirmación de las decisiones B1-B4 del §6**, o la lectura que prefieras.
   - Si cambias alguna, habrá que modificar el programa o el analizador, repetir el piloto y renovar los hashes de la
     enmienda.
   - En ese caso no ejecutaré nada sin consultarte.
2. **Tu autorización explícita** para las sondas principales, el análisis y `F5-1_INFORME.md` (prereg §13.3).

Las sondas principales se ejecutarían:
- con el binario `5b2a141b…` y el analizador `46197ab0…`;
- sobre las 148 corridas de `run_stops.csv`;
- sin tocar la reserva de F5-2 ni `bearing`.
