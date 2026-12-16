# Piloto: auditoría de resolvedores globales sobre redes neuronales embebidas

Línea 10.2 (auditoría con un árbitro riguroso) aplicada a la 10.7 (optimización con
modelos aprendidos). Pregunta: cuando SCIP y MAiNGO declaran "óptimo global" en un
problema que contiene una red `tanh`, ¿es correcto?, ¿el error crece con la profundidad
y los pesos?, ¿depende de la formulación?

## Diseño

* **Redes** (`scripts/generar.py`, 40 redes, 2 entradas, x ∈ [−1,1]²):
  * `rand`: 4 neuronas por capa, L = 1..4 capas, ganancia de pesos s ∈ {0,5; 1; 2; 4}, 2 semillas.
  * `styb`, `trid`: MLP entrenado como sustituto de styblinski/trid (8 neuronas, L = 1..4), igual que P1.
* **Problemas:** `min` = minimizar NN(x); `ctr` = minimizar x₁+x₂ s.a. NN(x) ≤ q (q = cuantil 20 %).
  80 instancias.
* **Resolvedores** (`scripts/resolver.py`, 30 s): SCIP 10.0 y MAiNGO 0.10.3, cada uno en
  * espacio reducido (`red`: la red como una expresión) y
  * espacio completo (`full`: una variable por neurona y una igualdad z = tanh(a), como OMLT).
  Tolerancias de factibilidad por defecto (10⁻⁶); brechas de optimalidad 10⁻⁹.
  SCIP no tiene `tanh` nativa: se escribe 1 − 2/(exp(2a)+1).
* **Árbitro:** IbexOpt (`--relax both`, precisión 10⁻⁸, espacio reducido; `--loup ipoptxn` en `ctr`).
  Su cota inferior se verificó con una grilla de 2001×2001 evaluada en float64
  (`scripts/verificar_arbitro.py`) y con un segundo IbexOpt solo con X-Taylor.
* **Métricas** (`scripts/analizar.py`): `bajo` = cota certificada − óptimo declarado
  (> 0: declara algo imposible); `viol` = NN(x_rep) − q, violación real de la restricción
  en el punto reportado.

## Resultados

### 1. El árbitro tenía un error: la relajación afín de `tanh` no era rigurosa

En `rand_L1_s1_r2_ctr` IbexOpt declaró cota inferior −1,233603, pero x = (−1; −0,23687)
es factible (margen 1,5·10⁻⁴, verificado con 50 dígitos) y vale −1,23687. Con
`--relax xtaylor` IbexOpt da −1,236995, igual que SCIP y MAiNGO.

Causa (`src/affine/arithmetic/ibex_AffineMain.h`, `Atanh`): para acotar el error de la
aproximación lineal se busca el punto interior con tanh′(u) = α, pero el código resuelve
`cosh(u) = −2/α − 1` (siempre < −1 → `acosh` vacío) en vez de `cosh(u) = 1/√α`.
El error se mide solo en los extremos y se subestima en intervalos asimétricos
(en [−2, 1]: declara 0,246, el real es 0,268). Parche: `afin-tanh.patch`.

| IbexOpt | completas | nodos (media geom. de 1+n) | t mediano | cota > mejor solución conocida |
|---|---|---|---|---|
| `both` con el error | 80/80 | 17,8 | 0,0075 s | 1 |
| `xtaylor` | 80/80 | 28,4 | 0,0112 s | 0 |
| `both` corregido | 80/80 | 15,2 | 0,0072 s | 0 |

Con el parche: 0/80 inconsistencias contra la grilla. Todo lo que sigue usa el árbitro corregido.

**Consecuencia para P1:** P1 usó la relajación afín en las 44 redes. Hay que repetir
sus corridas con el parche: pueden haberse podado cajas que no se debían.

### 2. Los resolvedores declaran "óptimo global" con errores mucho mayores que su tolerancia

| resolvedor | declara óptimo | bajo > 10⁻⁶ | máx bajo | viol > 10⁻⁶ | máx viol | t mediano |
|---|---|---|---|---|---|---|
| SCIP reducido | 63/80 | 12 | 6,4·10⁻³ | 0 | 1,0·10⁻⁶ | 0,38 s |
| SCIP completo | 74/80 | 37 | 3,0·10⁻³ | 16 | 6,0·10⁻⁵ | 0,40 s |
| MAiNGO reducido | 79/80 | 20 | 6,2·10⁻³ | 11 | 2,0·10⁻⁶ | 0,02 s |
| MAiNGO completo | 33/80 | 19 | 1,2·10⁻² | 29 | 1,2·10⁻⁴ | 30 s (límite) |

(Las columnas `bajo` y `viol` cuentan solo las corridas que declaran óptimo global; los máximos incluyen todas.)

Aparecen **dos mecanismos distintos**:

* **Condicionamiento (ambas formulaciones).** El punto viola la restricción solo
  10⁻⁶ (dentro de la tolerancia), pero la restricción es casi plana y el objetivo mejora
  mucho más. Peor caso: `rand_L4_s4_r2_ctr`, SCIP y MAiNGO declaran −1,46257 cuando el
  óptimo certificado es −1,45621: un error de 6,4·10⁻³, unas 6 000 veces la tolerancia.
  Es el mismo fenómeno que el ejemplo de juguete x² ≤ 10⁻¹², ahora dentro de una red.
* **Amplificación por capas (solo espacio completo).** En espacio reducido la violación
  real de la restricción nunca pasa de ~10⁻⁶. En espacio completo cada igualdad
  z = tanh(a) puede violarse 10⁻⁶ y los errores se propagan: la restricción de la red
  queda violada hasta 6·10⁻⁵ en corridas que declaran óptimo (SCIP), 60× la tolerancia; MAiNGO llega a 1,2·10⁻⁴, pero en corridas que no terminaron.
  * En las redes **entrenadas** pasa siempre: 7/7 corridas `ctr` de SCIP completo violan
    > 10⁻⁶ (mediana 2·10⁻⁵), y 5/5 corridas `min` declaran un mínimo 0,8–2,7·10⁻⁵ por debajo del
    certificado. En espacio reducido ninguna pasa de 2·10⁻⁶.
  * La violación crece con la cota de amplificación Σ_k Π‖W‖ (Spearman ρ = +0,54,
    p < 0,001 en SCIP completo; ρ = +0,28 y +0,19, no significativos, en reducido).
  * La cota teórica es muy holgada: llega a 2 281 en `styb_L3`, mientras el factor observado es ~60.

### 3. Velocidad (la pregunta original de la 10.7)

En estas redes chicas IbexOpt (afín corregida) resuelve todo a 10⁻⁸ con mediana 0,007 s
(máx. 0,35 s), frente a 0,02 s de MAiNGO reducido y 0,38 s de SCIP reducido
(17/80 sin terminar en 30 s; desventaja por no tener `tanh` nativa). MAiNGO en espacio
completo no termina en 47/80. Confirma, a escala chica, que el espacio reducido es lo que conviene.

## Lectura

* **Corrección:** hay errores reales y medibles. El caso más fuerte es el de espacio
  completo, la formulación estándar en OMLT, donde la red declarada "segura" (NN ≤ q) en
  realidad se viola hasta 60× más de lo que el resolvedor promete. La magnitud es moderada.
* **El árbitro también se audita:** el único error grave de "rigor" encontrado fue de
  IbexOpt. Sin la verificación cruzada (grilla, X-Taylor) habríamos culpado a SCIP y
  MAiNGO de un error que no tenían. Hace falta un protocolo de verificación del propio árbitro.
* **Limitaciones:** 2 entradas y redes de ≤ 32 neuronas; pesos aleatorios o sustitutos
  de funciones de prueba; un solo límite de tiempo; tolerancias por defecto.

## Siguiente

1. Repetir P1 con el parche y ver si cambian los nodos o las cotas.
2. Escalar: 4–8 entradas, 8–32 neuronas, un sustituto realista (proceso químico).
3. Separar condicionamiento de amplificación con sensibilidad (‖∇NN‖ en la frontera).
4. Reportar el error de `Atanh` a los mantenedores (decisión del grupo).

## Reproducir

```bash
python3 scripts/generar.py                       # necesita scikit-learn
PY=<venv con pyscipopt y maingopy>/bin/python IBEX=<ibexopt-ml con afin-tanh.patch> \
  python3 scripts/correr.py --tlim 30 --jobs 4   # resultados/corridas.jsonl
python3 scripts/verificar_arbitro.py             # resultados/arbitro.csv
python3 scripts/analizar.py                      # resultados/auditoria.csv, resumen.txt
```

`resultados/ibex_both_bug.jsonl` guarda el árbitro con el error y `ibex_xtaylor.jsonl` la
verificación con X-Taylor.
