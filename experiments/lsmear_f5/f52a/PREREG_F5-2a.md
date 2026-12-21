# F5-2a: prerregistro de la conversión, la validación y el cribado de COCONUT (solo V1)

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`.
- **Momento**: este documento se escribió **antes** de tres cosas:
  - convertir, validar o calcular firmas de cualquiera de las 98 instancias `.nl` de
    `benchs/optim/coconutbenchmark-library2`;
  - ejecutar cualquier corrida con ellas.

  Hasta ese momento solo se había hecho:
  - leer la lista de nombres;
  - compilar las herramientas;
  - las pruebas de operadores con modelos sintéticos de Pyomo (§3).
- **Alcance**:
  - En F5-2a no se ejecuta V2 ni V2-N en ninguna instancia.
  - El único brazo que se corre es V1: `f4_run` congelado, sin opciones.
  - No se modifica ninguna heurística.
  - bearing sigue excluida.

## 1. Lector elegido y alternativas consideradas

| Opción | Evaluación |
|---|---|
| **Lector AMPL oficial de IBEX** (`plugins/ampl/src/system/ibex_AmplInterface.cpp`, J. Ninin, adaptado del lector de Couenne; última versión en el commit `fb9eb5b37` del historial de este repositorio). Incluye la ASL de AMPL (versión 20170722) | **Elegido** |
| Lector NL de SCIP (sobre ampl/mp), CasADi `import_nl`, Pyomo | Exigen escribir un traductor propio de sus expresiones a Minibex. Pyomo solo escribe `.nl`; no lo lee |

**Por qué se eligió el lector oficial de IBEX:**
- Construye directamente un `ibex::System` a partir del grafo de expresiones de la ASL, que es la implementación de referencia de `.nl` (D. M. Gay).
- El código actual de IBEX 2.8.8 todavía lo contempla (`src/optim/ibex_Optimizer04Config.cpp:38-62`, `_IBEX_WITH_AMPL_`).
- El resultado se escribe en Minibex con `System::minibex(false)`, que guarda cada número con sus bits IEEE-754 exactos (`#...` en hexadecimal).
- Así el binario congelado `f4_run` lee las instancias **sin ningún cambio**.

**Cómo se construye.** El script `build.sh` saca el lector y la ASL del propio historial del repositorio (`git archive fb9eb5b37`). Antes de compilar, comprueba que los archivos usados son los originales más el diff registrado (`AmplInterface_*.diff`).

## 2. Cambios al lector (todos documentados en el código)

| Id | Cambio | Motivo |
|---|---|---|
| P1 | `std::unordered_map` en lugar de `tr1` | Compilar con gcc 13 |
| P2 | Un rango `lb ≤ g ≤ ub` con `lb < ub` finitos se escribe como dos desigualdades | El original escribía `g − [lb,ub] = 0`. Tras normalizar, la búsqueda de la cota superior de IbexOpt prueba la factibilidad en un punto con el extremo superior del intervalo y exige `ub − ε ≤ g ≤ lb + ε`, que es infactible si `ub − lb > 2ε`. Las dos desigualdades son equivalentes |
| P3 | Se omiten los coeficientes lineales nulos | El original borraba el cuerpo constante cero y dejaba un puntero colgante cuando el coeficiente era 0 |
| P4 | La parte lineal de una variable definida puede referirse a otra variable definida | El original usaba `x[index]` fuera de rango |
| P5 | En el texto Minibex, el token `log(` se escribe como `ln(` | El impresor de IBEX 2.8.8 escribe `log(` (`ibex_ExprPrinter.cpp:121`), pero el analizador de Minibex solo acepta `ln` (`lexer.l:59`). Es el único nombre que difiere |

**Operadores admitidos** (cualquier otro detiene la conversión):
- `+ − * /`
- potencias: entera, real constante, variable, y constante elevada a una expresión
- `min` y `max` de listas, sumas de listas
- `abs`, menos unario
- `sqrt exp log log10 sin cos tan sinh cosh tanh asin acos atan atan2`
- variables definidas

**Exclusiones automáticas** (`nl2bch`, código de salida 3):
- un número de objetivos distinto de 1;
- variables enteras o binarias;
- complementariedad;
- restricciones lógicas;
- funciones importadas;
- red;
- una restricción sin ninguna cota finita.

## 3. Pruebas de operadores (desarrollo, ya ejecutadas)

`f52a_optests.py` escribe 7 modelos con Pyomo, que es un escritor `.nl` independiente de la ASL y de IBEX. Hay tres evaluadores: ASL, IBEX y el propio Pyomo, en 300 puntos cada uno.

- **Cinco modelos positivos** (aritmética, trascendentes, potencias, rango + max + variable libre, variables definidas anidadas):
  - estructura idéntica;
  - discrepancia máxima ≤ 9·10⁻¹⁶ entre ASL e IBEX y ≤ 6,1·10⁻¹⁶ entre Pyomo e IBEX.
- **Dos modelos negativos**:
  - el de variables enteras queda EXCLUIDO;
  - con `if-then-else`, la conversión falla sin producir `.bch`.

Resultado en `results/f52a/optests_report.json`.

## 4. Criterios de validación por instancia (fijados ahora)

Una instancia `.nl` está **VALIDADA** si cumple todo lo siguiente.

- **V-a** `nl2bch` termina con código 0: no está excluida y no tiene operadores no admitidos.
- **V-b** `nlcheck`, con la ASL como evaluador independiente y IBEX leyendo el `.bch` como lo hace `f4_run`, da `structural_ok`:
  - mismo número de variables;
  - cada dominio idéntico bit a bit;
  - secuencia de restricciones (=, ≥, ≤; un rango se convierte en ≥ y luego ≤) idéntica a los operadores del `.bch`;
  - objetivo presente.
- **V-c** Con 300 puntos y semilla 20261219, para **cada** función (objetivo y cada restricción del `.bch`):
  - al menos 30 puntos válidos (ASL e IBEX finitos);
  - `max_disc ≤ 1e-8`, donde `max_disc` es la distancia del valor de la ASL al intervalo de IBEX, dividida por `max(1, |valor|)`;
  - `domain_mismatch = 0` (ASL finito e IBEX vacío o no acotado);
  - `asl_err_ibex_ok = 0` (error de la ASL con IBEX finito).

Si falla cualquiera de estos criterios, la instancia queda **NO VERIFICADA** y se excluye, con el motivo y el valor registrados. **No se relaja ningún umbral después de ver los resultados.**

## 5. Validación con las cuatro instancias compartidas con GLOBALLib

Las instancias son dualc1, ex2_1_7, ex2_1_8 y launch. Además de §4 (V-a a V-c):

- **G1** (informativo): firmas `bchsig` del `.bch` convertido y del `.bch` de GLOBALLib:
  - número de variables y de restricciones;
  - multiconjunto de dominios;
  - objetivo en dos puntos que dependen solo del dominio de cada variable (invariantes ante permutaciones).

  Las formulaciones pueden diferir legítimamente, por ejemplo en el escalado o en restricciones agregadas. Una diferencia se informa con su causa.
- **G2** (decisivo): V1 (`f4_run` congelado), semilla 1, 60 s, en el convertido y en el original. Cada corrida termina con un intervalo certificado `[uplo, loup]` que contiene el mínimo global, así que **los dos intervalos deben cortarse**. Si una corrida no encuentra punto factible, se usa `[uplo, +∞)`.

Si G2 falla en alguna de las cuatro instancias, F5-2a se detiene: no se criba COCONUT y se informa.

## 6. Duplicados, reformulaciones y familias (fijados ahora, solo con los nombres)

**Por nombre:**
- Las 4 compartidas con GLOBALLib se usan solo para validar; nunca entran en el pool.
- Grupos de reformulación (un representante por grupo: primero el nombre sin variante, luego sha256):
  - 3pk-borne → 3pk
  - mconcon → concon
  - hs100lnp, hs100mod → hs100
  - hs21mod → hs21
  - s365mod → s365
  - modele_opti → model_opti
  - genhs28 → hs28
- Familias:

  | Familia | Instancias |
  |---|---|
  | dualc | dualc1/2/5/8 |
  | polak | polak1-6 |
  | makela | makela3/4 |
  | prodpl | prodpl0/1 |
  | orthreg | orthregb/e |
  | avgas | avgasa/b |
  | eig | eigencco, eigmaxc, eigminc |
  | disc | disc2, discs |
  | himmel | himmelbk, unida a himmel11/16 de GLOBALLib |

  - Cada problema de Hock-Schittkowski y de Schittkowski es su propia familia (regla principal).
  - El resto: familia = grupo.
  - `f52a_lib.py`.
- **Familias con contacto con V2**:
  - dualc, por dualc1 en F4-2 E;
  - himmel, por himmel16, que es de desarrollo.

  Se marcan, nunca van a la reserva y se analizan aparte.
- **Sensibilidad prerregistrada**:
  - todos los hs/s en una sola familia `hs`, que tendría contacto por hs071 de F4-2 E;
  - se informa la potencia con ambas reglas.

**Por firma (D2):** `bchsig` sobre los 380 `.bch` de `benchs/optim/*` y sobre los convertidos.
- **Duplicado confirmado**: coinciden el número de variables, el número de =/≤, el multiconjunto de dominios, el objetivo en los dos puntos (con 10 cifras) y el multiconjunto de |restricciones| en el primero.
- **Posible duplicado**: coinciden el número de variables, el multiconjunto de dominios y el objetivo en ambos puntos.
- En los dos casos la instancia se excluye, por prudencia.
- También se buscan duplicados dentro de COCONUT.

**Por óptimo (D3, solo como bandera):** después del cribado se señala si `[uplo, loup]` de una instancia COCONUT coincide (corte y |Δloup| ≤ 1e-6 relativo) con el de una instancia GLOBALLib que tenga el mismo número de variables. Se informa y se revisa a mano.

## 7. Cribado de COCONUT (solo V1)

**Protocolo** (el de F4-2a, sin cambios):
- `f4_run` congelado (sha `875183823986…c29f`, comprobado antes de correr), **sin `--v2` ni `--v2n`** y sin registros;
- semilla 1, 60 s, 4 procesos en paralelo, `ulimit -v` de 3 GB;
- solo las instancias VALIDADAS;
- una única pasada, sin sobrescribir.

**Clasificación** (`f42a_select.py`: `MIN_CELLS = 50`, `MIN_LP = 0.5`, con LP = `lsm_lp_used / lsm_vtb`):

| Resultado | Estrato |
|---|---|
| SUCCESS con ≥ 50 celdas y LP ≥ 0,5 | **R** |
| TIME_OUT con LP ≥ 0,5 | **D** |
| Cualquier otro (triviales, LP bajo, infactible, no acotado, sin factible, CRASH) | Fuera, con el motivo |

## 8. Población elegible, topes y reserva (reglas fijadas ahora; se aplican después del cribado)

1. **U1 (reserva de GLOBALLib)**: la regla de F4-2 sobre los cribados de V1 ya existentes (`results/f52_design/pool_count.txt`). Son 4 instancias en R y 10 en D, todas con un representante por grupo.
2. **U2 (COCONUT)**: las instancias VALIDADAS, no duplicadas y elegibles según §7, con un representante por grupo.
3. **Topes por familia** en U1 ∪ U2:
   - como máximo 3 instancias, de las cuales como máximo 2 en D;
   - se eligen en orden sha256 del nombre.
4. **Reserva H** (un tercio de las familias):
   - sobre las familias elegibles **sin contacto** con V2 ni con el desarrollo;
   - estratos: fuente (U1/U2) × (la familia tiene alguna instancia en R: sí/no);
   - en cada estrato con k familias, en orden `sha256("F5-2|holdout|" + familia)`, las primeras `floor(k/3 + 0,5)` van a H;
   - H queda congelada con su hash y no se corre con V2 en F5-2.
5. **Conjunto de evaluación E**: el resto de U1 ∪ U2, incluidas las familias con contacto, marcadas.

## 9. Archivos y hashes

`prereg_hashes_f52a.txt` registra el sha256 de este documento y de las herramientas (`build.sh`, `nl2bch.cpp`, `nlcheck.cpp`, `bchsig.cpp`, `ibex_AmplInterface.*`, `AmplInterface_*.diff`, `f52a_lib.py`, `f52a_optests.py`) antes de convertir COCONUT.

---

## Enmienda A1 (2026-12-19, después de la primera conversión y antes de cualquier corrida de optimización)

En la primera pasada de conversión y validación, §4 detectó dos fallos de infraestructura, ninguno relacionado con el rendimiento:

1. **Problemas sin restricciones** (3pk, 3pk-borne, aircraftb, brownal, hs110).
   - `System::minibex` termina el texto con `end` aunque no haya bloque `constraints`, y la gramática de Minibex (`parser.yc:216-220`) lo rechaza.
   - El `.bch` no se podía leer, así que `nlcheck` (V-b) los rechazaba.
   - **[P6]**: cuando no hay restricciones, se quita ese `end` final. Un bloque de restricciones vacío es equivalente.
2. **Archivos `.nl` que la ASL no puede leer** (ssnlbeam: «bad line 387»; model_opti: archivo truncado, «premature end of file»).
   - `nl2bch` no comprobaba el código de retorno de `fg_read`.
   - `nlcheck` sí rechazó ssnlbeam, porque la ASL falló antes de evaluar.
   - Desde ahora, `nl2bch` excluye el archivo con el motivo «la ASL no puede leer el archivo» y `nlcheck` lo marca `ASL_ILEGIBLE`.

**Qué no cambia:**
- los criterios V-a, V-b y V-c y sus umbrales;
- las reglas de duplicados, familias, cribado, topes y reserva.

**Qué se repite:**
- `f52a_optests.py` incorpora un modelo sin restricciones (positivo), y todas las pruebas de operadores pasan de nuevo con los binarios nuevos;
- se borran todas las salidas de la primera pasada y la conversión y validación se repiten desde cero.

Los hashes nuevos están en `prereg_hashes_f52a.txt`, sección «Enmienda A1».

---

## Enmienda A2 (2026-12-19, después de la segunda pasada de validación y antes de cualquier corrida de optimización)

**Qué se vio.** En la segunda pasada, tres instancias fallaron V-c con un patrón sospechoso:
- concon y mconcon: exactamente 1 punto con `domain_mismatch` en **cada una** de las 11 restricciones;
- synthes1: exactamente 45 puntos en cada una de las 4 restricciones.

**Causa: un error del validador, no del lector.**
- `nlcheck` evaluaba todas las restricciones a la vez con `sys.f_ctrs.eval_vector(X)`.
- En IBEX, si una sola componente no está definida en el punto (por ejemplo `ln` de un negativo), la evaluación lanza `EmptyBoxException` y se vacía **todo** el vector (`src/function/ibex_Eval.cpp:101-105`, `ibex_Eval.h:183-200`).
- Por eso, cuando una restricción no estaba definida ni en la ASL ni en IBEX (un caso coherente, `both_undef`), todas las demás restricciones de ese punto aparecían como «ASL finito, IBEX vacío».

**[A2] Corrección.**
- `nlcheck` evalúa cada restricción por separado: `sys.f_ctrs[k].eval(X)`.
- Una restricción indefinida en IBEX y definida en la ASL sigue contando como `domain_mismatch` para esa restricción. Lo único que desaparece es el contagio a las demás.

**Qué no cambia:**
- los criterios V-a, V-b y V-c y sus umbrales;
- el lector (`nl2bch`, `ibex_AmplInterface.*`);
- los `.bch`;
- las reglas de duplicados, familias, cribado, topes y reserva.

**Aplicación de §6 dentro de COCONUT.**
- §6 ya decía «también se buscan duplicados dentro de COCONUT» y que los duplicados se excluyen. Sin embargo, `f52a_validate.py` solo los listaba.
- Ahora aplica la regla: en cada grupo con la misma firma se conserva un representante (primero el nombre sin variante, luego sha256) y los demás se excluyen como «duplicado dentro de COCONUT».
- No es un cambio de regla, sino su implementación.

**Qué se repite:** con el `nlcheck` nuevo, las pruebas de operadores y toda la conversión y validación, desde cero.

**Transparencia.** El informe lista qué instancias cambian de estado entre la segunda pasada y la tercera.

Los hashes nuevos están en `prereg_hashes_f52a.txt`, sección «Enmienda A2».

---

## Enmienda A3 (2026-12-21, después del fallo de G2 y antes del cribado de COCONUT)

**Contexto.**
- G2 falló en launch (`results/f52a/g2_report.txt`: «G2: FALLA») y F5-2a se detuvo, como mandaba §5. No se cribó
  nada.
- El diagnóstico (`INFORME_F5-2a.md` §6) mostró que el `launch.nl` de COCONUT es infactible dentro de sus propias
  cotas, mientras que la conversión reproduce fielmente el archivo.
- El equipo autorizó esta enmienda para separar los errores de conversión de los defectos del modelo fuente.

**Transparencia.** Esta enmienda se escribe **conociendo** el resultado de G2:
- 3 de 4 instancias pasan;
- launch tiene certificado.

El verificador de certificados se desarrolló y se ejecutó sobre los 98 archivos antes de redactar este texto: solo
launch obtiene certificado.

### A3.1 El registro original se conserva

- `g2_report.txt`, `g2.csv`, `g2_conv_s1_t60.tsv`, `g2_orig_s1_t60.tsv`, `g2_diag_launch.txt` y `root_hc4.txt` no se
  modifican. Su sha256 queda en `prereg_hashes_f52a.txt`, sección A3.
- A3 escribe archivos nuevos: `g2_a3_cert.tsv`, `g2_a3.csv` y `g2_a3_report.txt`.

### A3.2 Tres clases de discrepancia

| Clase | Definición | Consecuencia |
|---|---|---|
| **EC**, error de conversión | El `.bch` no representa el `.nl` tal como lo lee la ASL: falla V-a, V-b o V-c, o se identifica cualquier diferencia reproducible entre ambos | En G2: **se detiene F5-2a**. En una instancia del pool: exclusión (§4, sin cambios) |
| **IN**, incompatibilidad no explicada | Cualquier discrepancia con una referencia (G2: el `.bch` de GLOBALLib) que no sea EC ni DF | **Se detiene F5-2a** |
| **DF**, defecto demostrado del modelo fuente | Se cumplen las tres condiciones de A3.3 | Se excluye la instancia y se documenta el certificado. **El modelo nunca se corrige** |

### A3.3 Criterio verificable de DF (las tres condiciones)

1. **Fidelidad de la conversión**: la instancia cumple V-a, V-b y V-c con las tolerancias de §4, sin cambios.
2. **Certificado obtenido solo del texto del `.nl`** (`f52a_source_cert.py`):
   - lector propio del formato de texto, independiente de la ASL, del lector de IBEX y de IBEX;
   - evaluación por intervalos del cuerpo de cada restricción sobre la caja de las variables, con aritmética racional
     **exacta** (sin redondeo);
   - la envolvente no corta el conjunto exigido (=, ≤, ≥ o rango) y la holgura supera
     1e-6 · max(1, |cota|, |envolvente|);
   - operadores admitidos: + − × ÷ (sin 0 en el denominador), menos unario, sumlist, abs, min, max, cuadrado,
     potencia entera ≥ 0 y variables definidas. Con otros operadores la restricción es «no evaluable», lo que no
     certifica nada.

   Pruebas (`f52a_source_cert_tests.py`): 8 modelos escritos por Pyomo, todos con el resultado esperado:
   - 5 infactibles certificados (=, ≤, ≥, rango y variable definida);
   - 1 factible sin certificado;
   - 1 infactible por 1e-9 (menos que la holgura), sin certificado;
   - 1 infactible solo vía `exp`, sin certificado.
3. **Coherencia con IBEX**: V1 sobre el `.bch` convertido termina INFEASIBLE.

### A3.4 G2 bajo A3 (`f52a_g2_a3.py`)

Cada instancia compartida queda en una de cuatro situaciones:
- **PASA**: cumple el criterio original de G2;
- **EC**: no está VALIDADA;
- **DF**: cumple A3.3;
- **IN**: cualquier otro caso.

**G2-A3 PASA** si no hay ninguna EC ni IN, **y** al menos 2 de las 4 cumplen el criterio original. Este mínimo
asegura una validación de extremo a extremo. Las DF no se usan en ninguna parte.

### A3.5 Cribado (§7 y §8 sin cambios)

**No cambia:**
- la clasificación (MIN_CELLS = 50, MIN_LP = 0,5);
- semilla 1, 60 s, `f4_run` congelado, 4 procesos, 3 GB;
- la lista congelada de 77 candidatas;
- `f52a_select.py`, `f52a_lib.py`, `nl2bch`, `nlcheck` y las tolerancias;
- los topes y la reserva.

**Lo que A3 añade es solo documentación y una condición de parada:**
- **INFEASIBLE en el cribado**: la instancia sigue quedando fuera, como en §7. Además, `f52a_source_cert.py` la
  clasifica:
  - «DF certificado», si cumple A3.3;
  - o «INFEASIBLE no explicado» (IBEX demuestra la infactibilidad del `.bch`, pero no hay certificado independiente
    del modelo fuente).

  Si hay **al menos un INFEASIBLE no explicado**, la población se calcula y se informa, pero queda **condicional**: no
  se usa para F5-2 hasta que el equipo revise esos casos. Es la detención ante una discrepancia sin causa justificada.
- **D3** (óptimo de COCONUT igual al de una instancia de GLOBALLib con el mismo número de variables): sigue siendo una
  bandera que se informa y se revisa a mano, como en §6.

### A3.6 Lo que la validación no garantiza

- V-a, V-b, V-c y G2 comprueban que el `.bch` reproduce el **archivo** `.nl`. **No garantizan que el archivo
  represente el problema publicado** con ese nombre.
- launch lo demuestra: su archivo no es el problema de GLOBALLib.
- Un modelo fuente alterado pero factible pasaría todas las comprobaciones.

**Consecuencias:**
- en F5-2, el nombre de una instancia de COCONUT identifica un archivo (con su sha256), no necesariamente el problema
  publicado;
- las familias por nombre pueden agrupar mal un archivo alterado;
- la validez externa respecto de los problemas publicados es limitada;
- la comparación V1/V2 sigue siendo válida, porque los dos brazos resuelven el mismo `.bch`.

### A3.7 Regla de interpretación de F5-2 (aceptada por el equipo; fijada antes del cribado)

- **K** = número de familias, con la regla principal (cada problema HS es su propia familia), con alguna instancia
  del estrato R en el conjunto de evaluación E. También se informa K con las hs unidas.
- **K ≥ 20**: F5-2 se plantea como evaluación de no inferioridad (margen del 10 %), informando explícitamente su
  potencia.
- **K < 20**: F5-2 se plantea como estudio de estimación y robustez, sin esperar necesariamente demostrar no
  inferioridad. La matriz de veredictos es la misma.
- **K ≥ 20 no garantiza potencia suficiente.** La potencia se recalcula con la composición final de E (tamaños de
  familia reales), en tres escenarios: optimista, central y pesimista.

### A3.8 Scripts

| Estado | Archivos |
|---|---|
| Nuevos | `f52a_source_cert.py`, `f52a_source_cert_tests.py`, `f52a_g2_a3.py`, `f52a_population_summary.py` |
| Cambiado (mínimo) | `run_f52a_screen.sh`: el cribado exige «G2: PASA» **o** «G2-A3: PASA»; nuevo modo `g2a3`, sin optimización; tras la selección, certificados de los INFEASIBLE y resumen |
| Sin cambios | Todos los demás |

Los hashes están en `prereg_hashes_f52a.txt`, sección «Enmienda A3».
