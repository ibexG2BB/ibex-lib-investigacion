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
