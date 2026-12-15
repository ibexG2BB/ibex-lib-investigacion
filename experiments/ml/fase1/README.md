# Fase 1: oráculo de componentes

**Pregunta:** si en cada región del árbol se pudiera elegir la mejor
configuración de componentes, ¿cuánto se ganaría frente a usar siempre la
misma? Si ni un oráculo perfecto gana ≳ 10–15% sobre la mejor configuración
fija, no vale la pena aprender esa decisión.

## Qué hace el oráculo

1. **Muestrear** (`scripts/oraculo.py muestrear`): corre la configuración
   completa (`lsmear-lffix`, `--relax both`, Ipopt, cota lagrangiana) y guarda
   la caja y el UB de 8 nodos de su trayectoria por instancia, más la raíz.
2. **Correr** (`scripts/oraculo.py correr`): para cada nodo, resuelve **su
   subárbol** con cada brazo: `ibexopt-ml --solve --box <caja del nodo>
   --initial-loup <UB del nodo>`. Anota tiempo y nodos hasta cerrarlo.
3. **Oráculo:** en cada nodo, el brazo que cerró su subárbol más rápido. El
   *regret* de una política es su costo dividido por el del oráculo.

La decisión se mantiene en todo el subárbol: mide el margen de un selector
perfecto **por región** (no nodo a nodo). La raíz da el oráculo **por
instancia**, para comparar. `--box` es una opción nueva de `ibexopt-ml`
(`parches/ibexopt-ml-box.patch`, 14 líneas; aplicado solo en el worktree
local, no en `upstream/ml-branching`).

| Brazo | Decisión que mide |
|---|---|
| `completo` | referencia (X-Taylor + afín, Ipopt, cota lagrangiana) |
| `xtaylor`, `affine` | qué relajación lineal usar |
| `sin_cvx` | si usar la cota lagrangiana |
| `sin_ipopt_cvx` | si llamar a Ipopt (la cota lagrangiana necesita sus multiplicadores) |
| `completo_rep` | réplica exacta de `completo`: mide el "margen" que da solo el ruido de tiempo |

**Instancias:** las 22 de las suites que `completo` resuelve con ≥ 100 nodos
en 0.5–30 s (`scripts/instancias.txt`). 22 × 9 nodos × 6 brazos = 1188
corridas, límite de 30 s por subárbol y 60 s por raíz.

## Resultados (`resultados/resumen.md`)

Regret frente al oráculo por región, en tiempo y por decisión (media
geométrica por instancia y luego entre instancias; 176 nodos internos):

| Decisión | `completo` fijo | mejor fijo | Subárboles grandes (≥ 0.1 s) | Nodos |
|---|---|---|---|---|
| Relajación {both, xtaylor, affine} | 1.11 | 1.11 (`completo`) / 1.12 (`affine`) | 1.17 / 1.14 | 1.02 |
| Cota lagrangiana {sí, no} | 1.01 | 1.01 | 1.02 | 1.00 |
| Ipopt + cota {sí, no} | 1.24 | 1.07 (`sin_ipopt_cvx`) | 1.24 | 1.01 |

Ruido: `completo` contra su réplica da 1.02 (diferencia típica 1.06×).

### 1. Ipopt: el margen del oráculo es un artefacto

En los subárboles, quitar Ipopt **ahorra** tiempo (0.81 con UB conocido);
en la instancia completa **cuesta** 1.77×. Sospecha: cada subárbol reinicia
el calendario de Ipopt (llamadas extra al inicio) y ya recibe el UB. Se
verificó **dentro del árbol real** (`scripts/verificar_ipopt.py`, 22
instancias completas):

| Variante | Tiempo vs `completo` |
|---|---|
| `--ipopt-adaptive=100 --ipopt-call-limit=1` | 1.01 (+4/−1) |
| `--ipopt-freq 1000` (10× menos llamadas) | 1.02 (+3/−2) |

Ipopt ocupa el **5.9%** del tiempo total (mediana 5.8%; solo `ship-1` y
`ex8_2_4` superan el 40%). Llamarlo menos no cambia el tiempo. **Se descarta
"aprender cuándo llamar a Ipopt" para el tiempo de cierre**, en línea con
`ml-branching` (Ipopt ~5%, calendario adaptativo 1.00).

### 2. Cota lagrangiana: sin margen

1.01 en tiempo, 1.00 en nodos. Es barata y casi nunca estorba: se deja siempre
activa. No hay nada que aprender.

### 3. Relajación: margen chico y solo en costo por nodo

- **En nodos no hay margen** (1.02): `both` contiene a las otras dos y casi
  siempre da el árbol más chico.
- **En tiempo sí** (1.11–1.17), porque `affine` es más barata por nodo y en
  muchas regiones basta (gana en 81 de 176 nodos).
- Descontando el ruido (~1.02–1.03 al tomar el mínimo de 3 brazos), el margen
  real de un selector **perfecto** por región sobre la mejor relajación fija
  es de **~8–14%**: en el borde del criterio. Un selector aprendido capturaría
  solo una parte.
- **Por instancia**, `affine` fija queda a 1.04 del oráculo: elegir la
  relajación por instancia casi no aporta.

### 4. Hallazgo lateral (no es ML): `affine` sola le gana a `both`

En la búsqueda real, `--relax affine` tarda **0.88×** lo que `--relax both`
(+12/−4 de 22) con **más** nodos: el LP de X-Taylor adicional no se paga en
estas instancias. Nuestra ablación de componentes solo comparó `both` contra
`xtaylor`; falta confirmarlo en las 275 instancias.

## Conclusión

Con las decisiones de componentes disponibles, **el margen para aprender es
pequeño en este benchmark**: Ipopt y la cota lagrangiana no tienen margen en
tiempo de cierre, y la relajación tiene ~8–14% en el mejor caso, solo por
costo por nodo. Junto con los resultados de `ml-branching` sobre la
bisección (GBDT no le gana a LSmear), esto sugiere que en COCONUT las
decisiones heurísticas ya están cerca de su techo; lo que mueve el tiempo son
componentes nuevos (cotas, relajaciones), no elegir mejor entre los
existentes.

## Limitaciones

- La decisión se fija para todo el subárbol, no nodo a nodo; y el subárbol
  reinicia los calendarios internos (Ipopt, backoff de la cota).
- 22 instancias, todas resueltas por `completo` en 0.5–30 s: sin las
  difíciles. 8 nodos por instancia, con las mismas posiciones de muestreo en
  varias (misma semilla).
- No se midió apagar el polytope hull (no hay opción en `ibexopt-ml`).

## Reproducir

    git -C /home/user/wt-ml apply $PWD/parches/ibexopt-ml-box.patch   # y recompilar ibexopt-ml
    python3 scripts/oraculo.py muestrear --jobs 3
    python3 scripts/oraculo.py correr --jobs 3        # ~35 min con 3 procesos
    python3 scripts/verificar_ipopt.py --jobs 3       # ~2 min
    python3 scripts/analizar.py > resultados/resumen.md
