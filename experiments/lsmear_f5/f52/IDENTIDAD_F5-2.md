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
