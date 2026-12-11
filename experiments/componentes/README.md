# Ablación de componentes de `ibex_best` (lo que está disponible en las ramas de rilianx/ibex-lib)

Continuación de [`experiments/complejidad/`](../complejidad/README.md). Allí se encontró hasta dónde llega
`ibexopt` base y cuáles son sus cuellos de botella. Aquí se mide cuánto aporta cada componente de
`ibex_best` (Sección 8 del documento de estado del arte) sobre las **mismas 275 instancias**, con el **mismo
límite de 60 s**, y se contrasta con la Tabla 1 del documento.

## Qué componentes había y cuáles se pudieron medir

`rilianx/ibex_best` ya no es público. Las ramas de `rilianx/ibex-lib` se copiaron al fork como
`upstream/<rama>` (32 ramas; `master` y esta rama no se tocaron). Allí se buscaron los seis componentes:

| componente (opción en el paper) | ¿dónde está? | medido aquí |
|---|---|---|
| Ipopt para la cota superior (`-loup=ipoptxn`) | `upstream/ml-branching`, `ibexopt-ml --loup ipoptxn` | **sí** |
| Cota inferior lagrangiana certificada (`-cvx`) | `upstream/ml-branching`, `ibexopt-ml --cvx-close` | **sí** |
| Relajación afín ART + X-Taylor (`-lin=art+x2`) | `ml-branching`: `--relax both` = ART + **X-Taylor de primer orden** | **en parte** (sin X2) |
| X2-Taylor (`-lin=x2`) | en ninguna rama | no |
| Multiplicación afín exacta (`-arith=exact`) | en ninguna rama | no |
| Simplex autocertificado SC (`-hull=sc`) | `upstream/dfb-sc-paper`, pero con **otro driver** (`ibexopt_esc`) | no (ver abajo) |

**Por qué SC quedó fuera:** su binario no es `ibexopt`. Usa otra precisión (10⁻⁶), búsqueda en haz y otro
bisector. Con la misma relajación X-Taylor necesita 28 396 nodos en `alkyl`, donde `ibexopt` necesita 54.
Su ablación R0→R6 se controla con variables de entorno internas que también cambian la contracción.
Mezclarlo con estas corridas habría producido una comparación inválida.

## Configuración

| | |
|---|---|
| Binario | `ibexopt-ml` de `upstream/ml-branching` (commit `226c9712e`, Ibex 2.8.9), Release, gaol + SoPlex 4.0.2 |
| Ipopt | 3.11.9 (paquete `coinor-libipopt-dev`, la versión que pide `EXPERIMENTS.md` de esa rama) |
| Instancias | las 177 de `benchs/optim/{easy,medium,hard,unsolved}` + las 98 familias de `../complejidad/instancias` |
| Límite | 60 s de CPU, semilla 1, precisión por defecto (`-r 1e-3`, `-a 1e-7`) |
| Ejecución | 3 brazos en paralelo en 4 núcleos (cada brazo en serie). Los **nodos** son deterministas; los tiempos tienen algo de ruido |

**Validación de la referencia.** El brazo `ref` de `ibexopt-ml` reproduce `ibexopt` base. Hay que agregar
`--kkt` en problemas sin restricciones, porque `ibexopt` lo activa solo y `ibexopt-ml` no; el runner lo hace
con `--kkt-auto`. Sobre las 275 instancias, 183 de las 191 resueltas por ambos (96 %) tienen exactamente los
mismos nodos que la base de ayer, y 265/275 terminan con el mismo estado. Las diferencias vienen de
2.8.8 → 2.8.9 (y del ruido en los tiempos al borde del límite). Todas las razones se calculan contra `ref`,
que usa el mismo binario.

### Brazos (diseño "agregar uno" / "quitar uno" de la Sección 8.1)

| brazo | opciones sobre `ref` | equivale en el paper a |
|---|---|---|
| `ref` | — | Ibex develop |
| `relax` | `--bisector lsmear-lffix --relax both` | + ART (con X-Taylor), sin X2 |
| `ipopt` | `--loup ipoptxn --ipopt-diam=1e8` | + Ipopt |
| `ipopt_cvx` | `ipopt` + `--cvx-close --cvx-backoff=64 --cvx-test 2` | + Ipopt + cota lagrangiana |
| `relax_ipopt` | `relax` + `ipopt` | completo − cota lagrangiana |
| `completo` | `relax` + `ipopt` + cota lagrangiana | `ibex_best` **sin X2, exact ni SC** |

Reproducir (los dos binarios se compilan en worktrees fuera del repo):

```bash
git worktree add --detach ../wt-ml origin/upstream/ml-branching
sudo apt-get install -y coinor-libipopt-dev liblapack-dev libblas-dev
cd ../wt-ml && mkdir build-fix && cd build-fix
cmake .. -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DIBEX_WITH_IPOPT=ON && make -j4 ibexopt-ml
```

```bash
cd experiments/componentes
BIN=/ruta/wt-ml/build-fix/bin/ibexopt-ml JOBS=3 TLIM=60 bash scripts/brazos.sh
python3 scripts/comparar.py      # -> resultados/resumen.md y figuras/
```

## Resultados

Las tablas completas, incluido el desglose por suite y por instancia de familia, están en
[`resultados/resumen.md`](resultados/resumen.md).

### Suites (177 instancias)

| brazo | resueltas | PAR2 (s) | razón de tiempo [IC 95 %] | razón de nodos | +/− |
|---|---|---|---|---|---|
| ref | 130 | 33.9 | 1.00 | 1.00 | — |
| + relax | 138 | 28.7 | 0.80 [0.70, 0.91] | 0.67 | +9 / −1 |
| + Ipopt | 132 | 32.3 | 0.76 [0.63, 0.94] | 0.26 | +2 / −0 |
| + Ipopt + lagrangiana | 139 | 27.6 | 0.68 [0.53, 0.84] | 0.23 | +9 / −0 |
| completo − lagrangiana | 139 | 27.5 | 0.62 [0.50, 0.78] | 0.18 | +10 / −1 |
| **completo** | **144** | **23.8** | **0.58 [0.45, 0.74]** | **0.16** | **+15 / −1** |

"Quitar uno" desde `completo`: quitar la cota lagrangiana → 1.15 [1.04, 1.30] (−6/+1); quitar las
relajaciones → 1.15 [1.03, 1.32] (−7/+2); quitar Ipopt y la lagrangiana → 1.41 [1.15, 1.76] (−8/+2).

![perfiles](figuras/perfil_suites.png)

**Rigor:** en ninguna instancia se contradicen los intervalos [LB, UB] de dos brazos, y en las familias
341/341 corridas encierran el f* conocido. En 41 corridas de `esfera_eq` el UB queda 4.5·10⁻⁹ (relativo)
**bajo** f*. No es una falla: Ibex relaja la igualdad a |h| ≤ 10⁻⁸, y ese UB queda por encima del óptimo
del problema relajado (f*·√(1+10⁻⁸)). La base no lo mostraba porque nunca llegaba a ese punto; Ipopt sí.

### Los componentes se especializan por tipo de instancia

| suite | mejor ganancia de `relax` | mejor ganancia de `ipopt_cvx` | `completo` |
|---|---|---|---|
| medium (31) | 0.55, +3 | 0.47, +0 | 0.28, +3 |
| hard (7) | **0.47, +3** | 0.87, +1 | 0.47, +2 |
| unsolved (38) | 0.96, +2/−1 | **0.15, +7** | 0.13, +8/−1 |
| familias (98) | 0.70, +1/−1 | **0.30, +16** | 0.28, +16 |

* Las **relajaciones** ganan donde la base tenía la brecha abierta con un buen UB (`hard`: `chem*`, `sambal`).
* **Ipopt + lagrangiana** gana donde los problemas tienen estructura convexa o casi convexa (`unsolved`, familias).
* En `hard`, `completo` resuelve una instancia **menos** que `relax_ipopt` (4 contra 5). Activarlo todo no es
  lo mejor en todas partes.

### Los dos modos de falla de la base

| modo de falla en `ref` | n | `ipopt`: UB finito | resueltas por `completo` |
|---|---|---|---|
| sin punto factible (UB = +∞: `water`, `chenery`, `chakra`…) | 12 | **10/12** | **0/12** |
| UB finito, brecha abierta (`chem*`, `sambal`, `qp*`…) | 32 | — | **15/32** (`relax` solo: 9) |

Ipopt **resuelve el problema de la cota superior** en 10 de 12 instancias, pero ninguna termina: una vez
encontrado el punto, el cuello de botella pasa a ser la cota inferior.

### Familias escalables: el resultado más fuerte

| familia | ref | relax | ipopt | ipopt + lagrangiana | completo |
|---|---|---|---|---|---|
| bola | n ≤ 8 (×5.1/var) | n ≤ 10 (×2.8) | n ≤ 8 | **n ≤ 50, 0 nodos** | **n ≤ 50, 0 nodos** |
| esfera_eq | n ≤ 8 (×4.7) | n ≤ 8 (×2.9) | n ≤ 8 | **n ≤ 50, 0 nodos** | **n ≤ 50, 0 nodos** |
| trid | n ≤ 8 (×4.2) | n ≤ 8 (×3.5) | n ≤ 8 | n ≤ 8 (×4.3) | n ≤ 8 (×3.6) |
| styblinski | n ≤ 6 (×7.0) | n ≤ 6 (×6.0) | n ≤ 6 | n ≤ 6 (×7.4) | n ≤ 6 (×5.6) |
| cadena | n ≤ 20 | n ≤ 15 | n ≤ 20 | n ≤ 20 (4× menos nodos) | n ≤ 20 |

![familias](figuras/familias_nodos.png)

* **Se confirma la hipótesis de `experiments/complejidad`.** En `bola` y `esfera_eq` el lagrangiano es
  globalmente convexo (μ > 0 multiplicando Σx²), así que la cota es exacta desde la raíz. El efecto cluster
  desaparece: de crecimiento ×5 por variable con tope en n = 8, a **0 nodos hasta n = 50**.
* **Pero la cota no se activa en problemas sin restricciones** (`trid`, `styblinski`, `rosenbrock`, `rastrigin`).
  Las estadísticas internas (`--cvx-stats`) dan `cvx_with_dual = 0` en las cuatro familias: la cota nunca
  se calcula. En los problemas con restricciones sí se calcula (`bola`: 1, `cadena`: 13). Es una limitación de
  la implementación, no de la idea: en `trid` el lagrangiano es f misma, que es convexa. En COCONUT casi no
  importa, porque casi todas las instancias tienen restricciones. En problemas sin restricciones, Ipopt solo
  aporta el UB (que en `rosenbrock` cierra en 0 nodos) y la cota inferior sigue siendo la de intervalos.

## Contraste con la Tabla 1 del documento

| | paper (298 COCONUT, 30 s, vs develop) | aquí (177 suites, 60 s, vs `ref`) |
|---|---|---|
| + relajaciones | ART 0.74 (+12); X2 0.71 (+7) | ART + X-Taylor + lffix: 0.80 (+9/−1) |
| + Ipopt | 0.56 (+8) | 0.76 (+2) |
| + Ipopt + lagrangiana | 0.42 (+23) | 0.68 (+9) |
| quitar lagrangiana | 1.22 (−10) | 1.15 (−6/+1) |
| quitar Ipopt y lagrangiana | 2.08 (−17) | 1.41 (−8/+2) |
| configuración completa | **0.27** (+33), con X2, exact y SC | **0.58** (+15/−1), sin X2, exact ni SC |

* **Coincide en la dirección y en el orden de importancia.** Ipopt + lagrangiana es el bloque que más aporta
  al "quitar uno", las relajaciones vienen después, y nada empeora el rigor.
* **Las magnitudes son menores aquí.** Hay al menos tres razones:
  1. Faltan tres componentes (X2, exact y SC), que en el paper valen 0.71–0.80 cada uno al agregarlos.
  2. Nuestro conjunto tiene un 57 % de instancias *easy* que se resuelven en milisegundos y casi no dejan margen.
  3. La referencia es Ibex 2.8.9, no "develop".
* **Las ganancias se solapan menos que en el paper.** El producto de las razones de "agregar uno" (relax 0.80 ×
  Ipopt + lagrangiana 0.68 = 0.54) está cerca del combinado medido (0.58). En el paper, 0.17 contra 0.27.
  Con solo dos bloques, y especializados en instancias distintas, se solapan poco.
* **Ipopt reduce 4× los nodos, pero solo 1.3× el tiempo** (0.26 contra 0.76): el costo de cada llamada se come
  parte de la ganancia. Esto es el *¿cuándo llamar al resolvedor local?* de la Sec. 9.3, medido.

## Qué significa para las líneas de investigación

1. **Elegir componentes por instancia o por nodo** (Sec. 9.3) tiene evidencia directa: las relajaciones
   ganan en `hard` y la lagrangiana en `unsolved` y en las convexas; activarlo todo pierde una instancia en `hard`.
2. **Cota inferior después de Ipopt:** en las 10 instancias donde Ipopt sí encuentra UB y aun así no terminan
   (`water`, `chenery`, `chakra`…) el cuello de botella ya es solo la cota inferior.
3. **Extender la cota lagrangiana a problemas sin restricciones** parece un arreglo concreto y barato. El caso
   `trid` (convexo, aún exponencial) serviría para medirlo.
4. **Recuperar X2-Taylor, la multiplicación exacta y SC** cerraría la diferencia con el 0.27 del paper. SC
   necesitaría portar `CtcSC` (`examples/sc_plugin` en `dfb-sc-paper`) a `ibexopt-ml`, no usar su driver.

## Límites

* Faltan 3 de los 6 componentes; esto **no** es una réplica de `ibex_best`.
* 60 s, una semilla, 3 brazos en paralelo en 4 núcleos (tiempos con algo de ruido; nodos deterministas).
* `ex7_3_6` sale **infactible en los 6 brazos**: todos coinciden, pero sigue sin un f* de referencia que lo confirme.
* La conclusión sobre problemas sin restricciones se basa en las estadísticas internas de este binario; no se
  revisó a fondo por qué la cota no recibe los datos de Ipopt en ese caso.

## Archivos

```
scripts/brazos.sh     define y corre los 6 brazos (usa ../complejidad/scripts/correr.py)
scripts/comparar.py   tablas (resultados/resumen.md), perfiles, rigor y familias (figuras/)
resultados/<brazo>.csv   una fila por corrida   (resultados/<brazo>.log: progreso)
```
