# Propuesta F4: V1 frente a V2 frente a V2-N (borrador para revisión; NO ejecutado, NO congelado)

Estado del documento:
- Borrador. **No** es un prerregistro: no tiene hash ni está congelado.
- No hay nada implementado ni corrido.
- Si el equipo lo aprueba, se congelará como `PREREG_F4.md` en una rama nueva, antes de implementar.
- Motivación: el diagnóstico `README.md` de esta carpeta, que es posterior a los datos de F3. Por eso las
  instancias de F3 solo sirven para desarrollo y diagnóstico (§8).

Protocolo común, sin cambios:
- IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL;
- `DefaultOptimizerConfig`, precisión absoluta 1e-7 y relativa 1e-3;
- semillas 1, 2 y 3; 300 s (A) y 60 s (B);
- C1 apagado;
- mismo binario para todos los brazos;
- mediciones secuenciales, de a una, en pares o tríos alternados.

## 1. Brazos

| Brazo | Configuración |
|---|---|
| V1 | LSmear original (por defecto) |
| V2 | F3: `set_canonical_v2(true)` |
| V2-N | V2 + opción nueva (nombre tentativo `set_v2_noise_floor(true)`), desactivada por defecto. Exige V2 |

Opcional, solo descriptivo y si el equipo lo pide: V2-Guard (V2 → V1 → SSR). Suma 27 corridas, unos 7 min. No se
recomienda (README §3). Los registros predicen que coincide con V2-N salvo en una pequeña fracción de las
decisiones de respaldo de bearing.

### Condiciones exactas de activación de V2-N

La segunda pasada se ejecuta solo si se cumplen **todas** estas condiciones:
1. la opción está activa;
2. la caja está acotada (si no, se usa SSR, como hoy, en `ibex_LSmear.cpp:127-130`);
3. el LP es `Optimal`, con al menos 2 multiplicadores no nulos y costos reducidos leídos (si no, LP_FAIL y SSR,
   como hoy);
4. la selección original sobre los puntajes V2 devuelve `lvar = −1`. Esto ocurre con `k = 0`, o con `k = 1` y la
   única candidata y (`ibex_LSmear.cpp:185,195`).

Segunda pasada, sobre las mismas variables elegibles (`:171`) y los mismos puntajes V2:
- **Aceptación de una x**: `V2_j > ε_j`, con `ε_j = (m+3+R)·u·w_j·S_j`, donde:
  - `S_j = |π_row_j| + |r_j| + Σ_i |dual_i|·mag(J_ij)`;
  - `u = 2⁻⁵³`;
  - `m` = número de restricciones del sistema extendido;
  - `R` = filas del LP.
- **Aceptación de y**: igual que hoy (`LP min > y.lb`) y además `V2_y > ε_y`.
- **Regla**: argmax. Se mantiene `k==1 && y → −1`. Si el resultado es −1, se usa SSR.

Otras condiciones:
- No hay LP adicional, no se tocan los contractores y ε solo se calcula en la segunda pasada.
- La constante de ε sale del análisis de error de redondeo y **no se cambia** después de ver datos.
- Contadores pasivos: activaciones, rescates (hubo ganador) y rescates que eligen y.
- Propiedad por construcción: si la primera pasada tiene ganador, V2-N = V2.

## 2. Hipótesis

F4-1, diagnóstico sobre las instancias de F3:
- **H1, identidad**:
  - con todo apagado, se reproduce el original;
  - con V2 activo y V2-N apagado, se reproduce V2 de F3.
- **H2, preservación** (predicha por los registros, G1): en las 8 instancias donde V2 nunca cayó al respaldo
  (ex2_1_7/8/9, himmel16, ex8_5_1bis, ex6_2_12, ex7_2_3, sambal), V2-N produce el mismo árbol que V2 en las 3
  semillas. En sambal, por el corte de 60 s: el mismo prefijo de decisiones.
- **H3, mecanismo en bearing**, en las 3 semillas:
  - la fracción de bisecciones por "SSR sin lvar" baja del ~62 % de V2 a ≤ 15 % (V1: ~9 %);
  - la segunda pasada encuentra ganador en ≥ 95 % de sus activaciones;
  - elige y en ≥ 85 % de ellas (predicción de los registros: ~94 %).
- **H4, resultado en bearing**: `r_s(V2-N/V1) < r_s(V2/V1)` en las 3 semillas.

F4-2, evaluación independiente, con prerregistro propio:
- **H5**: V2-N reduce celdas frente a V1 en instancias nuevas, sin regresiones graves.

Como V2-N = V2 donde V2 decide, F4-2 es también la evaluación independiente de V2 que F3 no tuvo.

## 3. Métricas

- **Por corrida**:
  - estado, celdas y tiempo de CPU;
  - LB, UB, brecha y brecha relativa;
  - punto loup;
  - número de resueltas.
- **Mecanismo**, en las corridas de verificación con registros:
  - fracciones de camino: LP, LP_FAIL, SSR sin lvar;
  - activaciones, rescates y fracción de y en los rescates;
  - fracción de bisecciones sobre y por profundidad;
  - profundidad media y máxima;
  - bisecciones por variable (equilibrio);
  - tiempo por celda.
- **Razones**: `r_s = celdas_A/celdas_B` si ambas terminan; `R` = media geométrica sobre las semillas; ganar
  `< 0,95`, perder `> 1,05`; GM sobre instancias, como en F3.

## 4. Criterios

F4-1, para decidir si se pasa a F4-2:
- **CONTINUAR** si:
  - se cumplen H1, H2 y H3 (una excepción a H2 solo se acepta si las pruebas de consistencia de §7 la explican);
  - en bearing, `GM_s r_s(V2-N/V1) ≤ 1,5` y ninguna semilla `> 2,0`;
  - no hay TIME_OUT nuevo frente a V1;
  - `GM_cells(L)` ≤ 1,05.

  Como V2-N = V2 en las otras instancias, los C1, C2 y C5 de F3 se conservan mecánicamente, y C3/C4 se reducen a
  bearing ≤ 1,5. El umbral 1,5 es el de C4 de F3, no uno elegido para esta propuesta.
- **CERRAR V2-N** si:
  - bearing queda en `GM r(V2-N/V1) ≥ 2,5` (el respaldo no explica la regresión);
  - o falla H1;
  - o falla H2 sin explicación.
- **INCONCLUSO** en otro caso: decide el equipo, sin ajustar nada.

F4-2, a fijar en su propio prerregistro. Propuesta:
- **Primario**: `GM_cells(V2-N/V1)` sobre las instancias que ambas variantes resuelven en las 3 semillas. Debe ser
  ≤ 0,95, y el extremo superior del intervalo bootstrap al 95 % (remuestreo por instancia) debe ser < 1.
- **Secundarios**:
  - `GM_time` ≤ 1,00;
  - no más del 10 % de las instancias con más de 1,5× de celdas en las 3 semillas;
  - no menos instancias resueltas.
- V2-N frente a V2 solo se reporta.

## 5. Presupuesto (fijo; no se amplía)

- **F4-0**, implementación y verificación sin cronometrar, en paralelo:
  - 57 corridas de identidad (A);
  - 27 corridas con registros de V2-N;
  - 27 corridas con V2-N apagado, contra los registros de F3.
- **F4-1**, cronometrado y secuencial: 3 brazos × 9 instancias × 3 semillas = **81 corridas**.
  - Cota de peor caso: 3 × (7·3·300 + 2·3·60) s = 19 980 s, unas 5,6 h.
  - Estimación: unos 20 min (F3 hizo 54 corridas en 13 min).
  - No hay corridas extra. Una corrida CRASH se repite una sola vez.
- **F4-2**, solo con autorización aparte: unas 20 instancias × 3 semillas × 3 brazos, unas 180 corridas.
  - Cota de peor caso: unas 15 h.
  - Estimación: 1–2 h, porque son instancias fáciles (§8).

## 6. TIME_OUT

Igual que F3:
- un TIME_OUT cuenta como no resuelta;
- `r_s` solo se calcula si ambas terminan;
- un TIME_OUT nuevo frente a V1 cuenta como pérdida;
- en D, si ambas agotan el tiempo, se comparan LB, UB, brecha y celdas al límite.

## 7. Pruebas de identidad y de consistencia de los puntajes (F4-0, antes de medir)

- **I1**: con todas las opciones apagadas, 57/57 iguales a la base A.
- **I2**: con V2 activo y V2-N apagado, los 27 registros (E1 y duales) son idénticos byte a byte a los de la
  verificación de F3.
- **I3**: V2-N frente a V2 con registros. El prefijo es idéntico hasta la primera activación de la segunda pasada.
  En las 8 instancias de H2, los registros son idénticos completos.
- **I4**, activo frente a pasivo: el registro dual se amplía, de forma pasiva, con `ε_j` y con la selección de la
  segunda pasada. La elección activa debe coincidir con la pasiva en el 100 % de las activaciones, y el puntaje
  de la primera pasada debe ser bit a bit igual al V2 de F3.
- **C1, consistencia del umbral**: toda x solo lineal (columna `lin`) debe tener V2 ≤ ε en el 100 % de las filas
  registradas. Una violación invalida ε: se detiene F4 y se reporta, sin corregir sobre la marcha.
- **C2**: `lsm_v2_rc_fail` = 0.

## 8. Separación entre desarrollo y evaluación

1. **F4-1 es desarrollo y diagnóstico**: usa las 9 instancias de F3, que motivaron V2-N. Sus resultados no se
   juntan con los de F4-2.
2. **Congelamiento**: tras F4-1 se congelan el código (sha del diff) y el binario (sha). Después no cambia ni V2-N
   ni ε.
3. **Instancias de F4-2, elegidas solo con información de V1**. Se parte del cribado base de 147 instancias
   (`../../lsmear_f2/results/screen_base_f2_s1_t30.tsv`: V1, semilla 1, 30 s) y se aplica esta regla:
   - fuera de A ∪ B (24 instancias);
   - SUCCESS con ≥ 50 celdas;
   - LSmear usa el LP en ≥ 50 % de sus decisiones.

   Quedan hoy 21 instancias. De ellas se excluyen las reformulaciones de instancias de A ∪ B o de otra candidata
   (por ejemplo `ex7_2_3bis` y `ex8_5_3-1`), y se admiten como máximo 3 por familia. La lista se congela en el
   prerregistro antes de correr V2 o V2-N sobre ellas. Ninguna se ha corrido nunca con V2.
4. **Advertencia de potencia**: esas instancias son fáciles (19 de 21 terminan en menos de 1 s con V1), así que la
   potencia para el tiempo es baja. Como estrato aparte, preespecificado, pueden sumarse las 6 que agotan los 30 s
   y no están en A ∪ B (chem-1, chembis, ex6_1_3, ex8_4_5-1, ex8_4_5bis, polygon25) con el protocolo de 300 s.
5. **Sin análisis por subgrupos fuera de los preespecificados.** Se reportan todas las instancias.

## 9. Riesgos a vigilar (métricas de §3; no son criterios de ajuste)

- **Exceso de bisecciones de y**: con V2-N, una vez aceptada una x, y gana casi siempre en cajas pequeñas (O(w)
  frente a O(w²)). Se vigila la fracción de y por profundidad y la profundidad máxima.
- **Equilibrio**: V2 favorece mucho a las variables anchas (∝ w²) y nunca elige por LP a una x solo lineal. Se
  vigilan las bisecciones por variable y el ancho máximo en las hojas, sobre todo en problemas con igualdades.
- **Numérico**:
  - C1 (umbral de ruido);
  - residuo de estacionariedad (`res_std` del registro dual);
  - degeneración del dual, que ninguna variante resuelve.
- **Terminación**: sin cambios, porque solo se eligen variables elegibles y el respaldo SSR se mantiene.

## 10. Fuera de alcance

- F2c y F2d;
- combinaciones con C1;
- V3;
- ajustar ε o cualquier otro parámetro con datos de F4-1;
- cambiar los resultados o los criterios de F3.
