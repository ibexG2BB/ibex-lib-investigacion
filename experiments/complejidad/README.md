# ¿Hasta qué complejidad llega IbexOpt base?

Continuación de `experiments/basicos/`. Allí se comprobó que `ibexopt` resuelve problemas
de 2 variables en 2 nodos. Aquí se busca **dónde deja de funcionar** y **qué tipo de
estructura lo hace fallar**. Así se pueden elegir líneas de investigación con datos
(ver Secciones 9–10 de *Estado del arte BB por intervalos*, Araya 2026).

## Configuración (referencia fija)

| | |
|---|---|
| Resolvedor | `ibexopt` de este repositorio (commit `6d13d4b`, Ibex 2.8.8), configuración por defecto |
| Bibliotecas | gaol 4.2.0 (intervalos) + SoPlex 4.0.2 (LP, polytope hull activo) |
| Precisión | por defecto: `-r 1e-3`, `-a 1e-7` (salvo en la parte C) |
| Límite | 60 s de CPU por corrida, una sola semilla |
| Máquina | Intel Xeon @ 2.30 GHz, 4 núcleos (VM en la nube), g++ 13.3, `-O3` (Release) |

Para compilar y reproducir:

```bash
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DINTERVAL_LIB=gaol -DCMAKE_INSTALL_PREFIX=$HOME/ibex-install
make -j4 && make install
# extractor de características (n.º variables, restricciones, igualdades, tamaño del DAG)
g++ -O2 -std=c++11 experiments/complejidad/scripts/features.cpp -o $HOME/ibex-install/bin/ibex-features \
    $(PKG_CONFIG_PATH=$HOME/ibex-install/share/pkgconfig pkg-config --cflags --libs ibex)
```

```bash
cd experiments/complejidad
python3 scripts/generar_familias.py instancias
for g in easy medium hard unsolved; do
  python3 scripts/correr.py --grupo $g --timeout 60 --features ibex-features \
      --salida resultados/suites.csv ../../benchs/optim/$g/*.bch
done
python3 scripts/correr.py --grupo familias --timeout 60 --corte 2 --features ibex-features \
    --salida resultados/familias.csv instancias/*.bch
for e in 1e-1 1e-2 1e-3 1e-4 1e-6 1e-8; do
  python3 scripts/correr.py --grupo precision --timeout 60 --opciones "-r $e -a $e" \
      --salida resultados/precision.csv instancias/{trid_06,bola_06,esfera_eq_06,styblinski_05,cadena_12,rosenbrock_20}.bch
done
python3 scripts/analizar.py      # -> resultados/resumen.md y figuras/
```

Las tablas completas están en [`resultados/resumen.md`](resultados/resumen.md) y los datos
crudos (una fila por corrida) en `resultados/*.csv`.

## Tres experimentos

* **A. Suites del repositorio** (`benchs/optim/{easy,medium,hard,unsolved}`, 177 instancias COCONUT).
  Muestran cómo se comporta en problemas reales y qué características tienen los que no resuelve.
* **B. Familias escalables** (generadas, n = 2…50). Cada familia aísla **una** fuente de dificultad,
  de modo que se mide cómo crece el costo con n y no sólo si la instancia se resuelve:

  | familia | estructura | f* conocido |
  |---|---|---|
  | `trid` | cuadrática **convexa** acoplada (x_i·x_{i-1}), dominio [−n², n²] | −n(n+4)(n−1)/6 |
  | `rosenbrock` | valle no convexo, un mínimo | 0 |
  | `rastrigin` | separable, ~11ⁿ mínimos locales | 0 |
  | `styblinski` | separable, 2ⁿ mínimos locales | −39.166·n |
  | `bola` | lineal sobre bola (restricción **convexa**) | −√n |
  | `esfera_eq` | lineal sobre esfera (**igualdad**) | −√(Σi²) |
  | `cadena` | lineal con restricciones bilineales no convexas x_i·x_{i+1} ≥ 1 | — |

* **C. Costo de la precisión**: las mismas 6 instancias con ε = 10⁻¹ … 10⁻⁸.

## Resultados

### A. Suites: el límite práctico está entre 10 y 20 variables

| suite | resueltas | t geo (s) | nodos mediana |
|---|---|---|---|
| easy | 96/101 (95%) | 0.009 | 23 |
| medium | 29/31 (94%) | 1.6 | 2 782 |
| hard | 2/7 (29%) | 9.4 | 9 340 |
| unsolved | 8/38 (21%) | 4.2 | 1 659 |

| n variables | 1–5 | 6–10 | 11–20 | 21–50 | >50 |
|---|---|---|---|---|---|
| % resueltas en 60 s | 94% | 87% | 67% | 30% | 25% |

![suites](figuras/suites_tiempo_vs_n.png)

* **El tamaño no lo explica todo.** Hay instancias de 2 a 3 variables sin resolver (`ex8_1_3`, `least`:
  más de 2·10⁵ nodos) y una de 55 variables resuelta en 2 s (`ex8_2_4`). Las curvas de tiempo de la
  derecha separan bien las suites. La de *unsolved* empieza a subir a partir de 1 s, así que un
  límite mayor (600 s) probablemente resolvería algunas más.
* **Las igualdades pesan:** 70% de éxito con igualdades contra 86% sin ellas. Sin embargo, las
  instancias con igualdades también son más grandes (n medio 15.9 contra 6.7), así que este dato
  todavía no separa ambos efectos.
* **Dos modos de falla distintos** entre las no resueltas (ver tabla en `resumen.md`):
  1. **No encuentra punto factible** (UB = +∞): `water*`, `chenery*`, `chakra*`, `ex5_3_3`, `ex8_4_8`.
     Todas tienen muchas igualdades (25–53). El cuello de botella es la **cota superior**.
  2. **Encuentra un buen UB pero no cierra la brecha**: `chem*`, `sambal`, `qp1/qp2`, `pollut`.
     El cuello de botella es la **cota inferior**. `qp1`/`qp2` (n = 50, DAG de 5 000–10 000 nodos)
     sólo procesan unas 1 200 celdas en 60 s: el costo **por nodo** limita antes que el número de nodos.
* Instancias de *unsolved* que la versión actual sí resuelve: `immun`, `linear`, `srcpm`, `srcpm-1`,
  `ex14_1_7`, `ex5_4_4`, `ex7_2_9`, `ex8_2_4`. La carpeta proviene de una versión antigua.

### B. Familias: la estructura importa mucho más que n

![familias](figuras/familias_escalabilidad.png)

| familia | n máx resuelto (60 s) | crecimiento de nodos | tipo |
|---|---|---|---|
| rastrigin | ≥ 50 (0.7 s) | ×1.06 por variable | ~lineal |
| rosenbrock | ≥ 50 (2.2 s) | ×1.07 | ~lineal |
| cadena | 20 | ×1.5 | exponencial suave |
| trid | 8 | ×4.2 | exponencial |
| esfera_eq | 8 | ×4.8 | exponencial |
| bola | 8 | ×5.1 | exponencial |
| styblinski | 6 | ×7.0 | exponencial |

**Rigor:** en las 51 corridas resueltas con óptimo conocido, el intervalo [LB, UB] contiene a f*.

Lecturas (son hipótesis para investigar, no conclusiones):

* **Rastrigin y Rosenbrock son fáciles por una razón que no tiene que ver con su multimodalidad.**
  Ambas son sumas de términos ≥ 0 (o ≥ −10 en Rastrigin) con f* = 0. Por eso la cota inferior trivial de
  intervalos ya coincide con f*, y basta que la búsqueda local encuentre el óptimo para terminar.
  **No sirven como prueba de multimodalidad para un B&B por intervalos.** Styblinski-Tang, donde
  f* no coincide con esa cota trivial, crece de forma exponencial (×7 nodos por variable), como se esperaría con 2ⁿ mínimos locales.
* **Lo más llamativo: la convexidad no ayuda.** `trid`, `bola` y `esfera_eq` son problemas convexos, o
  casi convexos, que un método local resuelve al instante. Aun así, ibexopt los procesa con crecimiento
  exponencial y se detiene en n ≈ 8–10. Hay dos sospechas:
  - **efecto cluster:** cerca de un óptimo sobre una frontera curva, hay muchas cajas pequeñas cuya LB
    queda justo por debajo de UB − ε. Lo confirma la parte C: en `bola`/`esfera_eq` los nodos crecen
    con la precisión pedida (174 → 11 794);
  - **dependencia en productos acoplados** (`trid`, con dominio [−n², n²]). En n = 10 el mejor UB encontrado
    fue 10 = f(0), contra f* = −210. La cota superior también falla en un problema convexo sin restricciones.
* `cadena` (bilineal no convexa) escala bastante mejor que las convexas. La propagación de restricciones
  sobre la cadena x_i·x_{i+1} ≥ 1 parece ser muy efectiva.

### C. Precisión

![precision](figuras/precision.png)

| ε | 10⁻¹ | 10⁻³ | 10⁻⁸ |
|---|---|---|---|
| bola_06 (nodos) | 174 | 2 748 | 11 794 |
| esfera_eq_06 | 78 | 3 232 | 10 874 |
| trid_06 | 3 990 | 4 096 | 4 544 |
| styblinski_05 | 7 582 | 10 842 | 13 238 |
| rosenbrock_20 | 136 | 164 | 246 |

Dos regímenes: en problemas con restricción curva activa el costo depende mucho de ε (efecto cluster).
En `trid` y `styblinski` casi no cambia, porque el costo ya se paga antes, al **descartar regiones lejanas**
del óptimo.

## Líneas tentativas que sugieren estos datos

1. **Efecto cluster en problemas convexos o con restricción curva** (`bola`, `esfera_eq`). Encaja con
   las *regiones de exclusión alrededor del óptimo local* (Krawczyk + KKT de Ipopt, Sec. 9.3 del
   documento) y con la *cota inferior lagrangiana* (Sec. 6). Hay un experimento directo:
   repetir B con `-lin=x2`, `-loup=ipoptxn`, `-cvx` de `ibex_best` y ver si el factor ×5 por variable baja.
2. **Cota superior en problemas con muchas igualdades** (`water`, `chenery`, `chakra`: UB = +∞). Corresponde a
   la línea de AbsTaylor/regiones interiores y al uso de Ipopt para el UB.
3. **Costo por nodo en DAGs grandes** (`qp1`/`qp2`: unas 1 200 celdas en 60 s). Aquí no hace falta podar más:
   cada nodo tiene que costar menos (contractores selectivos, *elegir la relajación en cada nodo*, Sec. 9.3).
4. **Benchmarks:** las familias con f* igual a la cota trivial (Rastrigin, Rosenbrock) no deberían usarse
   para evaluar mejoras a la cota inferior.

## Límites de este experimento

* **60 s** es un límite corto: subestima lo que se resuelve en las suites *hard*/*unsolved*.
* **Una sola semilla** y una sola máquina virtual. Las campañas A y B corrieron **en paralelo** (2 procesos
  en 4 núcleos), lo que agrega algo de ruido a los tiempos. Los **nodos**, en cambio, son deterministas.
* Las instancias de las suites **no traen f* de referencia en el repo**, así que el rigor sólo se verificó en
  las familias. Conviene revisar a mano tres resultados de las suites:
  `ex7_3_6` (declarada infactible en 0 nodos), `like` (sin punto factible) y `like-1` (no acotada).
  Los tres casos `*inf*`/`test_infinity1` no acotados son esperables por diseño.
* Las tasas por número de variables mezclan suites de dificultad muy distinta. Es una descripción, no un
  modelo causal.
* La carpeta `easy` tiene 102 entradas pero sólo 101 `.bch`. La otra es `hockschittkowski.mbx`.

## Archivos

```
scripts/correr.py            runner (reanudable, una corrida a la vez, parsea LB/UB/tiempo/nodos)
scripts/features.cpp         n.º variables, restricciones, igualdades, nodos del DAG
scripts/generar_familias.py  familias escalables + instancias/optimos.csv
scripts/analizar.py          tablas (resultados/resumen.md) y figuras/
instancias/                  98 .bch generados
resultados/{suites,familias,precision}.csv   datos crudos
```
