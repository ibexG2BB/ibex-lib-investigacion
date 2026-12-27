# Estado de la rama `research/lucas/ml-initial` (al 24/12/2026)

**Línea actual.** Auditoría de solvers globales no rigurosos (10.2) en problemas con una red
neuronal `tanh` embebida (10.7), con un árbitro riguroso basado en Ibex. Detalle completo en
`experiments/auditoria/redes/README.md` (secciones 1–16).

## 1. Lo hecho

**Exploración de IbexOpt (09–11/12).** `experiments/basicos`, `complejidad` y `componentes`.
* IbexOpt base resuelve 96/101 (easy), 29/31 (medium), 2/7 (hard) y 8/38 (unsolved) en 60 s.
* En las 51 corridas resueltas con óptimo conocido, su intervalo lo encierra.
* Los componentes de `ibex_best` disponibles resuelven 144 de 177 instancias, frente a 130 de la base, en 0,58× el tiempo.

**Línea ML (14–16/12, cerrada).** `experiments/ml`, `reformulacion`. Un oráculo de decisiones deja
poco margen: como máximo 9 % por elegir mejor la bisección y 1,01–1,02 en Ipopt y en la cota lagrangiana.

**Auditoría en redes (16–24/12).** Piloto de 80 instancias y escala de 64 (hasta 6 entradas,
16 neuronas por capa y 4 capas). Solvers: SCIP, MAiNGO, Gurobi, BARON y Couenne. Resultados principales:
* **Óptimos con puntos que violan la red** en Gurobi, SCIP y MAiNGO: hasta 71× la tolerancia en el piloto
  estándar y 213× en escala. La formulación con una variable por neurona amplifica la violación.
* **Falsos veredictos sin aviso.**
  * SCIP: 3 de 80 óptimos falsos en espacio completo, y depende de la semilla (−2,3577 o −2,5109).
  * Couenne: falsos óptimos y falsos infactibles; el peor es una red entrenada, con −2,07 frente a −3,07.
  * BARON: 0,364 frente a 0,099, solo con una escritura de `tanh`.
  * MAiNGO aborta en vez de equivocarse.
* **Dependencia de reformulaciones equivalentes.** Entre 10 y 41 de 80 casos cambian de resultado
  según la escritura de `tanh`, en los 5 solvers. En Couenne también influye el orden del modelo.
* **Estándar común** (`scripts/estandar.py`). Los mismos archivos `.nl` con huella sha256: 864, más
  432 de la forma `arbol`. Mismo protocolo (1 hilo, brecha 10⁻⁹, tolerancia 10⁻⁶) y mismo juicio.
  Piloto completo en WSL con 5 solvers (2.400 corridas).
* **Árbitro.** `ibex_best` con la corrección de `Atanh`, combinado con el árbitro anterior. Cierra
  80/80 del piloto y 50/64 de escala. En otro entorno de software (Ubuntu 26.04 frente a 24.04) da
  los mismos veredictos en las 144 instancias.
* **Modo "verificar afirmación"** (`--initial-loup`). Confirma 5 de las 14 instancias que Ibex no
  cierra, y la cobertura sube a 55/64. Ninguno de los 44 óptimos declarados en esas 14 resultó falso.

## 2. Lo que no funcionó (y lo que hubo que corregir)
* **Línea ML:** se descartó.
  * La cota sin Ipopt da 0,99 en nodos.
  * La restricción combinada ya está publicada (Domes y Neumaier, 2016).
  * La reformulación se solapa con el trabajo de otro investigador.
  * La infraestructura de `ml-branching` no reproduce bit a bit: coincide el 31 % de las etiquetas.
* **El árbitro mismo tenía un error:** la linealización afín de `tanh` no era rigurosa. Está en
  `ibexopt-ml` y, con otra fórmula, en `ibex_best` (`Atanh`). Sin corregir, `ibex_best` declara −1,2336
  donde el óptimo verificado es −1,2370. La corrección de 4 líneas está en el fork privado
  `ibexG2BB/ibex_best`, rama `auditoria/atanh-fix` (bfee81b).
* **Couenne:** la primera tanda se descartó por un error de Bonmin al leer nombres de variables. La caída
  de `styb` venía de la lectura vía Pyomo, no de Couenne.
* **Explicación corregida (24/12):** el 23/12 atribuimos los errores de Couenne en espacio reducido solo
  a su lector `.nl`.
  * El lector sí tiene un error: calcula mal el índice de una variable definida anidada (`nl2e.cpp`),
    y con 3 o más capas reconecta la red.
  * Pero con la forma `arbol`, y en el mismo binario del servidor, los falsos veredictos solo bajan de
    55 a 27; hay casos incluso con una capa. Couenne también falla por su algoritmo.
* **Bajar la tolerancia no es solución:**
  * SCIP resuelve menos (63→49 en reducido y 74→44 en completo);
  * MAiNGO no baja de ~10⁻⁶;
  * aparecen falsos óptimos nuevos.
* **El resultado depende de la compilación.** El Couenne compilado en el servidor y el de AMPL difieren
  con el mismo modelo.
* **Límite del árbitro:** 9 de 64 instancias de escala quedan arbitradas solo en parte. Son redes
  aleatorias con 39 a 96 mínimos locales, redes entrenadas con 6 entradas y una red casi lineal. Con
  más tiempo la cota no se mueve.

## 3. Cómo reproducir (desde `experiments/auditoria/redes`)
* **Entorno.** Ubuntu 26.04 o `entorno/Dockerfile`, con Ipopt 3.14.19, MUMPS 5.8.2 y GCC 15.2. Venv con
  `pyomo`, `pyscipopt` y `maingopy`. BARON, Gurobi y Couenne vía AMPL. El árbitro es `ibex_best` del fork
  privado, rama `auditoria/atanh-fix`; su ruta se da en `IBEX_BEST_PARCHE`.
* **Comandos.**
  ```bash
  python scripts/estandar.py comprobar                          # sha256 de los 1296 modelos
  python scripts/estandar.py verificar --solver baron           # versión, opciones y avisos
  python scripts/estandar.py correr --solver baron --etiqueta baron-wsl --conjunto piloto --tlim 30 --jobs 2
  python scripts/estandar_piloto.py                             # tabla común del piloto
  python scripts/ibex_best.py correr --config full-parche       # árbitro → resultados/ibex_best.jsonl
  python scripts/verificar_afirmacion.py correr --tlim 300 --jobs 4 && python scripts/verificar_afirmacion.py resumen
  ```
* **Cuidados.** Los veredictos se pueden comparar entre máquinas; los tiempos, solo dentro de una
  misma máquina. Las corridas del servidor se escriben fuera del repositorio (`AUD_SALIDA`) para no
  chocar con los push desde WSL.

## 4. Plan
1. **Cifras oficiales de `arbol`:** correr en WSL scip, baron, gurobi y couenne con `--form arbol`
   (960 corridas, ~1 h), con el mismo binario que el resto del piloto.
2. **Grupo de control sin redes** (propuesta pendiente de aprobación):
   * unos 234 problemas clásicos de `ibex_best/benchs/optim/all`, sin muestrear;
   * 2 familias con `tanh` sin capas (programación sigmoidal y ajuste de una neurona);
   * una prueba de reformulaciones equivalentes.

   Requiere un traductor de Minibex a `.nl`, validado contra Ibex.
3. **Estadística:** varias semillas y permutaciones por caso, tasas con intervalos de confianza, y el
   estándar también en escala (60 s).
4. **Caso de decisión:** mostrar un problema donde un falso óptimo cambia la decisión que se tomaría con el modelo.
5. **Cierre:** reportar los errores (Ibex/`ibex_best`, Couenne, BARON), si el grupo lo decide, y redactar.
