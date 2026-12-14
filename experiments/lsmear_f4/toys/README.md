# Toys de F4 (prueba T de PREREG_F4.md §4): cálculo a mano frente al programa

Programa: `../f4_toy.cpp`. Salida completa: `../results/toys_output.txt`.

```bash
f4_toy toys/t_small.bch 0.3399995 0.3400005 data/toys/T1
```

```bash
f4_toy toys/t_small.bch 0.35 0.36 data/toys/T2
```

```bash
f4_toy toys/t_big.bch 0.3399995 0.3400005 data/toys/T3
```

## El problema

    minimizar  x1² + 0,3·x2
    sujeto a   x1 ≥ 0,5,   0,7·x2 ≥ 0,21

- x1 es **no lineal**: aparece al cuadrado en el objetivo.
- x2 es **lineal en todas partes**: su columna del jacobiano es constante.
- Sistema extendido: `n = 3` (x1, x2, y) y `m = 3` filas de restricción (objetivo, c1, c2), con el objetivo primero.

Cajas:
- `t_small.bch`: x1 ∈ 0,5 ± 5·10⁻⁷ y x2 ∈ 0,3 ± 5·10⁻⁷, así que `w ≈ 10⁻⁶`. Imita las cajas profundas de bearing.
- `t_big.bch`: x1 ∈ [0,4; 0,6] y x2 ∈ [0,2; 0,4], así que `w = 0,2`.

El punto medio coincide con el óptimo, en las dos cajas.

## El LP de LSmear (igual en las dos cajas)

La linealización en el punto medio (0,5; 0,3) da `∇f = (1; 0,3)` y `f(mid) = 0,34`:

    fila 3 (objetivo):  x1 + 0,3·x2 − y ≤ 0,25
    fila 4 (c1):        −x1 ≤ −0,5
    fila 5 (c2):        −0,7·x2 ≤ −0,21

- Filas 0-2: las cotas. La de y es ±10¹⁰.
- `R = 6`.
- Óptimo: `x1 = 0,5`, `x2 = 0,3` y `y* = 0,34`, un vértice no degenerado interior a las cotas.

Duales, con la convención de SoPlex y `c = Aᵀπ + r`:
- `π_obj = −1`, por la columna de y: `1 = (−1)·(−1)`;
- `π_c1 = −1`, por la columna de x1: `0 = 1·(−1) + (−1)·(−1)`;
- `π_c2 = −3/7 ≈ −0,428571`, por la columna de x2: `0 = 0,3·(−1) + (−0,7)·(−3/7)`;
- las cotas están inactivas, así que `π_fila = 0` y `r = 0`.

El programa imprime exactamente estos valores: `pi = (0, 0, 0, −1, −1, −0,4285714285714286)` y `r = 0`.

## Puntajes V2, S y ε (a mano)

El jacobiano sobre la caja tiene `J_obj,x1 = 2·x1 = [1 − w1, 1 + w1]`; el resto de las entradas son constantes.

| var | V2 = w·mag(π_fila + r + Σ π J) | S = \|c\| + \|π_fila\| + \|r\| + Σ\|π_r\|·mag(J) | ε = 22·u·w·S |
|---|---|---|---|
| x1 | `w1·mag(−[1−w1, 1+w1] + 1) = w1²` | `(1 + w1) + 1 ≈ 2` | `22u·w1·2` |
| x2 | `w2·\|−0,3 + 0,3\| = 0` en aritmética exacta; solo redondeo al calcular | `0,3 + (3/7)·0,7 = 0,6` | `22u·w2·0,6` |
| y | `w_y·\|(−1)·(−1)\| = w_y` | `\|c_y\| + 1 = 2` | `22u·w_y·2` |

La constante es `2m + R + 10 = 6 + 6 + 10 = 22`, con `u = 2⁻⁵³`, así que `22u = 2,4425·10⁻¹⁵`.

## Casos y resultado esperado frente al obtenido

| | Caja | A mano | Programa |
|---|---|---|---|
| **T1** | `t_small`, `y ∈ [0,3399995; 0,3400005]` (`w_y = 10⁻⁶`, `y.lb < y* = 0,34`: y admisible) | x1: `V2 = 10⁻¹²`, `ε = 4,9·10⁻²¹`. x2: `V2 ≈ 0`, `ε = 1,5·10⁻²¹`. y: `V2 = 10⁻⁶`. **V2**: solo y supera 10⁻¹⁰ (k=1, y), así que −1 y SSR. **V2-N** (caso b): candidatas x1 y y (k=2); argmax y, rescate con **y** | V1 y V2: SSR (camino 4), elige x1. **V2-N: y, camino 8**, `act=1 win=1 y=1`. x1: `V2 = 1,00001·10⁻¹²`, `ε = 4,885·10⁻²¹`. x2: `V2 = 5,55·10⁻²³`, `ε = 1,4655·10⁻²¹` (`V2/ε = 0,038`) |
| **T2** | `t_small`, `y ∈ [0,35; 0,36]` (`y.lb > y*`: y no admisible) | **V2**: ninguna candidata (k=0), SSR. **V2-N** (caso a): solo x1 supera su ε; x2 no (`V2 ≈ 0 < ε`); y no es admisible. k=1 con x1, rescate con **x1** | V2: SSR. **V2-N: x1, camino 8**, `act=1 win=1 y=0`. Pasivo: `act_case=1`, `n2_k=1`, `n2_win=0` (x1), `n_x_linr_above=0` |
| **T3** | `t_big`, `y ∈ [0,3399995; 0,3400005]` | `V2_x1 = 0,2·0,2 = 0,04`, `V2_y = 10⁻⁶`. **V2** tiene ganador (x1, k=2), así que **V2-N no se activa** | V1, V2 y V2-N: x1, camino 1, `act=0` |

En los tres casos, la fila pasiva `.v2n.csv` cumple `pred = lvar_fin`: la decisión activa coincide con el cálculo
pasivo independiente.

## Qué muestran (y qué no)

- **T1** reproduce el mecanismo de bearing:
  - y es la única candidata de V2, porque su puntaje es O(w);
  - el de x1 es O(w²) y queda bajo 10⁻¹⁰;
  - V2 cae a SSR;
  - V2-N acepta x1 porque `10⁻¹² ≫ ε ≈ 5·10⁻²¹`, y así y deja de estar sola.
- **T2**: con y no admisible, V2-N elige la x no lineal.
  - La x lineal tiene un puntaje que es puro redondeo (`5,55·10⁻²³`), y queda en 0,038·ε.
  - La cota demostrada (E1) de nuestro redondeo es `2(m+4)u·w·S = 9,3·10⁻²²`, también menor que ε.
  - `ρ/(u·S) = 0,83` para x2, menor que `R + 2 = 8`.
- **T3**: en cajas grandes el puntaje de x es O(w²), pero supera holgadamente 10⁻¹⁰, y V2-N no cambia nada.
- **Lo que no muestran**: que V2-N mejore la búsqueda. Eso solo lo puede decir F4-1.
