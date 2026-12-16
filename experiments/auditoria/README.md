# Auditoría de resolvedores globales no rigurosos (línea 10.2), con IbexOpt como árbitro

## Ejemplo de juguete (2026-12-16)

**T1:** min −x s.t. x² ≤ 10⁻¹², x ∈ [−1, 1]. Óptimo real: f* = −10⁻⁶, en x = 10⁻⁶.

| Resolvedor | Estado declarado | Valor declarado | Punto | Comentario |
|---|---|---|---|---|
| SCIP 10.0 (pyscipopt 6.3.0) | optimal (brecha 0) | −3,16·10⁻⁵ | x = 3,16·10⁻⁵ | x² = 1,0·10⁻⁹, viola la restricción; 31× f* |
| MAiNGO 0.10.3 | GLOBALLY_OPTIMAL | −9,71·10⁻⁴ | x = 9,71·10⁻⁴ | x² = 9,4·10⁻⁷, dentro de la tolerancia 10⁻⁶; 970× f* |
| IbexOpt (ibexopt-ml, también `--rigor`) | complete | [−1,1·10⁻⁶, −1,0·10⁻⁶] | x = 10⁻⁶ | certificado |

**T3:** min x s.t. (x − 1)² ≤ 10⁻¹⁰, con óptimo real 0,99999.
- SCIP: 0,9999668 (optimal).
- MAiNGO: 0,9990014 (GLOBALLY_OPTIMAL).
- IbexOpt: 0,99999.

**Lectura.** Las discrepancias se explican por la tolerancia de factibilidad absoluta por omisión (10⁻⁶). Es un comportamiento documentado, pero ambos resolvedores declaran "óptimo global" con un valor 31× y 970× lejos del real. La pregunta de la auditoría es con qué frecuencia y con qué magnitud ocurre esto, más los errores que la tolerancia no explica, en benchmarks reales.

Scripts: `juguete/toy.py` (SCIP), `juguete/mg_t.py` (MAiNGO) y `juguete/t*.bch` (IbexOpt). El entorno Python con `pyscipopt` y `maingopy` se instala desde PyPI.
