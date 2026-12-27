# Techo de A(ii): cota lagrangiana con multiplicadores frescos en cada nodo

## Pregunta

¿Cuántos nodos ahorraría tener multiplicadores nuevos en cada caja, en vez de los de la última llamada a Ipopt? Esa es la ganancia máxima que podría dar obtenerlos de los duales del LP (A(ii)).

## Brazos

Todos con el binario corregido (`build-fix`) y timeout de 60 s.

| Brazo | Configuración |
|---|---|
| `completo_fix` | Ipopt cada ~100 nodos; cota con multiplicadores de la última llamada (backoff 64). |
| `techo_a2` | Ipopt en todos los nodos (`--ipopt-freq 1`); cota revisada en todos (`--cvx-backoff=0`). |
| `techo_ub` | Control: Ipopt en todos los nodos, sin cota lagrangiana. Separa el efecto de tener una mejor cota superior. |

## Resultado 1: techo_a2 frente a completo_fix (275 instancias)

Razones de nodos y tiempo, techo_a2 / completo_fix, en las instancias que resuelven ambos.

| Grupo | Resueltas (completo / techo) | Nodos [IC 95 %] | Tiempo |
|---|---|---|---|
| easy | 97 / 97 | 0,90 [0,78; 0,97] | 1,28 |
| medium | 29 / 28 | 0,81 [0,67; 0,94] | 2,36 |
| hard | 7 / 4 | 0,79 [0,51; 1,00] | 2,25 |
| unsolved | 15 / 13 | 0,96 [0,87; 1,01] | 1,23 |
| familias | 85 / 85 | 0,65 [0,52; 0,78] | 1,03 |
| **Total** | **233 / 227** | **0,785 [0,71; 0,86]** | 1,28 |

- techo_a2 no gana ninguna instancia.
- Pierde 6 por tiempo: ex8_4_4bis, chem-1, chem, ex6_2_10, chenery-1 y ex8_1_3.

## Confusión: la ganancia viene sobre todo de la cota superior

Separé los efectos en 4 instancias, corriendo cada una con y sin Ipopt en cada nodo, y con y sin la cota. Los valores son nodos.

| Instancia | Base | + cota | Ipopt en cada nodo | Ipopt en cada nodo + cota |
|---|---|---|---|---|
| ship-1 | 680 | 680 | **6** | 6 |
| ex7_2_3 | 2618 | 2618 | **1384** | 1384 |
| abelbis | 13770 | 306 | 13458 | **232** |
| ex6_2_6 | 27000 | 12444 | 26988 | 12478 |

- En ship-1 y ex7_2_3, las mayores ganancias del techo vienen de la cota superior: Ipopt encuentra antes una buena solución. Los multiplicadores frescos no influyen.
- Los multiplicadores frescos solo ayudan en abelbis (306 → 232, una razón de 0,76). En ex6_2_6 no ayudan.

## Resultado 2: efecto aislado de A(ii), con el control techo_ub

Se usan las 198 instancias que resuelven los cuatro brazos. Para separar el efecto, se compara lo que la cota gana con multiplicadores frescos frente a lo que gana con los de la última llamada a Ipopt, ambos medidos contra el mismo régimen de Ipopt sin cota.

| Comparación | Nodos [IC 95 %] |
|---|---|
| Cota con multiplicadores frescos: techo_a2 / techo_ub | 0,553 [0,43; 0,70] |
| Cota con multiplicadores de la última llamada: completo_fix / relax_ipopt | 0,559 [0,43; 0,71] |
| **Efecto propio de A(ii)** (cociente de las dos razones) | **0,990 [0,97; 1,01]** |
| Solo cota superior: Ipopt en cada nodo, sin cota (techo_ub / relax_ipopt) | 0,768 [0,68; 0,86] |

- Por grupo, el efecto propio de A(ii) va de 0,98 a 1,00. La excepción es hard, con 4 instancias: 0,79 [0,48; 1,00].
- Mejora en sambal, schwefel5 y schwefel5-abs (de 0,38 a 0,49), pero empeora en launch (3,7).

## Veredicto

**A(ii) queda descartada.**
- Con multiplicadores frescos en cada nodo, la cota gana lo mismo que con los de la última llamada a Ipopt. El techo es de 1 % (0,99).
- Obtener los multiplicadores de los duales del LP no puede ganar más que eso, porque solo cambia de dónde salen.

**Hallazgo lateral.** Llamar a Ipopt en todos los nodos mejora la cota superior: los nodos bajan a 0,77. Pero el tiempo sube (×1,28 sobre completo), así que es la misma pregunta de cuándo llamar a Ipopt, que en tiempo ya dio ~1,00.
