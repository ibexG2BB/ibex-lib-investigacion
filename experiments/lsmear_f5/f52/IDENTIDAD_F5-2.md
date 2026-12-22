# F5-2: resultado de las comprobaciones de identidad (fase `identity`, 2026-12-22)

**Estado**: la fase terminó con **«IDENTIDAD: FALLA»**, por un único punto de I2. Según F5-2_REGISTRO.md §5, **no se ha
hecho ninguna corrida cronometrada** ni ninguna corrida de V2 sobre E: se informa y se espera la decisión del equipo.

Archivos:
- `results/f52/identity_report.txt` (informe de `f52_identity.py`);
- `identity_I1_v1.tsv`, `identity_I1_v2.tsv`, `identity_I2.tsv` (líneas RESULT crudas);
- `identity_diag_hs117.txt` (diagnóstico);
- `runs_log.txt` y `driver_identity.log`.

## 1. Resultado

| # | Comprobación | Resultado |
|---|---|---|
| Integridad | sha del binario, 43 hashes del registro, sha256 de los 40 `.bch`, registro publicado (`7aefdbdbf`) | **pasa** |
| I1 | F4-2 E reproducido: 24 instancias × semillas 1-3 × V1 y V2, 300 s | **144/144 idénticas** (estado, celdas, uplo y loup) |
| I2 | Cribado reproducido (V1, semilla 1, 60 s) | R: **22/22** con SUCCESS y las mismas celdas. D: **17/18** con TIME_OUT; **hs117 termina con SUCCESS** |
| I3 | Indicadores de brazo (v2, v2n) | **pasa** |
| I4 | Reservas F52_H y F53_H sin tocar | **pasa** |

## 2. Diagnóstico de hs117 (solo V1, semilla 1; no es una semilla de evaluación)

| Corrida | Modo | Estado | Celdas | Tiempo | uplo | loup |
|---|---|---|---|---|---|---|
| Cribado F5-2a (2026-12-21) | 4 procesos en paralelo, 60 s | TIME_OUT | 16 196 | 60,0 s | 32,19142 | 32,350355 |
| I2 (hoy) | 4 procesos en paralelo, 60 s | SUCCESS | 17 274 | 56,8 s | 32,317943 | 32,350261 |
| Diagnóstico 1 (hoy) | secuencial, 300 s | SUCCESS | **17 274** | 43,2 s | 32,317943142174813 | 32,35026108531698 |
| Diagnóstico 2 (hoy) | secuencial, 300 s | SUCCESS | **17 274** | 41,9 s | idéntica | idéntica |

**Lectura:**
1. **El árbol es determinista.** Las tres corridas que terminan hacen 17 274 celdas, con cotas idénticas hasta el
   último dígito.
2. **El corte del cribado es coherente con un prefijo de ese árbol.**
   - El cribado se paró con 16 196 celdas, el 94 % del árbol.
   - Su uplo, 32,19, está por debajo del final; su loup, 32,350355, está por encima del final, porque el árbol
     encuentra después un punto algo mejor.
   - No hay nada incompatible.
3. **La diferencia es de velocidad, no de reproducibilidad.**
   - En secuencial, V1 resuelve hs117 en unos 43 s (2,5 ms por celda).
   - Con 4 procesos en paralelo tarda bastante más: 3,7 ms por celda en el cribado y 3,3 ms hoy.
   - hs117 está justo en el borde de 60 s. El cribado la clasificó en D porque, en ese momento, la máquina
     procesaba celdas algo más despacio.
4. **Variabilidad general de las corridas en paralelo.**
   - Con 60 s, las celdas procesadas por las instancias de D varían entre 0,61 y 1,23 veces respecto del cribado.
   - En R, con las mismas celdas, el tiempo de hoy es una mediana de 1,10 veces el del cribado.
   - Es la razón por la que el protocolo mide el tiempo **solo** en corridas secuenciales y emparejadas. No afecta a la
     comparación V1/V2.

**Qué falló en el diseño de la comprobación.**
- El criterio de I2 para D («TIME_OUT») mezcla dos cosas:
  - la **reproducibilidad**: el mismo árbol, la misma corrida;
  - la **clasificación** del cribado, que depende de la velocidad a 60 s.
- Un criterio que separase las dos habría aceptado «TIME_OUT, o SUCCESS con al menos las celdas del cribado y cotas
  compatibles». hs117 lo cumple.
- Es un fallo de especificación de la comprobación, que no anticipé al registrarla.

## 3. Consecuencias si se continúa sin cambiar nada del registro

- **hs117 sigue en D**: el estrato se fija con el cribado y no cambia (DISENO §3.4).
- Con 300 s, V1 la resolverá probablemente en las tres semillas. Se comparará con la regla ordinal (razón de celdas
  < 0,95 victoria, > 1,05 derrota) y entrará en C5, pero **no en ρ**.
- Ningún dato de V2 interviene en esta situación.

## 4. Opciones

| | Opción | Efecto |
|---|---|---|
| **A** (recomendada) | Dar I2 por superada, con esta explicación documentada. hs117 sigue en D, como fija el registro. El informe la señala como instancia «de borde» y da su resultado ordinal por separado | Ningún cambio en la composición ni en el análisis. Se escribe la marca `identity end` en `runs_log.txt` con referencia a la decisión, y se lanzan las fases cronometradas |
| B | Pasar hs117 a R | Cambia la composición registrada después del registro, aunque no por resultados de V2. Añadiría una familia a R (K = 15). **No lo recomiendo**: es justo el tipo de decisión flexible posterior al registro que queremos evitar |
| C | Considerar fallida la identidad y revisar el diseño | Sin motivo técnico: la reproducibilidad está confirmada (I1 144/144, I2 R 22/22, hs117 determinista) |

Recomiendo **A**.

## 5. Decisión del equipo (2026-12-22): opción A, excepción metodológica documentada

**Autorización**: el equipo acepta el diagnóstico de hs117 y autoriza la opción A. Considera que las corridas
adicionales con V1 y la semilla 1 respaldan que la discrepancia se debe a la variabilidad del tiempo de ejecución, y
no a un problema de reproducibilidad del algoritmo.

**Excepción metodológica**:
- I2 se da por superada con una excepción declarada: **hs117 (D) terminó con SUCCESS a los 60 s, en lugar de
  TIME_OUT**.
- **Justificación** (§2):
  - el árbol es determinista: 17 274 celdas y cotas idénticas en dos corridas secuenciales;
  - el corte del cribado (16 196 celdas) es coherente con un prefijo de ese árbol;
  - la diferencia se explica por la velocidad de las corridas en paralelo en el borde de 60 s.
- **Lo que no cambia**:
  - el criterio de I2 no se reescribe;
  - el resultado original se conserva tal cual: `results/f52/identity_report.txt` dice «IDENTIDAD: FALLA» y
    `identity_I2.tsv` no se modifica;
  - la marca de `runs_log.txt` «identity FALLA» se mantiene. Se añade después la marca «identity end», con referencia
    a esta sección.

**Condiciones de la autorización** (se cumplen todas):
1. **hs117 sigue en el estrato D**, como quedó en el cribado original. No entra en ρ, sí en C5 con la regla ordinal.
2. **No se modifica la composición** de los conjuntos de evaluación (F52_E, F53_E) ni de reserva (F52_H, F53_H).
3. **El informe final presenta aparte el comportamiento de hs117**:
   - semilla a semilla: estado, celdas, tiempo y resultado ordinal de V1 y V2;
   - qué cambiaría si se tratara como una instancia de R, **solo como descripción**: no es una sensibilidad registrada
     y no cambia ningún análisis.

   Se obtiene de `per_seed.csv` y `hard.csv`. No se modifica `f52_analyze.py`.
4. **Se mantienen** los criterios, las semillas (2, 3 y 4), el límite de 300 s y los análisis registrados
   (F5-2_REGISTRO.md y `registro_hashes_f52.txt`, sin cambios).
5. Si aparece una nueva discrepancia de integridad, reproducibilidad o corrección, **se detiene la fase** y se informa
   antes de modificar el protocolo. Esto incluye:
   - un estado INFEASIBLE o UNBOUNDED_OBJ frente a un punto factible;
   - intervalos [uplo, loup] disjuntos;
   - repeticiones que no coinciden;
   - celdas cronometradas distintas de las celdas con registro;
   - indicadores de brazo incorrectos.

   Para detectarlo mientras corren las fases se usa `f52/f52_watch.py`, que solo lee los resultados.
