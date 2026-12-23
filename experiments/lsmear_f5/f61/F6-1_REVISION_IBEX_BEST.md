# F6-1: revisión técnica de ibex_best (sin modificaciones ni corridas)

- **Fecha**: 2026-12-23. El informe se publica en la rama `exp/lsmear-f5` de ibex-lib-investigacion.
- **Estatus**: revisión de **código, documentación e historial**. Esta etapa **no incluye**:
  - compilaciones de ibex_best ni corridas de IBEX;
  - cambios en ibex_best, ni ramas nuevas en el fork.
- **Restricciones cumplidas**:
  - La rama `ccr-188d2d94-4qc32x` no se modificó. Las ramas `auditoria/atanh-fix`, `certificados`, `paving-poly` y
    `claude/fervent-johnson-uczean` no se tocaron ni se analizaron.
  - V1, V2 y V2-N no se modificaron. No se usaron las reservas H.
  - Los resultados de F5-2 y F6-0 están intactos.
  - `variables` y `master` siguen en `6d13d4ba9`.
  - Los dos repositorios se mantienen separados: no hubo merge ni integración.
- **Fuentes revisadas**:
  - ibex_best: el fork `ibexG2BB/ibex_best`, rama `ccr-188d2d94-4qc32x`, commit `a7d8c94`. Clon local de solo lectura.
  - Nuestro repositorio: `master`/`variables` en `6d13d4ba9` y `exp/lsmear-f5` en `df7c69cbb`.
  - El historial público de `ibex-team/ibex-lib`, consultado solo para ubicar el ancestro común y fechar los commits de
    `develop`.
- **Notación de referencias**:
  - `best:` = ibex_best en `a7d8c94`;
  - `base:` = nuestro `6d13d4ba9`;
  - `exp:` = nuestro `exp/lsmear-f5` en `df7c69cbb`, que contiene V1, V2 y V2-N y la instrumentación; las líneas
    coinciden con el binario congelado `54b3911b6` usado en F4 y F5;
  - `upstream:` = ibex-team/ibex-lib.

**Cómo leer este informe**. Cada afirmación lleva una etiqueta:
- **[V] verificado** en el código o en el historial, con archivo:línea o commit;
- **[D] documentado** por los autores de ibex_best (README, ablación, survey, `ORIGEN.md`), sin reproducirlo nosotros;
- **[P] propuesto** en la documentación, sin implementar;
- **[N] hipótesis**: hace falta un experimento para confirmarla o descartarla;
- **[L] limitación** de esta revisión.

---

## 0. Resumen

1. **Identificación [V].**
   - La referencia de ibex_best es el commit `a7d8c94876f506cb6a64df53c695dd2a62c3dcb3` (2026-12-14). Es una **copia
     sin historial** de `upstream:develop` en `edb1f95`: el árbol del commit raíz `5585ca9` es idéntico al de `edb1f95`.
     Sobre ella hay 48 commits propios.
   - Nuestra base `6d13d4ba9` es `upstream:95d7ed899` (2024-03-02) más una línea `#include <cstdint>` en
     `src/data/ibex_Cov.{cpp,h}`.
   - Los dos repositorios **no comparten historial git**. En upstream, `95d7ed899` es ancestro de `edb1f95`: hay 187
     commits entre ambos.
2. **LSmear y SmearSumRelative (SSR) son funcionalmente idénticos en ibex_best y en nuestra base [V].** Lo único que se
   añadió es `LSmear::enable_statistics` (`best:src/bisector/ibex_LSmear.cpp:171`). Siguen iguales:
   - el puntaje, que es **V1**;
   - el umbral 1e-10;
   - la regla `k<2`;
   - la regla `k==1 && lvar==goal`;
   - el respaldo SSR;
   - la elegibilidad;
   - el LP propio de LSmear.

   ibex_best **no contiene V2 ni V2-N**, ni un acceso a los costos reducidos. Por lo tanto, **ninguna mejora de
   ibex_best corrige directamente** el mecanismo de escala de hs108 ni la ordenación de casi-empates de pricing050.
3. **Lo que sí puede cambiar el comportamiento de LSmear de forma indirecta.** Que estos mecanismos existen está
   verificado [V]; su efecto real es [N].
   - **SoPlex 4.0.2 → 8.1.0.1.** V1 depende de en qué copia de la cota (fila o columna) pone SoPlex el multiplicador;
     V2 no. Si SoPlex 8.1 los reparte distinto, la diferencia V1–V2 que medimos en F5-2 puede crecer, reducirse o
     desaparecer.
   - **Cotas.** Ipopt, la cota lagrangiana certificada (`--cvx`) y el recorte de XTaylor cambian la poda y el intervalo
     de y. Además, `--cvx` sube `y.lb` **antes** de la bisección. Ese valor entra en la prueba de candidatura de y de
     LSmear (`best:…/ibex_LSmear.cpp:152`).
   - **Contractores.** X2-Taylor, ART con multiplicación exacta, CtcSC y la cota del LP detenido en CtcPolytopeHull
     cambian las cajas que llegan a LSmear.
   - **Precisión.** `eps_x` pasa a ser un vector, la precisión de y se fuerza a 0 y OptimLargestFirst se reescribió.
     Este último es el respaldo de LSmear cuando una derivada es infinita.
4. **Ablación de los autores [D].**
   - Con 30 s, 4 corridas en paralelo y una corrida por brazo, la configuración `full` resuelve hs108 (su archivo) en
     8,4 s y 7434 nodos. `develop` agota el tiempo.
   - Ipopt solo (`+ipopt`) encuentra el óptimo (−0,866025) y aun así agota el tiempo. Los contractores sin Ipopt
     (`full-ipopt`) lo resuelven.
   - Su `hs108.bch` **no es el nuestro**: es el mismo modelo a simple vista, pero con otra sintaxis. Ver §1.4.
5. **Compatibilidad.**
   - V2 se puede portar en principio. SoPlex 8.1 expone `getRedCostReal` y `basisRowStatus`/`basisColStatus`
     (`soplex.h:716`, `:803`, `:806`) [V], y la doble cota del envoltorio se mantiene (`best:lp_lib_wrapper/soplex/
     ibex_LPLibWrapper.cpp:459-462`, `:479-480`) [V].
   - Antes de usar V2 hay que **re-verificar la identidad de estacionariedad** sobre SoPlex 8.1 (como en F2a).
   - V2-N sigue siendo pertinente en lo conceptual, porque el umbral absoluto 1e-10 sigue ahí. Sus alarmas V/N deben
     repetirse sin reajustar constantes.
6. **Recomendación** (§9).
   - Adoptar ibex_best como base de trabajo futura.
   - **Antes de portar V2**, hacer una etapa **pasiva y barata** sobre ibex_best:
     - compilar;
     - portar solo el registro dual pasivo;
     - verificar la identidad;
     - medir cómo reparte SoPlex 8.1 los multiplicadores de cota.

     Esa etapa decide si la pregunta "V1 frente a V2" sigue existiendo en la base nueva. Usaría solo instancias de
     desarrollo, sin reservas H.
   - Después, si procede, un factorial prerregistrado {V1, V2} × {`best0`, `full`}.
   - ibex-lib-investigacion queda congelado como referencia reproducible de E0–F6-0.

---

## 1. Identificación de versiones

### 1.1 Commits de referencia

| | ibex_best | ibex-lib-investigacion |
|---|---|---|
| Rama | `ccr-188d2d94-4qc32x` (referencia indicada) | `master` = `variables` (base); `exp/lsmear-f5` (trabajo) |
| Commit | `a7d8c94876f506cb6a64df53c695dd2a62c3dcb3`, 2026-12-14, "CtcSC paper: Zenodo version 2" | base `6d13d4ba96dc1377bbf474ec9889001c1dd748c0` ("conv changed", 2025-05-28); HEAD `df7c69cbb` |
| Origen | `5585ca9` (2026-11-25), "Import ibex-lib develop (ibex-team/ibex-lib@edb1f95)". Árbol `4283df90…` = árbol de `upstream:edb1f95` [V] | `upstream:95d7ed899` (2024-03-02, `ibex-2.8.9-26-g95d7ed89`) + 3 líneas en `src/data/ibex_Cov.{cpp,h}` [V] |
| Commits propios | 49 (raíz + 48) | base + nuestras fases E–F6 |
| Versión declarada (CMake) | `2.9.1.0` (`best:CMakeLists.txt:4`) | `2.8.8` (`base:CMakeLists.txt:6`) |
| Binario de F4 y F5 | — | `f4_run`, compilado desde `54b3911b6` (sha256 `875183823986…94c29f`, `f52/INFORME_F5-2.md:66`) |

### 1.2 Ancestro común [V]

- **No hay ancestro común en git** entre los dos repositorios. ibex_best se importó como una instantánea sin historial
  (`best:ORIGEN.md:3-5`).
- En upstream, `merge-base(95d7ed899, edb1f95) = 95d7ed899`: **nuestra base es ancestro de la `develop` que importó
  ibex_best**.
  - Hay 187 commits entre ambos (`git rev-list --count 95d7ed899..edb1f95`).
  - Incluyen commits de 2020-2021 de la línea `develop` que no estaban en `master`, por ejemplo `001f3ab5`, `17d3b5a8`,
    `6d20e817` y `f16d5af8`.
  - Tamaño: 157 archivos de `src/` (+2812/−1466) y 60 de `lp_lib_wrapper`/`interval_lib_wrapper` (+3704/−1583).
- La parte propia de ibex_best (`5585ca9..a7d8c94`) suma, en `src/`, 60 archivos (+16 687/−41). En todo el repositorio
  son 442 archivos (+89 143), contando papers, benchmarks, el survey y los experimentos.
- Por lo tanto, ibex_best = **nuestra base + 187 commits de upstream + 48 commits propios**. Nuestras modificaciones
  (V1/V2/V2-N, registros, sondas) **no están** en ibex_best.

### 1.3 Diferencias de configuración y dependencias [V]

| Elemento | Base (`6d13d4ba9`) | ibex_best (`a7d8c94`) |
|---|---|---|
| SoPlex | 4.0.2 incluido. Parche `soplex-4.0.2.all.all.patch`: solo `make.install`, no toca el algoritmo | **8.1.0.1** incluido (SoPlex commit `93f74d68…`), sin parches: los tres `patch(...)` están comentados en `best:lp_lib_wrapper/soplex/CMakeLists.txt` |
| API de SoPlex | `getPrimalReal`/`getDualReal` (`exp:lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp:209-210`) | API con plantillas: `getPrimal`/`getDual` (`best:…/ibex_LPLibWrapper.cpp:348-349`) |
| Parámetros de SoPlex fijados por IBEX | FEASTOL = OPTTOL = 1e-9, ITERLIMIT, TIMELIMIT, SOLVEMODE_REAL, OBJSENSE, ENSURERAY | los mismos (`best:…:226-233`) **más** `TIMER_OFF` salvo límite corto y `STATTIMER 0` (`:197-199`, commit `upstream:2db5d751`) |
| Valores por defecto internos de SoPlex | `SIMPLIFIER_AUTO` (`soplex.cpp:221`) | `SIMPLIFIER_INTERNAL` (`soplex.hpp:306`). En 8.1 los dos valores llevan al mismo `_simplifierMainSM` (`soplex.hpp:8524-8526`). ALGORITHM_DUAL, SCALER_BIEQUI, PRICER_AUTO y RATIOTESTER_BOUNDFLIPPING no cambian. Lo que cambió *dentro* de SoPlex en 4 versiones mayores no se revisó [L] |
| GAOL / mathlib | 4.2.0 / 2.1.0 | 4.2.3alpha0 / 2.1.1 |
| Ipopt | no existe | opcional: `-DIBEX_WITH_IPOPT=ON` (pkg-config). **Si se compila con Ipopt, `ibexopt` usa Ipopt + `--cvx` por defecto** (`best:src/bin/ibexopt.cpp:382`, `:394`) |
| Selección de componentes | fija en el código | variables globales y de entorno: `IBEX_LINEARIZER` (por defecto `xt`), `IBEX_HULL` (`lp`), `IBEX_INNER` (`xt`), más las opciones `--lin`, `--hull`, `--arith`, `--inner`, `--loup`, `--cvx`, `--rigor*`, `--no-split`, `--stats` |
| Compilación | CMake (+WAF) | CMake (WAF eliminado); `-Wno-template-body` (GCC 15); `/fp:strict` (MSVC) |
| `eps_x` | escalar `double` (`base:src/optim/ibex_OptimizerConfig.h:145`, `:192`) | `Vector`; una componente puede ser +∞ para no bisecar esa variable (`best:…/ibex_OptimizerConfig.h:156`, `:204`) |

**Consecuencia práctica [V]**: en ibex_best la configuración efectiva depende de **cómo se compiló**, de **variables de
entorno** y de **opciones**. Cualquier experimento futuro debe fijar y registrar las tres cosas. En la base, todo estaba
fijado en el código.

### 1.4 Archivos de instancias: no son intercambiables [V]

- `benchs/optim/all` (298 `.bch`) lo genera `best:benchs/optim/make_all.py` a partir de siete directorios. `manifest.csv`
  registra el origen de cada instancia.
- Contraste con el conjunto `principal` de F5-2 (34 instancias, `results/f52/composition.csv`):
  - **10** tienen un `.bch` **idéntico byte a byte** (fuente U1, nuestros `benchs/optim`);
  - **23** tienen un archivo del mismo nombre pero **distinto** (fuente U2: nuestras conversiones `.nl → .bch` de F5-2a);
  - **1** (`prodpl1`) no está en `all`: en ibex_best solo existe como `.nl`.
- Las 6 adicionales de MINLPLib (U3), entre ellas pricing050, no están en ibex_best.
- Ejemplo, hs108:
  - Su archivo viene de `coconutbenchmark-library2/hs108.bch` (`manifest.csv`). Usa 9 escalares y 13 restricciones
    escalares.
  - El nuestro (`f52a/bch/hs108.bch`) usa un vector `x[9]` y una función vectorial auxiliar con 13 componentes y
    subexpresiones compartidas.
  - Coinciden los coeficientes, las restricciones y la cota `x9 ≥ 0`, pero **el grafo de expresiones es distinto**. Eso
    puede cambiar la contracción (HC4/ACID) y, con ella, el árbol. No se verificó la equivalencia por evaluación [L].
- Las cifras de la ablación de ibex_best para hs108 (u otras U2) **no son comparables** con las nuestras. Un experimento
  comparativo debe usar **los mismos archivos**, fijados por sha256, en ambas bases.

### 1.5 Otras ramas del fork

Según `git ls-remote`, existen:
- `auditoria/atanh-fix` (`bfee81bf9`): **fuera de alcance**, no se tocó;
- `certificados` (`7db1991d`);
- `paving-poly` (`73d7a270`);
- `claude/fervent-johnson-uczean` (`f3fc2651`), ancestro de la referencia (commit del survey, 2026-11-27).

No se analizaron [L].

---

## 2. Explicación conceptual: dónde actúa cada cambio en el ciclo de un nodo

En un nodo, el optimizador de IBEX (`best:src/optim/ibex_Optimizer.cpp`, función `handle_cell`) hace seis cosas en este
orden. Entre corchetes, la capa que trae cada cambio:
- **A1** = `develop` de upstream (Chabert et al.);
- **A2** = commits de I. Araya en `develop` (2026-11-04);
- **B** = commits propios de ibex_best.

1. **Contraer la caja** (cota inferior implícita, porque y es una variable más).
   - `CtcCompo`: HC4, ACID y *polytope hull*.
   - El *polytope hull* resuelve 2n LP sobre una relajación lineal. Esa relajación la da un *linearizer*: X-Taylor por
     defecto, y en ibex_best opcionalmente **X2-Taylor** o **ART/fAF2** [B].
   - El *polytope hull* puede usar SoPlex (CtcLinearRelax / CtcPolytopeHull) o el **simplex autocertificado CtcSC** [B].
   - En [A2], si un LP se detiene por iteraciones, CtcPolytopeHull **aprovecha su cota certificada** en lugar de
     abandonar la pasada.
2. **Cota superior** (`update_loup`): el buscador de puntos factibles.
   - Por defecto: Probing + XTaylor interior. En [A1] XTaylor proyecta el punto del LP sobre `sys.box` en vez de
     descartarlo.
   - En [B]: **Ipopt** (local, con certificación del punto) y regiones interiores **AbsTaylor** (opcional).
3. **Cota inferior extra** [B]: **cota lagrangiana certificada** a partir de los multiplicadores de Ipopt (`--cvx`). Sube
   `y.lb` del nodo (`best:…/ibex_Optimizer.cpp:287-298`).
4. **Parada por precisión** (EPSBOX). Equivalente en ambas bases con `eps_x = 0` [A1].
5. **Bisección**. LSmear → SSR → OptimLargestFirst.
   - LSmear y SSR: **sin cambios**.
   - OptimLargestFirst: reescrito [A1, A2]; solo actúa cuando hay una derivada infinita o ninguna variable es elegible.
6. **Selección del siguiente nodo**: `CellBeamSearch(CellHeap, CellHeap)`, **sin cambios funcionales** (solo `override`).

La idea de fondo del trabajo del profesor, según `best:doc/survey/sec/11-conclusiones.tex`:
- **mejores relajaciones** (más contracción por nodo);
- **LP más baratos y más seguros**;
- **un resolvedor local** (UB temprana) cuyos multiplicadores, además, dan una **cota inferior rigurosa**.

La bisección (LSmear) es el componente que **no** se tocó.

---

## 3. Inventario de mejoras por componente

"Por defecto" significa en `ibexopt` de ibex_best compilado **sin** Ipopt, que es lo que corresponde a `best0`. Con
Ipopt cambian los valores por defecto (§1.3).

### 3.1 Selección de variables y bisección

| Mejora | Capa, commit | Archivos y funciones | Cómo funciona | Estado | Impacto potencial en el B&B |
|---|---|---|---|---|---|
| LSmear / SSR | — | `best:src/bisector/ibex_LSmear.cpp`, `ibex_SmearFunction.cpp` | Sin cambios funcionales. Solo `enable_statistics` (`LSmear.cpp:171-172`), que registra las llamadas del LP | [V] igual que la base | Ninguno directo (§4) |
| OptimLargestFirst reescrito | A1 `upstream:6d20e817` (bneveu, 2021) + A2 `a8e29513` (Araya, 2026) | `best:src/bisector/ibex_OptimLargestFirst.cpp:28-80`; `ibex_LargestFirst.cpp:36-49` | Elige la x de mayor diámetro bisecable y bisecta y solo si es más ancha que esa x y la razón es < 1e10. Con un vector de precisión que contiene ceros, compara por diámetro (antes, diam/0 = +∞ empataba y siempre ganaba la primera variable) | [V] activo | Solo en el respaldo LF de LSmear (derivada infinita o ningún candidato en SSR). Con `eps_x = 0`, la elección coincide con la base salvo en casos límite: si ninguna x es bisecable, la base podía elegir y y ibex_best lanza `NoBisectableVariable` [V]. **Nuestra base no tenía el error** de diam/0, porque usa precisión escalar (`base:…/ibex_DefaultOptimizerConfig.cpp:183-185`) [V] |
| `eps_x` vectorial; precisión de y forzada a 0 | A1 (`b00c3927` y otros) | `best:src/optim/ibex_DefaultOptimizerConfig.cpp:199-221`; `ibex_Bsc.cpp:30` (prec ≥ 0) | Construye `eps_x_extended` con la precisión de y = `default_eps_x` = 0 | [V] activo | Con `eps_x = 0`: equivalente. Con `eps_x > 0`: la semántica difiere de la base (§5, experimento 5) |
| `--no-split` | A1 `f16d5af8` | `best:src/bin/ibexopt.cpp:248-273` | `eps_x = +∞` en las variables indicadas | [V] opción | Permite excluir variables de la bisección |
| Variantes de LSmear (`lsmear-guard-next`, `-avoid`, `-grasp`, `-lffix`) | `upstream:eff34af1` (rama `ml-branching`, 2026-09-30) | `src/ml/ibex_LSmearVariants.{h,cpp}` en upstream | Excluir la variable que produjo la celda, elección aleatoria entre candidatas ≥ α·máx, LF corregido | [D] **no integradas** en ibex_best (`best:ORIGEN.md:16-18`). Solo se leyeron el mensaje y la cabecera [L] | Atacan el "secuestro" de la bisección por una variable, no la escala del puntaje ni r_j. Son trabajo previo relacionado |
| Bisección aprendida / *look-back*; evolucionar el puntaje de LSmear | — | `best:doc/survey/sec/05-biseccion.tex`; `10-lineas.tex:111-113` | Proponen evolucionar la función de puntaje con un conjunto de entrenamiento y evaluarla en otro, separado | [P] | Coincide con nuestro objetivo de generalización |

### 3.2 Contractores

| Mejora | Capa, commit | Archivos y funciones | Cómo funciona | Estado | Impacto |
|---|---|---|---|---|---|
| CtcPolytopeHull aprovecha los LP detenidos | A2 `9ea5ef6c` | `best:src/contractor/ibex_CtcPolytopeHull.cpp:166`, `:231` (`proved_bound_at_stop()`). En la base, `:227` cortaba la pasada (`else break`) | Un LP detenido por el límite de iteraciones (100) sigue dando una cota certificada, y la pasada continúa | [V] **activo por defecto** | Más contracción por nodo: cambia los árboles incluso en `best0` |
| CtcSC, simplex autocertificado | B `670080f` (de `rilianx/ibex-sc@b39bee7`) | `best:src/sc/ibex_CtcSC.h`, `ibex_SCSimplex`, `ibex_SCBasis`; fábrica `best:src/contractor/ibex_CtcHullFactory.cpp:22` | Simplex dual propio que comparte una base entre los 2n LP y certifica cada cota con el argumento de Neumaier-Shcherbina para *cualquier* λ. Fusiona filas gemelas | [V] opción `--hull=sc` / `IBEX_HULL` | Contracción certificada sin depender de la optimalidad. Árboles distintos |
| Igualdades "gruesas" | B `8150536` | `best:src/system/ibex_NormalizedSystem.cpp:153-162` | f0(x) − [a,b] = 0 se trata como f0 con lado derecho intervalar | [V] activo | Solo en modelos con constantes intervalares (hs118, launch__coconut) |
| Corrección del modo riguroso | A1 `001f3ab5` (2020) | `best:src/loup/ibex_LoupFinderCertify.cpp` | La búsqueda del loup usaba solo un subconjunto de restricciones | [V] activo con `--rigor` | Fuera de nuestro uso (sin `--rigor`) |

### 3.3 Relajaciones lineales y LP

| Mejora | Capa, commit | Archivos y funciones | Cómo funciona | Estado | Impacto |
|---|---|---|---|---|---|
| SoPlex 8.1.0.1 | A1 `75937df9`, `e37ab1a5`, `49982080`, `a1e5348d`, `56f5a028` | `best:lp_lib_wrapper/soplex/*` | Envoltorio portado a la API con plantillas, con los mismos parámetros que IBEX fija | [V] activo | **Cambia todos los LP**: contracción, LSmear y XTaylor. Duales y bases distintos en LP degenerados [N] |
| Reloj de SoPlex apagado | A2 `2db5d751` | `best:…/ibex_LPLibWrapper.cpp:197-199` | `TIMER_OFF` salvo que el límite de tiempo sea corto; `STATTIMER 0` | [V] activo | Rendimiento (menos llamadas al sistema). La lógica no cambia salvo que se alcanzaran límites de tiempo |
| Neumaier-Shcherbina sin matrices densas | A2 `b86f8667` | `best:src/numeric/ibex_LPSolver.cpp:72` (`sparse_dual_products`) | Productos Aᵀλ dispersos | [V] activo | Rendimiento |
| Certificados robustos al desbordamiento | B `f5c0a25` | `best:src/numeric/ibex_LPSolver.cpp:84` (`isfinite`) | Multiplicadores no finitos no dan certificado; Aᵀλ en aritmética de intervalos; 1e100 se trata como ∞ | [V] activo | Corrige un resultado incorrecto (eigmaxc) [D] |
| X2-Taylor | B `670080f` (de `rilianx/X2taylor@e7b0cac`) | `best:src/numeric/ibex_LinearizerX2Taylor.{h,cpp}`; fábrica `new_linearizer` (`.cpp:943-987`) | Relajación de segundo orden: dos planos por restricción en esquinas opuestas, con la diagonal de Gershgorin del Hessiano intervalar | [V] opción `--lin=x2` | Relajación más ajustada en problemas no convexos |
| ART / fAF2 y multiplicación exacta | B `670080f` (de `ibex-sc`, `exact-raf@9adc542`) | `best:src/affine/*` (`LinearizerAffine2`); `--arith=exact` | Relajación por aritmética afín; multiplicaciones SH/E, cuadrado de Chebyshev o exacto | [V] opción `--lin=art`, `--arith` | Relajación distinta, combinable (`art+x2`) |
| `CtcLinearRelax` usa `new_linearizer` | B `670080f` | `best:src/contractor/ibex_CtcLinearRelax.cpp:21` | Por defecto `xt` = `LinearizerXTaylor`, igual que la base (`base:…:20`) | [V] equivalente por defecto | Ninguno con los valores por defecto |

**Importante [V]**: el LP de LSmear **no usa** ningún *linearizer*. LSmear construye su propio LP con el Jacobiano en el
punto medio inflado en 1e-8 (`best:…/ibex_LSmear.cpp:124-129`). X2 y ART solo cambian las **cajas** que llegan a LSmear,
no su LP.

### 3.4 Estrategias de búsqueda y selección de cajas

| Mejora | Estado | Comentario |
|---|---|---|
| `CellBeamSearch(CellHeap, CellHeap)` | [V] sin cambios funcionales (2 líneas `override`) | No hay mejoras implementadas en la selección de nodos |
| "Selección guiada por soluciones" | [D] citada en el survey como literatura (`11-conclusiones.tex`) | No implementada como buffer |
| Reinicios guiados de Ipopt (`ipopt_guided`) | [V] apagados por defecto (`ipopt_guided = -1`, `best:src/ipopt/ibex_LoupFinderIpopt.cpp:185`) | Es un mecanismo de UB, no de selección de nodos |

### 3.5 Cotas inferiores

| Mejora | Capa, commit | Archivos y funciones | Cómo funciona | Estado | Impacto |
|---|---|---|---|---|---|
| Cota lagrangiana certificada (`--cvx`) | B `8150536` (paper *Certified Lagrangian lower bounds from local-solver multipliers*) | Gancho `optimizer_extra_lb` (`best:…/ibex_Optimizer.cpp:30`, `:287-298`); `best:src/ipopt/ibex_LoupFinderIpopt.cpp:303` | Con los multiplicadores de Ipopt, construye una cota inferior rigurosa del nodo (pruebas de Gershgorin/PSD, *backoff*, reducción de rango) y **sube `y.lb`** o vacía el nodo | [V] solo con Ipopt; **por defecto si se compila con Ipopt** (`ibexopt.cpp:394`) | Gran efecto según la ablación [D]. **Interacción con LSmear** (§5.2) |
| Contracción más fuerte (§3.2, §3.3) | — | — | Cota inferior implícita a través de y | — | — |

### 3.6 Puntos factibles (UB)

| Mejora | Capa, commit | Archivos y funciones | Cómo funciona | Estado | Impacto |
|---|---|---|---|---|---|
| XTaylor proyecta sobre `sys.box` | A1 `17d3b5a8` (2021) | `best:src/loup/ibex_LoupFinderXTaylor.cpp:70-71`. En la base, `:63` lanzaba `NotFound` | El punto del LP fuera de `sys.box` se recorta a la caja antes de verificarlo | [V] **activo por defecto** | Más éxitos de UB posibles [N], relevante para pricing050 (§5) |
| Buscador Ipopt | B `8150536` (de bneveu, `qibex@045ea97`; `best:src/ipopt/UPSTREAM`) | `best:src/ipopt/ibex_LoupFinderDefaultIpopt.cpp:38-80`, `ibex_LoupFinderIpopt.cpp:313` | Probing → interior → Ipopt. Ipopt se llama en las primeras llamadas (`ipopt_first`), en la 10, 20 y 50, y luego cada 100. Si un punto de los otros buscadores mejora ymax, se fuerza Ipopt desde ese punto. El punto se certifica | [V] solo con `-DIBEX_WITH_IPOPT=ON`; **por defecto** en ese caso (`ibexopt.cpp:382`) | UB temprana y casi óptima [D] (hs108, bearing y launch en la ablación) |
| Regiones interiores AbsTaylor | B `cf7eeb9`, `a9dbe21`, `d324336` (Reyes & Araya, 2020) | `best:src/loup/ibex_LoupFinderAbsTaylor.{h,cpp}`; `LoupFinderInner::find` (`:230-247`) | Politopo interior con `t_j ≥ \|x_j − p_j\|`, sin restringir el punto de expansión a una esquina | [V] opción `--inner=abst`/`both`/`trust`. **Por defecto `xt`**, que solo llama a XTaylor: equivalente | Según la ablación, no compensa con Ipopt [D] |
| `bound_check`, `is_inner0`, `goal_ub0` | B `8150536` | `best:src/loup/ibex_LoupFinder*.{h,cpp}` | Utilidades de verificación | [V] | Soporte |
| Modo riguroso "eq" | B `bcf6106`, `6ab9181` | `best:src/loup/ibex_LoupFinderCertify.cpp`; `ibexopt.cpp:115-118` | Certifica solo las igualdades, elige pivote y reintenta (`--rigor-swap`) | [V] opción `--rigor` | Fuera de nuestro uso |
| Fuente y tiempo de cada loup | B `bdb713b`, `79cec77` | `loup_src_count`, `loup_src_last` (`best:src/loup/ibex_LoupFinderAbsTaylor.cpp:32-33`, `ibex_LoupFinderDefault.cpp:49-57`) | Contadores pasivos | [V] | **Útil para medir** el canal de UB (§7) |

### 3.7 Parada y precisión numérica

| Aspecto | Base | ibex_best | Estado |
|---|---|---|---|
| EPSBOX | `max_diam(x) ≤ eps_x && diam(y) ≤ abs_eps_f`, o caja no bisecable (`base:…/ibex_Optimizer.cpp:276`) | `(diam(x) − eps_x).max() ≤ 0 && …` (`best:…:314`) | [V] equivalente con `eps_x` escalar |
| `default_eps_x`, `rel_eps_f`, `abs_eps_f` | 0, 1e-3, 1e-7 | 0, 1e-3, 1e-7 | [V] iguales |
| `compute_ymax` | `loup/(1±rel_eps_f)` | idéntico | [V] |
| Tolerancias del LP | 1e-9, 100 iteraciones, 100 s | iguales | [V] |
| Estadísticas (`--stats`) | — | `best:src/strategy/ibex_Sts*` | [V] pasivas: cuentan llamadas y estados del LP, no los duales |

---

## 4. LSmear en ibex_best frente a V1, V2 y V2-N

### 4.1 Comparación punto por punto

V1 = el comportamiento por defecto de nuestro binario = el LSmear de la base. Las líneas `exp:` son las del código
instrumentado; las de `base:` y `best:` son de los archivos sin instrumentar.

| Punto | V1 (base / `exp` por defecto) | V2 (`exp`, opción) | V2-N (`exp`, opción) | ibex_best `a7d8c94` |
|---|---|---|---|---|
| Fórmula del puntaje | `w_j·mag(π_row_j + Σ_i λ_i J_ij)` (`base:src/bisector/ibex_LSmear.cpp:144-154`) | `w_j·mag(π_row_j + r_j + Σ_i λ_i J_ij)` (`exp:…:183`) | Mismo puntaje que V2 | **= V1** (`best:…:140-152`) [V] |
| Duales | `not_proved_dual_sol()`: n filas de cota + filas de restricciones; las de restricciones de rango se suman (`best:…:87-101`) | además, `LPSolver::not_proved_reduced_costs` (`exp:lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp:439-458`, `getRedCostReal`) | igual que V2, más `basis_status` en el registro | **Solo duales**. No hay acceso a costos reducidos en LPSolver ni en el envoltorio (búsqueda en todo `best:`) [V] |
| Cómo se obtiene la información del LP | LP propio: Jacobiano en `mid(box)` inflado 1e-8 (`LSMEAR_MG`, por defecto; `best:…/ibex_LSmear.h:43`), costo en y, y ∈ [−1e10, 1e10] (`:36`), `LPSolver` NotCertified, tolerancia 1e-9 | igual | igual | igual, pero **resuelto con SoPlex 8.1** y reloj apagado [V] |
| Umbral de multiplicadores | `k<2` multiplicadores de restricción con \|λ\|>1e-10 → SSR (`best:…:101-104`) | igual | igual | igual [V] |
| Umbral de candidatura | `mag > 1e-10` absoluto (`best:…:152`) | igual | segunda pasada, **solo si V2 no tiene ganador**: candidata si `V2_j > eps_j = (2m+R+10)·u·w_j·S_j`, con u = 2⁻⁵³ (`exp:…:209-261`) | igual que V1 [V] |
| Variable objetivo y | candidata solo si `LP.min > y.lb` (`best:…:152`) | igual | igual (`exp:…:242`) | igual, pero **`y.lb` puede venir de `--cvx`** (§5.2) [V] |
| `k==1 && lvar==goal` | si y es la única candidata se descarta (`best:…:161`) | igual (`exp:…:205`) | igual en la segunda pasada (`exp:…:250`) | igual [V] |
| Respaldo SSR | `SmearSumRelative::var_to_bisect` (`best:…:165`; `best:src/bisector/ibex_SmearFunction.cpp:129-162`) | igual | solo si V2-N tampoco tiene ganador | igual [V] |
| Respaldo LF | `SmearFunction::choose_var` (`best:…/ibex_SmearFunction.cpp:63-87`) si J es infinita, `var == −1` o la variable no es bisecable | igual | igual | igual, pero **OptimLargestFirst cambió** (§3.1) [V] |
| Anchuras pequeñas | elegibilidad: `!too_small(box,j) && (mag<1 \|\| diam/mag ≥ prec(j))` (`best:…:142`); `too_small = diam < prec \|\| !is_bisectable` (`best:…/ibex_Bsc.h:160-164`) | igual | igual | igual. Con `eps_x = 0`, nada impide bisecar anchuras subnormales (F6-0 §2.6) [V] |
| `eps_x` y precisión | escalar, también para y | igual | igual | vector; y con precisión 0 (§3.1) [V] |
| SoPlex | 4.0.2 | 4.0.2 | 4.0.2 | 8.1.0.1 [V]; efecto en los puntajes [N] |

**Conclusión [V]**: ibex_best ejecuta **V1**. Lo que distingue V2 de V1 (r_j) y V2-N de V2 (umbral relativo) **no
existe** en ibex_best, ni como opción ni como accesor.

### 4.2 ¿Alguna mejora de ibex_best equivale a V2 o a V2-N?

**No [V].** Se comprobó en el código, sin suponerlo:
1. Ningún commit de ibex_best toca el cálculo del puntaje, el umbral ni las reglas (`diff -w` de `ibex_LSmear.cpp` y
   `ibex_SmearFunction.cpp` contra la base).
2. Ningún componente nuevo modifica el LP de LSmear (§3.3, nota).
3. Lo único que podría acercar V1 a V2 *de facto* es SoPlex 8.1:
   - Con c_j = 0 para toda x, la estacionariedad da V1_x = w·|N_j − r_j| (F6-0 §1).
   - Si SoPlex 8.1 pone el multiplicador de una cota activa en la **fila** de cota en lugar de en la **columna**, r_j = 0
     y V1_x = V2_x.
   - Eso **no es una equivalencia de diseño**, sino una posible coincidencia numérica. Solo se puede saber midiendo
     (§7, F6-2a) [N].

---

## 5. Relación con el diagnóstico de F6-0

### 5.1 Tabla de correspondencias

| Problema de F6-0 | Cambio de ibex_best relacionado | ¿Lo verifica el código? | Qué haría falta medir |
|---|---|---|---|
| **Escala de hs108**: x-puntajes de V2 ≈ 0,6·w² bajo el umbral absoluto 1e-10 | Ninguno: umbral y puntaje iguales | [V] el mecanismo sigue presente para V2 portado. V1 en ibex_best no lo sufre si SoPlex 8.1 sigue poniendo r_j en la columna | Reparto fila/columna del multiplicador en SoPlex 8.1 [N] |
| **Cadenas sub-precisión** (EPSBOX tras unas 170-200 bisecciones) | `eps_x = 0` igual; EPSBOX equivalente; SSR igual | [V] nada las impide | Frecuencia del régimen de caja pequeña (<1e-5) en `best0` y `full` [N] |
| **Aumento de SSR** (0,04 → 0,18) | Regla `k<2`, umbral y SSR iguales. Con `--cvx`, y es candidata con menos frecuencia (§5.2) | [V] mecanismo; [N] magnitud | Frecuencia de los caminos 1/3/4 con el registro pasivo portado |
| **Selección de y** (regla `k==1 && goal`; en V1, el 45-72 % de las decisiones LP en cajas pequeñas eligen y) | Regla igual. `--cvx` sube `y.lb` y endurece `LP.min > y.lb` | [V] interacción; [N] efecto | act_case y frecuencia de y como candidata, con y sin `--cvx` |
| **Casi-empates de pricing050** (V1 ≠ V2 en el 67-77 % de las cajas) | SoPlex 8.1: otra base óptima u otros duales en LP degenerados | [N] | Registro dual pasivo en pricing050 con SoPlex 8.1 |
| **Evolución de la LB** (pricing050: la LB de V1 sube unas 10× más rápido) | Contracción más fuerte (CtcPolytopeHull con LP detenido, opciones X2/ART/SC) y `--cvx` | [V] existen; [N] efecto | LB por bisección en `best0` y `full` |
| **UB / búsqueda de factibles** (pricing050: V2 sin UB; el punto de V1 es factible con holgura) | XTaylor proyecta sobre `sys.box` (por defecto); Ipopt (con Ipopt) | [V] existen; [N] efecto | Una corrida con registro de pricing050 en `best0` y en `full` (fuente del loup con `loup_src_count`) |
| **hs108: el loup tardío coincide con el exceso de V2** | Ipopt encuentra −0,866025 al instante (ablación `+ipopt`, su archivo) [D] | [D] | Si el exceso de V2 persiste con una UB óptima temprana [N] |

### 5.2 Interacción verificable: `--cvx` y la candidatura de y [V]

Secuencia en `best:src/optim/ibex_Optimizer.cpp`:
1. `Interval& y = c.box[goal_var]` (`:232`).
2. Tras `update_loup`, si hay un gancho, `elb = optimizer_extra_lb(tmp_box)`; si `elb > y.lb`, entonces
   `y &= [elb, +∞)` (`:287-298`).
3. La celda se bisecta después.
4. LSmear exige `LP.min.mid() > box[goal].lb()` para que y sea candidata (`best:…/ibex_LSmear.cpp:152`).

Consecuencias:
- Cuando la cota lagrangiana es **más ajustada** que el LP de LSmear, **y deja de ser candidata**. Cambia el reparto entre
  "LP elige y", "LP elige x" y "SSR" [V como mecanismo].
- En hs108, F6-0 encontró que V1 elegía y en el 45-72 % de sus decisiones LP en cajas pequeñas. Con `--cvx`, parte de
  esas decisiones podría pasar a una x o a SSR. **Si esto ayuda o perjudica es [N].**
- Esta interacción afecta a V1 y a V2 por igual. Su efecto sobre la **diferencia** V2 − V1 es [N].

### 5.3 Lo que la ablación de los autores sugiere, con cautela [D]

Datos de `best:experiments/ablation/runs.jsonl`: 30 s de CPU, 4 corridas en paralelo, una corrida por brazo y **sus
archivos**.

| Instancia (su archivo) | `develop` | `best0` | `+ipopt` | `full-ipopt` (contractores, sin Ipopt) | `full` |
|---|---|---|---|---|---|
| hs108 | límite, 34 686 nodos, loup −0,865859 | límite, 34 564 | límite, 24 336, loup −0,866025 | **resuelta**, 11,7 s, 14 848 | **resuelta**, 8,4 s, 7434 |
| bearing (idéntico al nuestro) | 4,0 s, 1892 | 4,0 s, 1892 | 0,14 s, 46 | **límite sin loup** | 0,13 s, 36 |
| launch (`medium`, idéntico) | 1,0 s, 86 | 1,0 s, 86 | 0,16 s, 6 | 0,84 s, 52 | 0,05 s, 2 |

Lectura [N], solo como hipótesis:
- En hs108, la UB óptima temprana **no basta**. Lo que cierra el problema es la contracción.
- Con `full`, el árbol de hs108 es unas 4-5 veces menor. Si el régimen de cajas pequeñas también se reduce, el daño de V2
  en hs108 podría disminuir. Pero no hay ningún dato de V2 en ibex_best.
- En bearing, las relajaciones nuevas **sin** Ipopt no encuentran ningún punto factible en 30 s, mientras `best0` sí.
  - Coincide con lo que vimos en F4: en bearing, la dificultad de V2 era encontrar un factible.
  - Indica que **los componentes de ibex_best no son monótonamente mejores** en todas las instancias. El canal de UB es
    frágil y depende de la configuración.

---

## 6. Compatibilidad de V2 y V2-N con ibex_best

### 6.1 ¿Se puede integrar V2?

**Sí, en principio [V]. Hacen falta tres piezas:**
1. **Un accesor de costos reducidos** en el envoltorio de SoPlex 8.1.
   - SoPlex expone `getRedCost(VectorBase<R>&)` y `getRedCostReal(R*, int)` (`soplex.h:715-716`), además de
     `basisRowStatus` y `basisColStatus` (`:803`, `:806`).
   - Es la misma funcionalidad que usamos en 4.0.2, con la API de plantillas (como `getDual` en `best:…:349`).
2. **La opción V2 en LSmear**, que sumaría r_j en el puntaje. Es local: las líneas 140-152 de `best:` son las mismas que
   modificamos en `exp:` (§4.1).
3. **La instrumentación pasiva** (BisectionLog, LSmearDualLog, contadores), con la prueba de identidad "registro
   encendido = árbol idéntico".

### 6.2 ¿Siguen valiendo los supuestos matemáticos?

| Supuesto | Estado |
|---|---|
| Cada cota aparece dos veces: como cota de columna (`changeBoundsReal`) y como fila 0..n−1 (`changeRangeReal`) | [V] se mantiene (`best:…/ibex_LPLibWrapper.cpp:459-462`, `:479-480`) |
| Estacionariedad `c_j = π_row_j + Σ λ_i a_ij + r_j` con los signos de SoPlex | [N] La identidad es teórica, pero la **convención de signos y el escalado** de `getDual`/`getRedCost` en 8.1 hay que re-verificarlos con la prueba de identidad de F2a. Si fallara, V2 no estaría bien definido |
| μ_j = π_row_j + r_j, invariante al reparto fila/columna | [V] algebraicamente, si se cumple la identidad anterior |
| V2_x = w·\|N_j\|, de orden w² en problemas cuadráticos | [V] no depende del solver: el mecanismo de escala de hs108 **se mantendría** con V2 portado |
| Ruido del puntaje del orden que estima V2-N | [N] la fórmula no depende de la versión de SoPlex, pero el ruido real sí puede: escalado, presolve, tolerancias internas |

### 6.3 ¿Las mejoras existentes potencian o reducen los beneficios de V2?

Todo esto es [N]: la dirección es incierta.
- **Lo reducirían**:
  - Si SoPlex 8.1 deja r_j ≈ 0 con más frecuencia, V1 ≈ V2 y la diferencia desaparece, en las dos direcciones.
  - Con Ipopt, la UB temprana reduce el árbol; si el cuello de botella pasa a ser la contracción, la bisección pesa menos.
- **Lo potenciarían**:
  - Si la contracción más fuerte reduce la frecuencia de cajas pequeñas, se reduce **el daño** de V2 en hs108 (sus
    cadenas aparecen bajo 1e-5) y queda la ventaja media que mostró F5-2.
  - Si Ipopt resuelve el canal de UB, desaparece el modo de fallo de pricing050: V2 sin factible.
- **Ambiguos**: `--cvx` cambia la candidatura de y en los dos brazos (§5.2).

### 6.4 ¿Sigue siendo pertinente V2-N?

**Sí, como pregunta [V]**: el umbral absoluto 1e-10 y la regla de y siguen en ibex_best. Pero:
- V2-N solo actúa sobre V2. Si V2 no se porta, o si V1 ≈ V2 en SoPlex 8.1, deja de ser pertinente.
- Sus constantes (2m+R+10, u = 2⁻⁵³) **no deben reajustarse** (restricción vigente desde F4). Hay que **repetir sus
  alarmas V/N** en SoPlex 8.1 e informar el resultado tal cual.
- F6-0 ya indicó que V2-N mejoró solo en parte bearing, y que la causa de fondo es un umbral que mezcla escala con ruido.
  ibex_best no cambia ese diagnóstico.

### 6.5 Adaptaciones necesarias

Solo descritas, **no implementadas**:
1. Accesores `not_proved_reduced_costs` y `basis_status` en `best:lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp`. El
   envoltorio de `filib`/`none` no aplica.
2. Opciones V2 y V2-N en `best:src/bisector/ibex_LSmear.{h,cpp}`, apagadas por defecto. Prueba de identidad: opción
   apagada = árbol de `a7d8c94` bit a bit.
3. Una forma de activarlas sin tocar `ibexopt`, por ejemplo un ejecutor propio como `f4_run`, construido sobre
   `DefaultOptimizerConfig` de ibex_best. Debe fijar explícitamente `--lin`, `--hull`, `--inner`, `--loup` y `--cvx` y
   anular las variables `IBEX_*`.
4. Registrar `dlog_nb_lctrs` (filas del LP por restricción). V2-N lo usa (`exp:…:225-227`) y en ibex_best no existe.

---

## 7. Plan experimental futuro (propuesto, **no autorizado**)

Ninguna corrida está autorizada. Cada paso necesitaría aprobación y prerregistro.

### 7.1 Qué efectos hay que separar

Con `L` = regla de LSmear y `C` = configuración de ibex_best:

| Efecto | Comparación | Variable fija |
|---|---|---|
| **Migración** (develop + SoPlex 8.1 + parches) | base `54b3911b6` V1 frente a ibex_best `best0` V1 | L = V1, mismos archivos |
| **LSmear dentro de cada configuración** | V2 − V1 en `best0`; V2 − V1 en `full` | C |
| **Componentes de ibex_best** | `full` − `best0` | L = V1 |
| **Interacción** | (V2 − V1 en `full`) − (V2 − V1 en `best0`) | — |

Donde:
- `best0` = ibex_best sin componentes (`--loup=default`, `xt`, `lp`), lo más parecido a la base;
- `full` = la configuración del paper: `--lin=art+x2 --arith=exact --hull=sc --loup=ipoptxn --cvx`
  (`best:experiments/ablation/run.py:16`).

### 7.2 Etapas propuestas

- **F6-2a: preparación y medición pasiva.** Es lo más barato y lo que decide si sigue el resto.
  1. Compilar `a7d8c94` sin Ipopt y con Ipopt (versión registrada), en Release, con `LP_LIB=soplex`, y ejecutar sus
     pruebas. Registrar los sha256 de los binarios.
  2. Portar **solo** la instrumentación pasiva (§6.5.1, §6.5.4). Prueba de identidad: registro encendido = apagado.
  3. Sobre SoPlex 8.1, medir:
     - la identidad de estacionariedad (como F2a);
     - **dónde cae el multiplicador** de cada cota activa (fila o columna);
     - la tasa de desacuerdo **pasivo** V1–V2 por instancia.

     Comparar con las cifras de SoPlex 4.0.2 de F2a/F5-1 **en los mismos archivos**.
  4. Instancias: solo de desarrollo, ya "gastadas" (bearing, launch, hs108, pricing050 y las de F4), con nuestros
     archivos fijados por sha256. **Sin reservas H.**
- **F6-2b: decisión conjunta.**
  - Si V1 ≈ V2 en la mayoría de las decisiones sobre SoPlex 8.1, la pregunta V1/V2 pierde sentido en ibex_best. La
    investigación se reorienta hacia las líneas de F6-0 §6 (criterio de candidatura independiente de la escala, regla de
    y, respaldo consciente de la anchura), con V1 como referencia.
  - Si la diferencia persiste: portar V2 (apagado por defecto) con las verificaciones de F3-3 (identidad y activo frente
    a pasivo).
- **F6-2c: factorial prerregistrado.**
  - Diseño: {V1, V2} × {`best0`, `full`}, más el brazo puente "base V1". V2-N, solo si pasa sus alarmas sin reajuste.
  - Población E de F5-2, con los mismos archivos.
  - Corridas cronometradas **secuenciales**, no 4 en paralelo como la ablación.
  - Mismas métricas primarias y censura que F5-2.
  - Opciones explícitas y variables `IBEX_*` anuladas.
  - Riesgo de **generalización** que debe quedar escrito: los componentes de ibex_best se desarrollaron y evaluaron sobre
    `benchs/optim/all`, que comparte 33 nombres con nuestro conjunto principal. Por eso `full` no es "neutral" respecto de
    nuestras instancias.
    - El sesgo afecta por igual a los dos brazos de L.
    - La **interacción** es la cantidad de interés.
    - Las reservas H siguen intactas para una confirmación final.

### 7.3 Re-evaluación de los experimentos propuestos en F6-0 §5

| # en F6-0 | Experimento | ¿Sigue siendo pertinente? | ¿En qué base? | Qué cambia con ibex_best |
|---|---|---|---|---|
| 1 | pricing050: una corrida secuencial con registro por brazo | **Sí**, el más barato | **Base congelada**: responde una pregunta sobre F5-2 | En ibex_best, Ipopt probablemente encuentra la UB pronto [N]. Una corrida de V1 en `best0` y otra en `full` diría si el canal de UB desaparece |
| 2 | Registro pasivo del buscador de UB | Sí | En ibex_best ya existe en parte (`loup_src_count`, `IBEX_IPOPT_LOG`) | En la base congelada requiere código nuevo; en ibex_best se reutilizaría |
| 3 | Sondas de F5-1 en las cajas de desacuerdo de pricing050 | Sí, prioridad media | Base congelada | En ibex_best requiere portar `f51_run.cpp` |
| 4 | hs108: sondas contrafactuales en las cajas del camino 4 | Sí en la base | Base congelada | En ibex_best, medir primero si el régimen de cajas pequeñas sigue existiendo en `best0` y `full` (F6-2a). Si `full` lo elimina, pierde peso para el sistema final |
| 5 | hs108: sensibilidad a `eps_x` | **Cambia de diseño** | Mejor en ibex_best | En la base, `--eps-x` escalar fija también la precisión de **y** en LSmear y LF (`base:…/ibex_DefaultOptimizerConfig.cpp:183-185`): el efecto queda confundido. En ibex_best, la precisión de y es 0 (`best:…:214`), así que es más limpio. Además, `eps_x > 0` cambia la **candidatura** de LSmear (prueba relativa `diam/mag ≥ prec`, `:142`), no solo la parada |
| 6 | hs108: más semillas | Sí en la base | Base congelada | En ibex_best con Ipopt, el loup llega pronto y de forma casi determinista: la variabilidad por semilla podría reducirse [N] |

---

## 8. Estrategia de ramas en el fork ibexG2BB/ibex_best

Es una propuesta. **No se creó ninguna rama.**

| Rama | Desde | Contenido | Reglas |
|---|---|---|---|
| `g2/ref-a7d8c94` (y opcionalmente la etiqueta anotada `g2-ref-a7d8c94`) | `a7d8c94` | nada nuevo | Nunca se mueve. Si la rama del profesor avanza, se crea otra `g2/ref-<hash>`; **no se hace rebase** del trabajo |
| `g2/instr` | `g2/ref-a7d8c94` | solo registro pasivo y accesores | Por defecto, bit-idéntico a la referencia (verificado) |
| `g2/lsmear-v2` | `g2/instr` | opción V2, apagada por defecto | Pruebas de identidad y de activo frente a pasivo |
| `g2/lsmear-v2n` | `g2/lsmear-v2` | opción V2-N | Constantes de F4 sin cambios |
| `g2/exp-f6-2` | según la etapa | prerregistros, scripts y resúmenes (sin `data/`) | Mismo régimen que `exp/lsmear-f5` |

Reglas generales:
- **No tocar** `ccr-188d2d94-4qc32x`, `auditoria/atanh-fix`, `certificados`, `paving-poly` ni
  `claude/fervent-johnson-uczean`.
- Sin merges hacia esas ramas, sin *force push* y sin pull requests, salvo autorización.
- **ibex-lib-investigacion queda congelado** como referencia reproducible de E0–F6-0. No se le traen cambios de
  ibex_best. Sus ramas experimentales siguen siendo el registro de lo hecho.
- Cada corrida registra:
  - repositorio, rama y commit;
  - opciones de compilación (Release, `LP_LIB`, `IBEX_WITH_IPOPT`, versión de Ipopt, compilador);
  - sha256 del binario;
  - opciones de línea de comandos y variables `IBEX_*`;
  - sha256 de cada instancia.

---

## 9. Recomendación justificada

1. **Usar ibex_best como base de la investigación futura, sin trasladar las conclusiones de F5-2.**
   - Es la referencia del profesor y, según su propia ablación [D], `full` resuelve 234 de 298 instancias frente a 201
     de `develop`. Optimizar LSmear sobre una base que nadie usará tiene menos valor.
   - Pero F5-2 se midió con SoPlex 4.0.2 y sin ninguno de estos componentes. Su conclusión sobre V2 **no se transfiere**
     sin medir.
2. **Primero F6-2a (pasivo); después decidir.** La pregunta que más condiciona todo lo demás es si la distinción V1/V2
   sobrevive a SoPlex 8.1, porque V1 depende del reparto fila/columna del multiplicador (§4.2). Responderla cuesta:
   - una compilación;
   - portar la instrumentación;
   - unas pocas corridas con registro en instancias de desarrollo.

   No se arriesga ninguna población de evaluación.
3. **Mantener V1 (el LSmear de ibex_best) como referencia.** Portar V2 o V2-N solo si F6-2a muestra que hay una
   diferencia que estudiar.
4. **Las líneas de F6-0 §6 siguen abiertas, e ibex_best no las resuelve.** Son genéricas de LSmear:
   - criterio de candidatura independiente de la escala;
   - regla de y;
   - respaldo consciente de la anchura;
   - cuándo r_j informa.

   Se pueden estudiar sobre ibex_best, con prerregistro y separación entre entrenamiento y evaluación. Coincide con la
   línea propuesta en `best:doc/survey/sec/10-lineas.tex:111-113`.
5. **Consultar al profesor** dos cosas:
   - si las variantes `lsmear-*` de `upstream:eff34af1` (no integradas) son trabajo previo que debamos considerar;
   - qué configuración de ibex_best considera el "sistema objetivo": `best0`, `full` o el valor por defecto con Ipopt.

---

## 10. Limitaciones de esta revisión [L]

- Solo revisión: **no se compiló ni se ejecutó nada**. Todo efecto sobre el árbol es una hipótesis (§5, §6.3).
- De SoPlex 8.1 se revisaron los valores por defecto y la API, no los cambios algorítmicos internos entre 4.0.2 y 8.1.
- Ipopt y `--cvx` se revisaron a nivel de interfaz (planificación, valores por defecto, gancho), no su matemática.
- X2-Taylor, ART y CtcSC se describen a partir de sus cabeceras y su fábrica, no de una lectura completa.
- Las cifras de la ablación son de los autores: 30 s, 4 corridas en paralelo, una corrida, sus archivos. No se
  reprodujeron.
- No se analizaron las otras ramas del fork (§1.5). De `upstream:ml-branching` solo se leyeron el mensaje y la cabecera
  de `eff34af1`.
- No se comprobó la equivalencia matemática entre nuestros `.bch` U2 y los de ibex_best (§1.4).

---

## 11. Preguntas para la revisión conjunta

1. ¿Se autoriza F6-2a (compilar `a7d8c94`, portar solo el registro pasivo y medir el reparto de multiplicadores en
   SoPlex 8.1) como siguiente paso?
2. ¿Cuál es el sistema objetivo: `best0` (sin Ipopt), `full` (requiere instalar Ipopt) o ambos en un factorial?
3. ¿Dónde viven los prerregistros y resultados de los experimentos sobre ibex_best: en el fork (rama `g2/exp-*`, junto al
   código) o en ibex-lib-investigacion (con hashes que apunten al fork)? Recomiendo el fork, con un índice aquí.
4. ¿Se crea la referencia `g2/ref-a7d8c94` como rama, como etiqueta o como ambas?
5. ¿Sigue interesando el experimento 1 de F6-0 (pricing050 en la base congelada) aunque el trabajo pase a ibex_best?
6. ¿Consultamos al profesor sobre las variantes `lsmear-*` de `ml-branching` y sobre si considera LSmear "congelado" en
   ibex_best?

---

## Anexo A: comandos de verificación (solo lectura)

Desde un clon de ibex_best, un clon *blobless* de `ibex-team/ibex-lib` (`upstream`) y nuestro repositorio. Entre
corchetes, el resultado obtenido.

- `git -C ibex_best rev-parse origin/ccr-188d2d94-4qc32x` [→ `a7d8c94876f5…`]
- `git -C ibex_best rev-parse 5585ca9^{tree}` y `git -C upstream rev-parse edb1f95^{tree}` [→ ambos `4283df90…`]
- `git -C upstream merge-base 95d7ed899 edb1f95` [→ `95d7ed899`]
- `git -C upstream rev-list --count 95d7ed899..edb1f95` [→ 187]
- `git -C ibex-lib-investigacion diff --stat 95d7ed899 6d13d4ba9` [→ 2 archivos, +3]
- `git -C ibex_best rev-list --count 5585ca9..a7d8c94` [→ 48]
- `git -C ibex_best diff --shortstat 5585ca9 a7d8c94 -- src` [→ 60 archivos, +16 687/−41]
- `diff -w base/src/bisector/ibex_LSmear.cpp best/src/bisector/ibex_LSmear.cpp` [→ solo `enable_statistics`]
- `grep -rn "RedCost" best/src best/lp_lib_wrapper` [→ sin resultados]
- Para cada instancia de `results/f52/composition.csv` con `set = principal`: sha256 frente a
  `best/benchs/optim/all/<inst>.bch` [→ 10 iguales, 23 distintas, 1 ausente]
