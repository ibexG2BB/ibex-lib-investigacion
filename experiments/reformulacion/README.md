# Piloto: reformulación para reducir ocurrencias repetidas (problema de dependencia)

Styblinski–Tang, f(x) = ½ Σ g(x_i), con g(x) = x⁴ − 16x² + 5x y x ∈ [−5, 5]ⁿ. Configuración completa de `ml-branching`, con el binario corregido y timeout de 120 s.

Formas comparadas:
- **original** (`o*.bch`): x aparece 3 veces en cada término;
- **Horner** (`h6.bch`): x(x(x² − 16) + 5);
- **reformulada** (`r*.bch`): (x² − 8)² − 64 + 5x, que completa el cuadrado.

## Nodos (y tiempo) según n

| n | original | reformulada |
|---|---|---|
| 1 | 2 | 2 |
| 2 | 12 | 8 |
| 3 | 152 | 8 |
| 4 | 1 650 | 10 |
| 5 | 10 508 | 28 |
| 6 | 61 456 (13,3 s) | 48 (0,03 s) |
| 7 | 373 426 (91 s) | 28 (0,03 s) |

## Variantes con n = 6

| Variante | Nodos |
|---|---|
| original | 61 456 |
| `--simpl 3` (simplificación de Ibex) | 60 700 |
| `--sqr-rewrite` | 61 456 |
| Horner | 30 806 |
| reformulada | **48** |
| ibexopt base, original | timeout a 120 s (565 642 nodos) |
| ibexopt base, reformulada | 888 |

## Ejemplo de juguete, evaluación natural por intervalos de g en [−5, 5]

| Forma | Rango de g |
|---|---|
| original | [−425, 650] |
| reformulada | [−89, 250] |
| real | [−78,33, 250] |

En 2D, con f* = −78,33, la caja [0, 5] × [−5, 5] tiene estas cotas inferiores:
- original: ½(−400 − 425) = −412,5;
- reformulada: ½(−64 − 89) = −76,5, que es mayor que f* y por lo tanto **se poda en la primera bisección**.

## Antecedentes

- Agrupación de ocurrencias: Araya, Neveu y Trombettoni, *Computing* 94 (2012).
- Horner revisado para intervalos: Ceberio y Granvilliers (2002).
- Simplificación simbólica: Csendes y Antal, que reportan un 18 % de problemas estándar simplificables.

## Relación con la línea RAA-K / q2 (`JCGeraldo/ibex-lib`, rama `raak-experimentos`)

Revisado el 2026-12-16 en `raak/README.md`, `raak/q2/README.md`, `raak/q2/doc/raak-cambio-de-enfoque.md`, `raak/docs/RESUMEN_IBEX.md` (§6), `REPORTE_IBEX_BASELINE.md` (§13) y la tabla de nivel 1.

**De qué trata esa línea.** Ajustar la aritmética afín en productos y cuadrados de expresiones compuestas, con varias herramientas:
- RAA-K;
- el cuadrado de Chebyshev;
- la multiplicación exacta de Skalna–Hladík;
- las formas de grado 2 `q2`, y en particular `q2sq`, que usa como bloques los cuadrados que ya vienen escritos en la expresión.

**Solapamientos:**
- Tienen pendiente reescribir los objetivos QP (`ex2_1_*`) como residuo + Σ c·sqr(uᵀx). Su conclusión es que la ganancia solo aparece si el modelo llega ya reescrito. Eso es reformulación, restringida a funciones cuadráticas.
- Su evaluación de rangos mide la sobreestimación: ~9,7× en `benchs-unconstrainedoptim` (donde está styblinski-tang), pero solo 1,3–1,6× en easy, medium y hard. Eso indica que la cobertura en COCONUT podría ser baja.
- En QPLIB, reescribir y evaluar con fAF2 no reduce el radio (0 %). La ganancia viene de su aritmética.

**Diferencias con nuestra idea:**
- La nuestra actúa sobre la expresión, no sobre la aritmética.
- Ataca la cancelación entre potencias de la misma variable (x⁴ y x²), es decir, grado mayor que 2.
- Muestra efecto en el B&B con la aritmética estándar de IbexOpt.
- Es complementaria con la de ellos: la reescritura produce cuadrados de expresiones compuestas, y `q2sq` y la multiplicación exacta acotan mejor justamente ese tipo de término.
