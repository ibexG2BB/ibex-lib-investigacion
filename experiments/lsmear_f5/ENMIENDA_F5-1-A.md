# Enmienda F5-1-A: hashes y pruebas de identidad del piloto (antes de las sondas principales)

- **Fecha**: 2026-12-17. Rama `exp/lsmear-f5`, sobre `5b05025` (prerregistro, diseño y plan congelados).
- **Contenido**, según `PREREG_F5-1.md` §0:
  - los hashes de `f51_run.cpp`, del binario y de `f51_analyze.py`;
  - el resultado de las pruebas de identidad del piloto (§12).
- **Esta enmienda no cambia ninguna regla del prerregistro.** Siguen intactos:
  - la muestra, las semillas y las cuotas;
  - las métricas y el SESOI;
  - la inferencia y las categorías;
  - la tabla global, la atribución y las reglas de pérdida.
- **Sin imposibilidades técnicas.** No se encontró ninguna.
- **Puntos que el prerregistro no fija.** La implementación tuvo que concretarlos.
  - Están en `F5-1_PILOTO.md` §6, con su justificación.
  - **Quedan pendientes de confirmación por el usuario** antes de las sondas principales.
  - Ninguno se decidió mirando resultados con las etiquetas reales: no se calcularon.

---

## 1. Hashes (sha256)

### 1.1 Exigidos por el §0

| Objeto | sha256 |
|---|---|
| `f51_run.cpp` | `311997c0763ec562b23b9c738623d13d70163fc9207bcce14f58da10f1ac1ae5` |
| Binario `f51_run` | `5b2a141b770ddbb9143cd1725e5131cad392d1def12077cfda5526c256567e5e` |
| `f51_analyze.py` | `46197ab0eb0c9f2df936d0b0294135b874de13618373149b05d98ad0f7a54e08` |

**Construcción del binario:**
- Orden: `make IBEX_F5=<prefijo> OUT=<dir> f51_run` (`Makefile` de esta carpeta).
- Compilador: g++ 13.3.0, con `-O3 -DNDEBUG -std=c++11`.
- Biblioteca: enlazado de forma estática con el `libibex.a` del §1.2.
- Reproducibilidad: una segunda compilación desde el mismo fuente y la misma biblioteca dio el mismo hash.
- **Con este binario** se ejecutaron I2 y el piloto definitivo (corrida 3). **El mismo binario se usará en las sondas
  principales**: está respaldado en `export/`, fuera de git (`F5-1_PILOTO.md` §10).

### 1.2 Complementarios (para la reproducibilidad; el §0 no los exige)

| Objeto | sha256 |
|---|---|
| `libibex.a` (IBEX de esta rama: Release, LP_LIB=soplex, INTERVAL_LIB=gaol) | `b4f65dd6a726d155710834ef1488ee8befe59b8c4091d0db03bd9a226a650ff9` |
| `git diff 147d626 -- src lp_lib_wrapper` (cambios de la biblioteca desde la base de F4) | `c75a78c0e6925bac35d8dfb0cb931a1093df4eee329526a37e28137cc926897c` |
| `git diff 5b05025 -- src` (único cambio de F5-1: registro forzado, pasivo) | `db9eebe15e69823f0621894e26b4da5ee334f5a631d8d46865ca0355670be1db` |
| `f51_drive.py` | `d8f62416908201183a871cbeed5d120fbf86614ab2ca2a8bb37cfd157be9f2e1` |
| `f51_checks.py` | `008fe65cf3f73a9ea817bdbcde6a938a9c6890f7002eff5944a153153be7663d` |
| `f51_analyze_tests.py` | `cf0528a8f9d4d3d395f484aaaa43f048ae8124c6a803797bea92f0d24fa9eb89` |
| `f51_pilot_null.py` | `dc0fa39bfaa9da976869841177b59fb2e3b52ce770202cbc63db9fc66d19f37a` |
| `Makefile` | `89c74c38cada3ff14f8b417d405fbbb8fb03af4e5a969d987a7404c32a94e6ef` |

Los dos diffs se calculan con `| sha256sum` desde la raíz del repositorio, antes del commit de esta enmienda. Los
archivos versionados están en `HASHES_F5-1-A.txt`, que se puede comprobar con `sha256sum -c` desde `experiments/lsmear_f5/`.

### 1.3 Hashes congelados del prerregistro (comprobados el 2026-12-17, sin cambios)

- `HASHES_F5-1.txt`:
  - `PREREG_F5-1.md` (`4a0793c0…`);
  - `DISENO_F5-1.md` (`fd724ef3…`);
  - `f51_plan.py`;
  - `f51_design_counts.py`;
  - `plan_hashes.txt`.
- Resultado: todos OK.
- `results/f51_plan/plan_hashes.txt`: los 13 archivos del plan, `f50_lib.py` y `f42_lib.py` dan OK.
- Además, `git diff 5b05025` no muestra cambios en:
  - `PREREG_F5-1.md`;
  - `DISENO_F5-1.md`;
  - `f51_plan.py`;
  - `results/f51_plan/`.

---

## 2. Pruebas de identidad del piloto (§12)

**Piloto:**
- Cajas: las 50 de `plan_pilot.csv`.
- Instancias: ex2_1_6, harker y launch; semilla 1; árboles V1 y V2.
- Corridas: 6 corridas de reproducción con sondas y 6 sin sondas.
- Ejecución: definitiva (**corrida 3**), con el binario del §1.1.
- Comprobación: `results/f51_pilot/checks.txt`, generado por `f51_checks.py`.

| # | Criterio del §12 | Resultado | Veredicto |
|---|---|---|---|
| I1 | E1 y `.dec` de la reproducción, prefijo idéntico byte a byte hasta la fila de parada | 6/6 corridas: E1, `.dec`, `.v2n` y `.raw` son prefijos exactos de los registros de F4. `.var` y `.v2nvar` coinciden al quitar las filas forzadas. Las filas forzadas están en 50/50 decisiones del plan | **PASS**; 0 corridas excluidas |
| I2 | Binario nuevo sin sondas y con registro, semilla 1: `RESULT` idéntico salvo el tiempo | 41/41 corridas de F4 con registro y sin límite de tiempo, instancias de F5-1. Además, E1 y los registros duales son idénticos byte a byte en 41/41 | **PASS** |
| I3 | Repetición 0, elección del propio árbol, hija izquierda: estado y `lb_ctc` iguales bit a bit a E1 | Hija izquierda 49/49 (fallo 0 %; umbral 1 %). Hija derecha, solo informada: 47/49. También iguales a E1: y.lb del padre 50/50 e ymax congelado 50/50 | **PASS** |
| I4 | Cajas `det1`/`det2`: todas las métricas idénticas | Nivel 1: 392/392 sondas reejecutadas idénticas (repeticiones 0 y 1). Nivel 2: 196/196 trayectorias idénticas (todo salvo la CPU) | **PASS** |
| I5 | Validación de cada fila del plan | 50/50 cajas alcanzadas. Coinciden con el plan en línea (nodo, variable elegida, camino, decisión) y fuera de línea (`v1_win`, `v2_win`) | **PASS**; 0 cajas excluidas |
| I6 | Hash de los registros de la búsqueda, con y sin sondas | 6/6 corridas: los 6 registros son idénticos, y también el `RESULT` (estado, filas, decisiones) | **PASS** |
| I7 | SSR calculado en la copia frente al registrado (estrato N, árboles de V2) | 5/5 idénticos | **PASS** |
| I8 | Fallos de `fork` o de tubería | 0 cajas con fallos y 0 copias fallidas. 0 elecciones no bisecables | **PASS**; 0 cajas excluidas |

**Cajas del piloto:**
- Alcanzadas: 50/50.
- Sondeadas: 49.
- Sin sondear por coincidir e1 y e2 (Δ ≡ 0): 1, del estrato N de launch, árbol de V1.
- Excluidas: 0. No se reemplazó ninguna caja.

**Corridas previas del piloto (no definitivas).** Constan aquí porque son resultados de pruebas de identidad. El detalle
está en `F5-1_PILOTO.md` §5.4.
- **Corrida 1**: binario intermedio, sin el cambio de la corrida 2; su hash no se conservó.
  - Con la lectura exacta de los CSV, I1-I8 dan PASS, con las mismas cifras que la corrida 3
    (`results/f51_pilot/run1/checks.txt`).
  - Las tablas de sondas de las corridas 1 y 3 son idénticas salvo la CPU, en 18/18 tablas.
  - Su I2 (`data/f51_pilot/i2_results_run1.tsv`) coincide con el definitivo salvo el tiempo, en 41/41 líneas.
  - Una primera comprobación con la lectura por defecto de pandas dio fallos falsos en I3 e I4
    (`run1/checks_old_parser.txt`). La causa fue que esa lectura redondea algunos valores en 1 ulp.
- **Corrida 2**: binario con un sorteo aleatorio añadido en la repetición 0, retirado después.
  - **I3 FAIL**: la hija izquierda coincide en 45/49 cajas, un fallo del 8,2 %
    (`run2/checks.txt`).
  - I1 e I4-I8 dieron PASS.
  - La corrida 2 no repitió I2. La sección I2 de `run2/checks.txt` lee el `i2_results.tsv` del binario definitivo.
  - Ese cambio se revirtió antes de la corrida 3.
