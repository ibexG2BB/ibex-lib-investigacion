# P2: bisección por strong branching en la búsqueda completa

Pregunta: la bisección es la única decisión con margen probado en COCONUT
(`ml-branching`: la mejor variable ahorra ~1/3 del subárbol por nodo; strong
branching bajó los nodos a 0.83 en 10 instancias). ¿Ese margen se traduce en
**tiempo**? Si SB reduce nodos pero no tiempo, aproximarlo barato es un
objetivo de aprendizaje legítimo, con un techo medible.

Brazos corridos a la vez (`experiments/componentes/scripts/brazos.sh`, 275
instancias, 60 s): `completo_r3` (LSmear-lffix, referencia), `completo_sb`
(`--oracle --oracle-score sb`: en cada nodo contrae los dos hijos de cada
candidato y elige el que poda más hijos, luego menor volumen) y
`completo_sbcons` (`--sb-ratio 0.1`: se aparta de LSmear solo si SB poda más
hijos, o los mismos con ≤ 10% del volumen abierto).

## Resultados (`resultados/resumen.md`)

Instancias resueltas por ambos donde alguna corrida tarda > 1 s:

| SB / LSmear | Resueltas | Nodos | Tiempo | Tiempo por nodo |
|---|---|---|---|---|
| SB puro | 209 / 225 (−16) | 1.14 [0.87, 1.49] (n=42) | 13.9 [9.1, 22.1] | 12.2× |
| SB conservador | 212 / 225 (−13) | **0.83 [0.73, 0.93]** (n=38) | 8.2 [6.4, 10.8] | 9.9× |

- **SB puro no reduce nodos en promedio** (1.14) y es muy inestable: baja
  mucho en algunas (`ship-1` 0.04, `ex9_2_5` 0.25) y explota en otras
  (`sambal` ×11, `rastrigin_12` ×7.8, `m4wd` ×5.3).
- **SB conservador reduce nodos un 17%** (0.83, menos nodos en 15 instancias y
  más en 2): el mismo valor que en `ml-branching` (0.83), ahora en 38
  instancias. Es el margen alcanzable de una bisección mejor informada.
- **Pero cada nodo cuesta ~10× más** (dos contracciones por candidato; en
  `rastrigin_50`, 50 candidatos: 52× el tiempo con los mismos nodos). En
  tiempo pierde en todas las instancias > 1 s y deja 13 sin resolver.

## Qué implica para aprender

El objetivo de aprendizaje sería **predecir la elección de SB sin hacer las
contracciones**. Su techo, si el modelo acertara siempre y costara cero, es la
reducción de nodos de SB conservador: **~17%** (el oráculo de un paso de
`ml-branching` llegaba a 0.67 en 7 instancias, con dives mucho más caros).
Está justo en el borde del criterio (≥ 15%), y `ml-branching` ya mostró que
los features baratos del nodo no predicen la contracción de los hijos (un
modelo con esos features acuerda con SB en 47% de los nodos).

Limitaciones: 60 s (SB queda muy castigado en las difíciles por su costo);
no se probaron variantes intermedias (SB solo en los primeros niveles, o
sobre los `--topk` mejores candidatos de LSmear), que bajarían el costo
sin cambiar el techo.
