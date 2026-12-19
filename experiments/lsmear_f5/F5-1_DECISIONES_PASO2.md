# F5-1, paso 2: decisiones aceptadas y procedimiento, registrados antes de las sondas principales

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`, sobre `5af4dac` (paso 1: programa, piloto y enmienda F5-1-A).
- **Estado**: escrito y publicado **antes** de ejecutar las sondas principales. Todavía no existe ningún resultado de
  sonda de la muestra principal.
- **Este documento no cambia ninguna regla de `PREREG_F5-1.md`.** En particular, no cambian:
  - la muestra, las semillas y las cuotas;
  - las métricas, el SESOI y la inferencia;
  - las categorías, la tabla global y la atribución;
  - las reglas de pérdida.

---

## 1. Decisiones de implementación aceptadas por el usuario (mensaje del 2026-12-19)

El paso 1 dejó cuatro puntos que el prerregistro no fija (`F5-1_PILOTO.md` §6). El usuario los aceptó tal como están
implementados en el binario `5b2a141b…` y en el analizador `46197ab0…`:

| # | Decisión aceptada | Métrica afectada |
|---|---|---|
| B1 | En el nivel 2, las dos hijas iniciales se contraen una tras otra en la misma copia: primero la izquierda, luego la derecha. Es lo que hace la búsqueda | P-B |
| B2 | La contracción del nivel 2 incluye el evento CHANGE y la prueba de caja ε de `contract_and_bound`. No incluye la UB ni el buscador de UB | P-B |
| B3 | Las celdas terminales del nivel 2 (cajas ε o `NoBisectable`) cuentan en el min LB, y un subárbol con alguna de ellas no se considera cerrado | P-B |
| B4 | −log Vrem = +∞ (ambas hijas eliminadas) queda como NaN. La pareja (caja, repetición) se omite en la Δ de esa métrica secundaria y se cuenta. Lo mismo en el nivel 2 con el subárbol cerrado | Secundaria |

Las concreciones A1-A10 del mismo §6 no afectan las métricas y se mantienen.

---

## 2. Autorización

El usuario autoriza el paso 2 completo (prereg §13.3):
- las sondas principales sobre la muestra congelada;
- las comprobaciones de integridad;
- el análisis con el analizador prerregistrado;
- el informe `F5-1_INFORME.md`.

Se usan 4 procesos. **F5-1 no compara tiempos ni rendimiento global de IBEX.**

---

## 3. Análisis descriptivo adicional E-B4 (exploratorio, pedido por el usuario)

**Motivo.** B4 omite justo las comparaciones en las que una elección elimina todo el volumen. Este análisis las
informa por separado.

**Reglas fijas:**
- **No cambia las métricas principales, la Δ de −log Vrem ni el veredicto oficial.**
- Se ejecuta después del análisis principal, sobre los mismos datos.
- Usa un script aparte, `f51_b4_descr.py`. Ese script importa las funciones de `f51_analyze.py` sin modificarlas, y
  el analizador congelado no se toca.
- Se etiqueta como **exploratorio** (prereg §10 y §13.4).

**Definición** (fijada ahora, antes de ver ningún dato de la muestra principal):

1. **Unidad de comparación**: la pareja (caja, repetición), con las mismas repeticiones y semillas que la métrica.
   - **Nivel 1**: repeticiones 0-7. "Elimina todo el volumen" = ambas hijas eliminadas (PRUNED_YMAX o CTC_EMPTY).
   - **Nivel 2**: repeticiones 0-3. "Elimina todo el volumen" = el subárbol se cierra en ≤ 16 bisecciones.
2. **Categorías** de cada pareja:
   - solo e1 (V1) elimina todo el volumen;
   - solo e2 (V2, o SSR en el estrato N) lo elimina;
   - ambas lo eliminan;
   - ninguna lo elimina.
3. **Conjuntos**:
   - conjunto principal (estrato X, 𝓘, con UB y G > 0);
   - además, estrato Y, estrato N y cajas sin UB, como descripción.
   - Se aplican las mismas exclusiones que en el análisis principal.
4. **Se informa:**
   - conteos y proporciones de las cuatro categorías sobre las parejas;
   - número de cajas con al menos una pareja de cada categoría;
   - proporciones con igual peso por instancia (misma jerarquía que θ: semilla, árbol, instancia);
   - proporciones por árbol (V1 o V2);
   - por instancia: conteos de "solo e1" y "solo e2", y en cuántas instancias "solo e1" > "solo e2", "<" o "=".
5. **Límites**:
   - No hay prueba, intervalo ni categoría de veredicto.
   - Las parejas de una misma caja y las cajas de una misma instancia no son independientes.
6. **Script**: `f51_b4_descr.py`, sha256 `47ae2370257949fcc0a136f86402673cdf8a62cde97b7297d75749cd46a5f7dc`.
   - Escrito antes de las sondas principales.
   - Probado solo sobre el piloto con etiquetas permutadas.
   - Las cajas con e1 = e2, que no se sondean, quedan fuera.

---

## 4. Procedimiento y reglas de detención

**Código y binario** (verificados el 2026-12-19, antes de empezar):

| Objeto | sha256 | Estado |
|---|---|---|
| Binario | `5b2a141b…6567e5e` | El mismo del piloto definitivo y de I2 |
| `f51_run.cpp` | `311997c0…` | Sin cambios |
| `f51_analyze.py` | `46197ab0…` | Sin cambios |
| `libibex.a` | `b4f65dd6…` | Sin cambios |

- Diffs de la biblioteca: `c75a78c0…` y `db9eebe1…`, sin cambios.
- `HASHES_F5-1.txt`, `HASHES_F5-1-A.txt` y `plan_hashes.txt` (13/13): OK.
- Ramas: `exp/lsmear-f4` = `6005f31`, `variables` = `master` = `6d13d4b`, sin cambios.

**Cambio en `f51_checks.py`** (script de comprobación, no congelado por el §0). Son dos cambios aditivos:
- **I6** se salta si no hay corridas sin sondas. I6 es una prueba del piloto (§12) y no se repite en la muestra
  principal.
- **`exclusions.csv`** se escribe para `f51_analyze.py --exclusions`. Contiene:
  - las cajas de las corridas que fallan I1;
  - las cajas que fallan I5, en línea o fuera de línea;
  - las cajas con fallo I8.
- **Regresión**: sobre los datos del piloto, `checks.txt` es idéntico al publicado y `exclusions.csv` queda vacío.
- **Prueba**: con un registro E1 alterado a propósito en una copia del piloto:
  - I1 falla en esa corrida;
  - sus 10 cajas se excluyen;
  - el analizador aplica la regla de pérdida y se detiene.
- Nuevo hash: `87dd7c39fe0ed53fd09b0d4c89a0d799a1039553542747a241dd6350c57bd583`.

**Órdenes**, desde `experiments/`:

```
python3 -I lsmear_f5/f51_drive.py prepare lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_plan/run_stops.csv lsmear_f5/data/f51_main
python3 -I lsmear_f5/f51_drive.py run <bin>/f51_run lsmear_f5/data/f51_main --jobs 4
python3 -I lsmear_f5/f51_checks.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main
python3 -I lsmear_f5/f51_analyze.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main --exclusions lsmear_f5/results/f51_main/exclusions.csv
python3 -I lsmear_f5/f51_b4_descr.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main --exclusions lsmear_f5/results/f51_main/exclusions.csv
```

Los valores del analizador son los del prerregistro: B = 10 000, `--min-x 20` y `--min-inst 15`.

**Reglas aplicadas tal como están en el §12:**

| Prueba | Consecuencia |
|---|---|
| I1 | Si falla, se excluye la corrida entera |
| I2 | Ya se ejecutó en el paso 1 con el mismo binario: 41/41 |
| I3 | Si la hija izquierda falla en > 1 % de las cajas, **se detiene** |
| I4 | Cualquier diferencia **detiene**: CRN no sería válido |
| I5 | Se excluye la caja |
| I7 | Si falla, el estrato N no se informa |
| I8 | Se excluye la caja |

- **Pérdidas**: se detiene antes de analizar si se pierde:
  - más del 10 % de las 1329 cajas principales;
  - alguna (instancia, árbol) de 𝓘 entera;
  - o si quedan menos de 15 instancias.
- Las cajas excluidas **no se reemplazan**.
- **Ante un problema técnico no previsto**: se detiene, se conservan los datos y se consulta antes de cambiar el
  protocolo.

**Datos:**
- `data/f51_main/` y su respaldo en `export/`, fuera de git.
- En git solo van los resultados resumidos (`results/f51_main/`), los scripts y los informes.
