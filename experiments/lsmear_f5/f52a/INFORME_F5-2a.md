# F5-2a: viabilidad de COCONUT. Lector `.nl`, validación de la conversión y G2

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`.
- **Alcance autorizado**: respaldos, validación de la infraestructura, cribado con V1 y revisión del diseño. No se
  ejecutó V2 ni V2-N en ninguna instancia, y no se modificó ninguna heurística.
- **Prerregistro**: `PREREG_F5-2a.md`, con las enmiendas A1, A2 y **A3**. Hashes en `prereg_hashes_f52a.txt`.
- **Actualización 2026-12-21**:
  - el equipo aprobó la enmienda A3, publicada antes del cribado (commit `bc8a0e4c7`);
  - **G2-A3: PASA**: launch queda como defecto demostrado del modelo fuente y se excluye;
  - el cribado de COCONUT se ejecutó **solo con V1**: §11-§13 (los §0-§9 describen el estado del 2026-12-19 y se
    conservan como registro);
  - **población DEFINITIVA**: **K = 15 familias en R** (9 con las hs unidas). Como K < 20, F5-2 queda como estudio de
    estimación y robustez.

## 0. Resumen

| Paso | Resultado |
|---|---|
| Lector | El **lector AMPL oficial de IBEX** (historial del repositorio, commit `fb9eb5b37`), con 6 parches documentados (P1-P6). Se construye solo desde el repositorio (`build.sh`) |
| Pruebas de operadores | 6 modelos positivos de Pyomo con 3 evaluadores independientes: discrepancia ≤ 9·10⁻¹⁶. Los 2 negativos se rechazan como se esperaba |
| Validación de las 98 `.nl` | 96 convertidas; **93 VALIDADAS** (V-a, V-b, V-c) |
| Instancias candidatas | **77** candidatas al cribado; 17 excluidas, con motivo; 4 solo para validar |
| G1 (firmas, informativo) | ex2_1_8 coincide. dualc1, ex2_1_7 y launch son formulaciones distintas |
| **G2 (decisivo)** | **FALLA en launch**: el convertido es INFEASIBLE; el original de GLOBALLib termina SUCCESS. dualc1, ex2_1_7 y ex2_1_8 pasan |
| Causa de G2 | **No es un error de conversión.** El propio `launch.nl` de COCONUT es infactible dentro de sus cotas. Se comprobó en tres niveles independientes, uno de ellos con aritmética sobre el texto del archivo |
| Consecuencia (regla prerregistrada, §5) | **F5-2a se detiene. No se cribó COCONUT.** La decisión de cómo seguir corresponde al equipo (§9) |

**En una frase**: la conversión `.nl → .bch` es fiel. Sin embargo, G2 mostró que un modelo de COCONUT puede no ser el
problema que su nombre indica, y la regla fijada de antemano obliga a parar y consultar.

## 1. Lector elegido y reproducibilidad

**Alternativas evaluadas** (`PREREG_F5-2a.md` §1):
- el lector NL de SCIP (sobre ampl/mp);
- CasADi `import_nl`;
- Pyomo.

Las tres exigen escribir un traductor propio a Minibex, y Pyomo además no lee `.nl`.

**Elegido**: `plugins/ampl/src/system/ibex_AmplInterface.cpp`, de J. Ninin, adaptado del lector de Couenne.
- Construye un `ibex::System` directamente desde el grafo de expresiones de la ASL de AMPL (versión 20170722), que
  es la implementación de referencia del formato.
- IBEX 2.8.8 conserva el enganche `_IBEX_WITH_AMPL_` (`src/optim/ibex_Optimizer04Config.cpp:38-62`).
- `System::minibex(false)` escribe cada número con sus bits IEEE-754 exactos. Así el binario congelado `f4_run` lee
  las instancias sin ningún cambio.

**Reproducibilidad**: `build.sh <prefijo IBEX> <dir de trabajo> <dir de binarios>` hace todo lo siguiente.
1. Extrae el lector y la ASL con `git archive fb9eb5b37`.
2. Comprueba que los archivos usados son los originales más los diffs registrados (`AmplInterface_*.diff`, con
   etiquetas fijas). Si difieren, se detiene.
3. Compila la ASL y los tres programas: `nl2bch` (conversor), `nlcheck` (validador independiente) y `bchsig`
   (firmas).

IBEX es el prefijo congelado de F4 (`prefix-f4`), el mismo que usa `f4_run`.

## 2. Cambios al lector y enmiendas

| Id | Cambio | Motivo |
|---|---|---|
| P1 | `std::unordered_map` | Compilar con gcc 13 |
| P2 | Un rango `lb ≤ g ≤ ub` se escribe como dos desigualdades | El original escribía `g − [lb,ub] = 0`. `NormalizedSystem` lo convierte en `ub − ε ≤ g ≤ lb + ε`, que es infactible para la búsqueda de factibles en un punto |
| P3 | Se omiten los coeficientes lineales nulos | Puntero colgante en el original |
| P4 | Una variable definida puede referirse a otra variable definida | Índice fuera de rango en el original |
| P5 | `log(` → `ln(` en el texto Minibex | El impresor escribe `log` (`ibex_ExprPrinter.cpp:121`), pero el analizador solo acepta `ln` (`lexer.l:59`) |
| P6 (A1) | Sin restricciones, no se escribe el `end` final | La gramática lo rechaza (`parser.yc:216-220`) |

**A1** (tras la 1.ª pasada de conversión, antes de cualquier optimización):
- añade P6;
- comprueba el código de retorno de `fg_read`: ssnlbeam y model_opti no se pueden leer con la ASL.

**A2** (tras la 2.ª pasada, antes de cualquier optimización):
- **Error del validador.** `nlcheck` evaluaba todas las restricciones a la vez con `eval_vector`.
- En IBEX, una sola componente indefinida vacía el vector entero (`ibex_Eval.cpp:101-105`), así que una restricción
  indefinida a la vez en la ASL y en IBEX contagiaba un falso «dominio distinto» a todas las demás.
- Ahora cada restricción se evalúa por separado. **Ningún umbral cambió.**
- Efecto (por transparencia):
  - **synthes1** pasó de excluida (180 discrepancias de dominio, todas por contagio) a VALIDADA;
  - concon y mconcon siguen excluidas, ahora con 4 discrepancias reales en lugar de 11.

Además, A2 aplicó la regla de §6 dentro de COCONUT: un representante por grupo de firmas iguales. Antes, el script
solo listaba esos grupos.

**Detalle menor**: la cabecera de `validation_summary.txt` menciona solo «enmienda A1», porque el texto está dentro
de `f52a_validate.py`, cuyo hash ya estaba registrado. La salida corresponde a A1 + A2.

## 3. Pruebas de operadores (`f52a_optests.py`, `results/f52a/optests_report.json`)

Pyomo escribe 8 modelos `.nl`. Pyomo es un escritor independiente de la ASL y de IBEX. Hay tres evaluadores (ASL,
IBEX y Pyomo), en 300 puntos.

| Modelo | Cubre | Resultado |
|---|---|---|
| arith | `+ − * /`, menos unario, `abs` | ok, discrepancia ≤ 1,8·10⁻¹⁶ |
| transc | `sqrt exp log log10 sin cos tan sinh cosh tanh asin acos atan` | ok, ≤ 4,4·10⁻¹⁶ |
| pow | potencias entera, real, variable y constante^expresión | ok, ≤ 1,6·10⁻¹⁶ |
| range_max | rangos (P2), `max`, variable libre, maximización | ok, ≤ 8,9·10⁻¹⁶ |
| defvar | variables definidas anidadas (P4) | ok, 0 |
| unconstr | sin restricciones (P6) | ok, 0 |
| integer (negativo) | variable entera | EXCLUIDA (código 3), como se esperaba |
| ifthen (negativo) | `if-then-else` | El lector falla sin `.bch`, como se esperaba |

## 4. Validación de las 98 instancias (`f52a_validate.py`, `results/f52a/validation.csv`)

**Criterios** (§4, fijados antes):
- **V-a**: `nl2bch` termina sin error.
- **V-b**: la estructura es idéntica: variables, dominios bit a bit, la secuencia `= / ≥ / ≤` y el objetivo.
- **V-c**: se compara la ASL con IBEX en 300 puntos con semilla 20261219. Para cada función se exigen:
  - ≥ 30 puntos válidos;
  - `max_disc ≤ 1e-8`;
  - ningún punto con dominio distinto;
  - ningún punto con error de la ASL e IBEX finito.

**Resultado de las validadas**:
- discrepancia máxima 1,42·10⁻¹¹;
- puntos válidos por función ≥ 255;
- 2 instancias con rangos, 11 con variables definidas, 1 maximización y 5 sin restricciones.

**Instancias excluidas y motivo** (las 4 compartidas con GLOBALLib son solo de validación y nunca entran en el pool):

| Instancia | Motivo | Causa verificada |
|---|---|---|
| model_opti | La ASL no puede leer el archivo | El archivo está truncado: «premature end of file» |
| ssnlbeam | La ASL no puede leer el archivo | «bad line 387» en el propio `.nl` |
| concon, mconcon | V-c: 4 puntos con dominio distinto | La ecuación de flujo `x·\|x\|^0,852`. IBEX define la potencia real como `exp(c·ln u)` (`src/symbolic/ibex_Expr.h:1833-1835`), que no está definida en u = 0; la ASL da `0^0,852 = 0`. En el punto medio de la caja, que es simétrica, x = 0 exactamente. Esto también afectaría a las sondas de factibilidad de IbexOpt en puntos medios |
| cresc4 | V-c: 7 puntos con error de la ASL e IBEX finito, en el objetivo | El objetivo tiene `acos` de una expresión racional. En esos puntos la ASL informa un error de evaluación, y la evaluación por intervalos de IBEX, que recorta el argumento al dominio, da un valor finito. Mecanismo probable: el argumento sale de [−1, 1] en coma flotante. No se aisló punto por punto |
| haldmads | Posible duplicado de wall (GLOBALLib) | Firma D2 |
| hs104 | Posible duplicado de ex7_2_4 | Firma D2 |
| hs106 | Posible duplicado de ex7_2_3 / ex3_1_1 / ex5_4_2 | Firma D2. HS106 es el problema del intercambiador de calor, el mismo que ex7_2_3 |
| hs100, hs100lnp, hs100mod | Duplicados dentro de COCONUT: representante dipigri | Misma firma. hs100 es duplicado confirmado (también coinciden las restricciones) |
| hs095, hs096, hs098 | Posibles duplicados de hs097 | Mismo objetivo, variables y dominios; cambian las restricciones (datos distintos) |
| polak1, polak4 | Posibles duplicados de polak5 | Firma igual. Puede ser una colisión espuria: el objetivo minimax es una variable auxiliar. Se excluyen por la regla prudente |
| prodpl0 | Posible duplicado de prodpl1 | Firma igual |

**Lo que la validación garantiza y lo que no.**
- V-c compara dos lecturas del **mismo archivo**. Garantiza que el `.bch` es el modelo del `.nl`.
- **No** garantiza que el `.nl` sea el problema que su nombre indica. Esa distinción es la que G2 puso a prueba (§6).

## 5. Duplicados, familias y contacto

**Por nombre:**
- los grupos de reformulación de `f52a_lib.py`;
- las 4 compartidas con GLOBALLib, solo de validación.

**Familias** (regla principal):
- Cada problema de Hock-Schittkowski es su propia familia; las familias explícitas son dualc, polak, makela, prodpl,
  orthreg, avgas, eig, disc y himmel.
- Sensibilidad prerregistrada: todas las hs/s en una sola familia `hs`.
- Las 77 candidatas forman **65 familias** con la regla principal y **37** con hs unidas (29 instancias hs).

**Contacto con V2** (nunca van a la reserva; se marcan):
- dualc2, dualc5 y dualc8, por dualc1 (F4-2 E);
- himmelbk, por himmel16 (desarrollo).

**D3** (bandera por coincidencia de óptimo): requiere el cribado, así que no se aplicó.

## 6. G1 y G2: las cuatro instancias compartidas con GLOBALLib

### G1, firmas (informativo; `results/f52a/g1_firmas.tsv`)

| Instancia | Convertida (COCONUT) | Original (GLOBALLib) | Lectura |
|---|---|---|---|
| ex2_1_8 | 24 var, 10 =, mismos dominios y objetivo | igual | Mismo modelo. El objetivo difiere en la 10.ª cifra porque el `.bch` original redondea los coeficientes en decimal |
| dualc1 | 9 var, 13 restricciones | 9 var, 215 restricciones; mismos dominios y objetivo | El `.nl` tiene 202 desigualdades menos. Posiblemente las eliminó el presolve de AMPL; no se verificó |
| ex2_1_7 | dominios `[0, +∞)` | dominios `[0, 1e8]` | Los `.bch` de GLOBALLib acotan en 1e8; el `.nl` no |
| launch | 25 var; 9 =, 10 ≤, 9 ≥, 1 rango | 38 var; 22 =, 6 desigualdades | Otra formulación, con 13 variables menos |

### G2, decisivo (`results/f52a/g2_report.txt`): V1, semilla 1, 60 s

| Instancia | Convertida | Original | G2 |
|---|---|---|---|
| dualc1 | SUCCESS [6150,10; 6156,25], 1128 celdas | SUCCESS [6149,77; 6155,92], 994 celdas | ok, se cortan |
| ex2_1_7 | SUCCESS [−4154,565; −4150,410], 2460 celdas | idéntico, 2460 celdas | ok |
| ex2_1_8 | SUCCESS [15623,38; 15639,00], 1614 celdas | SUCCESS, mismo intervalo, 1850 celdas | ok |
| **launch** | **INFEASIBLE**, 0 celdas | SUCCESS [2255,54; 2257,80], 174 celdas | **FALLA** |

### Diagnóstico de launch: el lector es fiel; el modelo fuente no

Son diagnósticos posteriores a G2, no prerregistrados. No seleccionan ninguna instancia.

1. **Con IBEX** (`ctrdiag.cpp`): en el sistema normalizado, las restricciones 2, 4 y 6, que son las mitades de las
   igualdades 1, 2 y 3, vacían la caja **cada una por sí sola**. Por ejemplo, `−f − ε` vale como mínimo 15,3 en toda
   la caja.
2. **Solo con el texto del `.nl`**, sin la ASL y sin IBEX (`diag_launch_nl.py`; `results/f52a/g2_diag_launch.txt`).
   La restricción C1 del archivo es

   `mf1·inw + 20·mf1 − inw − x1 − x8 − x11 − x15 − x18 = 20`, con `mf1 ∈ [0,25; 0,3]`, `inw ∈ [2,5; 4]` y las
   demás variables ≥ 1e-8.

   El máximo del lado izquierdo en la caja es **4,25 < 20**. C2 y C3 dan 4,025 y 2,225. El modelo del archivo es
   infactible tal como está escrito.
3. **Comparación con GLOBALLib.**
   - En `medium/launch.bch` la misma relación pasa por una variable libre: `x11 = x4 + … + x10 + 20` y
     `(1 − x23)·x11 = x7`.
   - Al eliminar x11 aparecen términos bilineales `mf1·(x7 + …)` que en el `.nl` de COCONUT no están.
   - El `.nl` parece una versión defectuosa del modelo. Es solo una interpretación: no tenemos la fuente AMPL de
     COCONUT.

La conversión reproduce fielmente el `.nl`: V-c da discrepancia 0 en 300 puntos y la estructura es idéntica.
IbexOpt **demuestra correctamente** que ese modelo es infactible.

**¿Hay más casos groseros?** HC4 en la caja inicial, sobre las 96 convertidas (`results/f52a/root_hc4.txt`):
- **launch es la única vacía** en la raíz;
- 90 no vacías;
- 5 sin restricciones.

Esta prueba solo detecta defectos groseros. Un modelo fuente alterado pero factible no se detectaría.

## 7. Qué dice la regla prerregistrada y qué se hizo

> §5: «Si G2 falla en alguna de las cuatro instancias, F5-2a se detiene: no se criba COCONUT y se informa.»

- Se cumplió: **el cribado no se ejecutó**. `run_f52a_screen.sh screen` exige que `g2_report.txt` empiece por
  `G2: PASA`.
- Están escritos, probados con un cribado sintético en una copia y con su hash registrado antes de G2:
  - el script del cribado y de la selección (`f52a_select.py`);
  - la lista de 77 candidatas.

  Si el equipo decide seguir, se usarán sin cambios.
- **Lo único que la selección ya permite saber sin COCONUT** es la parte de U1 (GLOBALLib), que no depende del
  cribado nuevo:
  - **U1 tras topes**: R = ex8_5_6, hhfair, process, srcpm; D = chakra, ex5_2_5, ex6_2_5, ex6_2_7, ex8_4_6, ex8_4_8,
    polygon25, qp1. Los topes dejan fuera ex8_4_2 y ex8_4_5;
  - **reserva H de U1**: hhfair (R) y polygon25 (D);
  - **E de U1**: 3 familias en R (ex8_5, con contacto; process; srcpm) y 5 en D.

## 8. Por qué G2 era decisivo, y qué significa este fallo

G2 debía detectar errores **de conversión** con una prueba de extremo a extremo. Lo que detectó es otra cosa: el
archivo fuente de COCONUT **no es el mismo problema** que GLOBALLib (y además es infactible).

**Implicaciones:**
- **Para el lector**: ninguna.
  - Tres de las cuatro instancias reproducen el óptimo de GLOBALLib; ex2_1_7 lo hace con un árbol idéntico.
  - La cuarta se convierte fielmente.
- **Para COCONUT como fuente**:
  - Ya hay dos archivos ilegibles (model_opti truncado; ssnlbeam con una línea inválida) y un modelo infactible
    (launch).
  - La calidad de los archivos de esta copia no está garantizada.
  - Para comparar V1 y V2, un modelo alterado pero bien planteado sigue siendo un problema de prueba válido, porque
    los dos brazos corren el mismo `.bch`.
  - Pero entonces el nombre deja de identificar el problema. Eso afecta a las familias, a los duplicados y a la
    validez externa.
- **Para la regla**: obligaba a detenerse. **No la reinterpreto por mi cuenta** después de ver el resultado.

## 9. Opciones para el equipo

| Opción | Qué implica | Riesgo |
|---|---|---|
| **A. Enmienda A3 y cribar COCONUT** | Separar en G2 «error de conversión» (sigue siendo motivo de parada) de «defecto demostrado del modelo fuente» (excluye solo esa instancia). Añadir la regla «cualquier instancia vacía en la raíz o INFEASIBLE en el cribado queda fuera», que ya excluye el cribado. Usar sin cambios `run_f52a_screen.sh`, `f52a_select.py` y la lista congelada | Un modelo fuente alterado pero factible pasaría sin ser detectado. Mitigación parcial: la bandera D3 (óptimo igual a GLOBALLib) y la revisión por familias |
| **B. Prescindir de COCONUT** | F5-2 solo con U1 (GLOBALLib) | Muestra insuficiente para no inferioridad: 3 familias en R tras la reserva (ver `F5-2_DISENO.md` §6). Solo cabe el «plan B» (robustez) |
| **C. Otra fuente** (por ejemplo MINLPLib, que publica `.nl`) | El lector ya validado sirve tal cual | Requiere habilitar el host de red. Muchas instancias de MINLPLib derivan de GLOBALLib y serían duplicados. Hay que repetir F5-2a con su propio prerregistro |

Mi recomendación, con sus límites, está en `F5-2_DISENO.md` §10. **La potencia condiciona cualquiera de las tres
opciones**: incluso con COCONUT, la no inferioridad con un margen del 10 % necesita del orden de 30 familias en R.

## 10. Archivos

| Archivo | Contenido |
|---|---|
| `PREREG_F5-2a.md`, `prereg_hashes_f52a.txt` | Prerregistro, enmiendas A1 y A2, y hashes por momento |
| `build.sh`, `ibex_AmplInterface.{h,cpp}`, `AmplInterface_*.diff` | Lector y construcción reproducible |
| `nl2bch.cpp`, `nlcheck.cpp`, `bchsig.cpp` | Conversor, validador independiente y firmas |
| `f52a_lib.py`, `f52a_optests.py`, `f52a_validate.py`, `run_f52a_convert.sh` | Definiciones, pruebas de operadores, validación y conversión |
| `run_f52a_screen.sh`, `f52a_g2.py`, `f52a_select.py`, `lists/` | G2, cribado y selección. `lists/F52_E.txt` y `lists/F52_H.txt` son la población congelada (§13) |
| `f52a_source_cert.py`, `f52a_source_cert_tests.py`, `f52a_g2_a3.py`, `f52a_population_summary.py` | Enmienda A3: certificado del modelo fuente, G2-A3 y resumen de la población |
| `ctrdiag.cpp`, `diag_launch_nl.py` | Diagnósticos posteriores a G2 |
| `bch/` | Las 96 conversiones (`.bch`) |
| `../results/f52a/` | Salidas: `convert/`, `check/`, `validation.*`, `sig_*.tsv`, `g1_firmas.tsv`, `g2_*`, `g2_diag_launch.txt`, `root_hc4.txt`, `optests_report.json`, `runs_log.txt` |
| `../results/f52a/` (A3 y cribado) | `source_cert_tests.txt`, `g2_a3_cert.tsv`, `g2_a3.csv`, `g2_a3_report.txt`, `screen_s1_t60.tsv`, `population.{csv,txt}`, `population_summary.txt`, `screen_infeasible_cert.tsv` (vacío: no hubo INFEASIBLE), `screen_diag_crash.txt` |

**Para reproducir**, desde la raíz del repositorio (se necesita `prefix-f4` y `f4_run` congelado, sha `875183…c29f`):

```bash
bash experiments/lsmear_f5/f52a/build.sh <prefix-f4> <trabajo> <bin>
```

```bash
bash experiments/lsmear_f5/f52a/run_f52a_convert.sh <bin>
```

```bash
cd experiments && python3 -I lsmear_f5/f52a/f52a_validate.py
```

```bash
bash experiments/lsmear_f5/f52a/run_f52a_screen.sh <f4_run> g2
```

```bash
bash experiments/lsmear_f5/f52a/run_f52a_screen.sh <f4_run> g2a3
```

```bash
bash experiments/lsmear_f5/f52a/run_f52a_screen.sh <f4_run> screen
```

## 11. Enmienda A3 y G2-A3 (2026-12-21)

**Orden de los hechos**, verificable con los commits y las marcas de tiempo de `prereg_hashes_f52a.txt`:
1. A3 se redactó con el resultado de G2 a la vista (`PREREG_F5-2a.md`, sección «Enmienda A3», que lo declara).
2. A3 se publicó (`bc8a0e4c7`) antes de ejecutar G2-A3 y el cribado.
3. G2-A3 se ejecutó sin ninguna corrida de optimización nueva.
4. Después, el cribado.

**Qué añade A3:**
- tres clases de discrepancia:
  - **EC**, error de conversión: detiene F5-2a;
  - **IN**, incompatibilidad no explicada: detiene F5-2a;
  - **DF**, defecto demostrado del modelo fuente: se excluye la instancia;
- un criterio verificable para DF (validación + certificado exacto del texto del `.nl` + V1 INFEASIBLE);
- la declaración de que la fidelidad de la conversión no garantiza la fidelidad al problema publicado.

**Qué no cambia:** tolerancias, listas, semillas y scripts congelados. Solo `run_f52a_screen.sh` se modificó, con el
nuevo hash registrado.

**El certificado** (`f52a_source_cert.py`):
- lee el texto del `.nl` sin ASL, sin el lector de IBEX y sin IBEX;
- evalúa cada restricción por intervalos con aritmética racional exacta;
- certifica solo si la envolvente queda a más de 1e-6 relativo del conjunto exigido;
- pasa sus 8 pruebas (`results/f52a/source_cert_tests.txt`).

Aplicado a los 98 archivos, solo certifica launch.

**G2-A3** (`results/f52a/g2_a3_report.txt`): **PASA**.

| Instancia | Clase | Motivo |
|---|---|---|
| dualc1, ex2_1_7, ex2_1_8 | PASA | Criterio original de G2 |
| launch | **DF** | Restricciones 1, 2 y 3: cuerpo ≤ 4,70 / 4,46 / 2,54 en toda la caja, frente a «= 20» (holguras 15,3 / 15,5 / 17,5; `g2_a3_cert.tsv`); V1 sobre el convertido: INFEASIBLE |

- No hubo ninguna EC ni IN, y 3 ≥ 2 instancias pasan el criterio original.
- El registro original («G2: FALLA») se conserva intacto, con sus hashes.

## 12. Cribado de COCONUT con V1 (2026-12-21)

**Configuración**: 77 candidatas de la lista congelada; `f4_run` congelado (sha verificada); **solo V1**; semilla 1;
60 s; 4 procesos; 3 GB; carga inicial 0,21. Duró 13 min (20:32:32-20:45:32 UTC, `runs_log.txt`). Salida: `results/f52a/screen_s1_t60.tsv` (sha256 en
`population.txt`).

| Resultado | n | Instancias |
|---|---|---|
| **R** (SUCCESS, ≥ 50 celdas, LP ≥ 0,5) | 19 | |
| **D** (TIME_OUT, LP ≥ 0,5) | 14 | |
| Fuera: TIME_OUT con LP < 0,5 | 20 | |
| Fuera: SUCCESS con LP < 0,5 | 10 | |
| Fuera: SUCCESS con < 50 celdas | 11 | |
| Fuera: UNBOUNDED_OBJ | 2 | 3pk, modele_opti |
| Fuera: CRASH | 1 | robot |
| **INFEASIBLE** | **0** | Por eso `screen_infeasible_cert.tsv` está vacío y la población es **DEFINITIVA** (A3.5) |

**Estados anómalos** (`results/f52a/screen_diag_crash.txt`). Ninguno es un error de conversión: las tres instancias
están VALIDADAS.
- **robot**: IBEX no respeta el límite de 60 s, con variables en (−∞, +∞) y sin/cos. La salvaguarda de 240 s detiene
  la corrida. Se reprodujo con una corrida aparte de V1.
- **3pk y modele_opti**: UNBOUNDED_OBJ significa «posiblemente no acotado». IBEX lo informa cuando alguna caja no
  bisecable tiene cota inferior −∞ (`src/optim/ibex_Optimizer.cpp:536-537`). En 3pk, un problema de mínimos cuadrados
  con dominios libres, es un artefacto de los dominios no acotados.

Las tres quedan fuera por la regla prerregistrada (§7), sin cambios.

**Bandera D3** (revisada a mano):
- aircraftb, makela3, makela4 y matrix2 quedan fuera de todos modos;
- **dixchlng** (en H) coincide en óptimo (≈ 0) con rosenbrock10, ship-1 y ex14_1_7, pero tiene 5 restricciones,
  frente a 10, 15 y 17, y otro objetivo. Es una coincidencia del valor 0, **no un duplicado**.

## 13. Población final de F5-2 (`results/f52a/population.txt`, `population_summary.txt`)

**COCONUT, de 98 archivos a la población:**
- 2 no legibles por la ASL;
- 3 no validados (V-c);
- 12 duplicados (de GLOBALLib o dentro de COCONUT);
- 4 solo para validar (de ellos, launch es DF);
- 77 cribados: 44 fuera, 19 R y 14 D;
- los topes por familia no recortaron ninguna instancia de COCONUT.

**Elegibles antes de la reserva** (representante por grupo y topes):

| Fuente | R: instancias / familias (principal; hs unidas) | D: instancias / familias (principal; hs unidas) |
|---|---|---|
| GLOBALLib (U1) | 4 / 4 (4) | 8 / 6 (6); ex8_4_2 y ex8_4_5 recortadas por el tope de D |
| COCONUT (U2) | 19 / 17 (9) | 14 / 14 (7) |
| **Total** | **23 / 21 (13)** | **22 / 20 (13)** |

**Tipo de familia** (todas las elegibles, regla principal):
- **33 nuevas**;
- **4 relacionadas con desarrollo**: ex6_2, ex8_4, ex8_5 y himmel (himmel16 fue instancia de desarrollo);
- **3 con contacto previo con V2** en F4-2 E: ex5_2, qp y dualc (dualc1).

**Reserva H** (un tercio de las familias sin contacto, por estrato; `lists/F52_H.txt`, sha256 `3ac93264…`):
**11 instancias en 11 familias**, que no se tocan.
- R (6): hhfair (U1), core1, dipigri, dixchlng, hs088, hs099;
- D (5): polygon25 (U1), hs103, hs107, mistake, s365mod.

**Conjunto de evaluación E** (`lists/F52_E.txt`, sha256 `afed1fad…`): 34 instancias.

| Estrato | GLOBALLib | COCONUT | Familias (principal) | Familias (hs unidas) | Nuevas / desarrollo / contacto V2 |
|---|---|---|---|---|---|
| **R** | 3: ex8_5_6, process, srcpm | 14: avgasa, avgasb, dualc2, dualc5, himmelbk, hs056, hs109, hs113, hs114, hs116, hs119, genhs28, odfits, pentagon | **15** | **9** | 12 / 2 (ex8_5, himmel) / 1 (dualc) |
| **D** | 7: chakra, ex5_2_5, ex6_2_5, ex6_2_7, ex8_4_6, ex8_4_8, qp1 | 10: batch, dualc8, fccu, hs101, hs102, hs108, hs112, hs117, portfl1, prodpl1 | 15 | 11 | 10 / 2 (ex6_2, ex8_4) / 3 (ex5_2, qp, dualc) |

**Recuento de familias de Hock-Schittkowski** en E-R:
- **regla principal** (cada problema HS es su familia): **K = 15**, tamaños 13 × 1 y 2 × 2 (avgas, dualc);
- **hs unidas** (todas en una familia «hs»): **K = 9**, tamaños 6 × 1, 2 × 2 y 1 × 7 (la familia hs agrupa hs056,
  hs109, hs113, hs114, hs116, hs119 y genhs28).

**Limitaciones de la composición:**
1. **7 de los 15 valores de familia de R son problemas HS de COCONUT.** Si se comportan como una sola familia (la
   regla hs unidas), K efectivo baja a 9.
2. **Con las hs unidas, la reserva no es disjunta por familias.** La familia hs tiene instancias en E (7 en R y 5 en
   D) y en H (hs088, hs099, hs103, hs107, s365mod). Además tiene contacto con F4-2 E (hs071). La reserva se fijó con
   la regla principal, como estaba prerregistrado; esta limitación se declara para la generalización futura.
3. **Las instancias de R son fáciles para V1 con 60 s**: mediana ≈ 1 s y 13 de 17 por debajo de 10 s. A 300 s, los
   tiempos de R son cortos y el ruido de medición relativo pesa más (C3).
4. Ninguna instancia de E coincide con una de F4-2 E. Sí comparten familia ex8_5 y dualc (dualc1), y con las hs
   unidas también hs (hs071).
