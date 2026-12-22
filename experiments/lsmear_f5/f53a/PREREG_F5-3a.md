# F5-3a: prerregistro de la ampliación con MINLPLib (familias, descarga, conversión, validación y cribado solo con V1)

- **Fecha**: 2026-12-22. Rama `exp/lsmear-f5`.
- **Momento**: este documento, sus scripts y sus listas se publican **antes** de descargar ningún modelo `.nl` de
  MINLPLib y antes de cualquier corrida con ellos. Hasta ahora solo se ha hecho:
  - descargar las **páginas HTML** de las 575 instancias continuas (referencias, procedencia y texto GAMS de cada
    modelo), con `fetch_minlplib.sh page`;
  - el estudio de familias de §3, solo con esos metadatos;
  - una prueba sintética de toda la cadena en una copia temporal del repositorio, con archivos de COCONUT renombrados
    (§10). No es un resultado.
- **Decisiones del equipo que se mantienen** (mensaje del 2026-12-22):
  - la comparación final es exclusivamente **V1 frente a V2**;
  - margen de no inferioridad del **10 %**;
  - los criterios de elegibilidad de F5-2, **sin modificaciones**;
  - cribado **solo con V1, semilla 1, 60 s**;
  - evaluación posterior con las semillas **2, 3 y 4** y límite de **300 s**;
  - reserva de **un tercio de las familias** sin contacto previo;
  - **bearing excluida**;
  - cribado de las nuevas candidatas limitado a **≤ 100 variables**.
- **Alcance de esta etapa**: preparación, descarga, conversión, validación y cribado con V1. **No** se corre V2, V2-N,
  V0 ni V3. No se implementa ninguna variante ni se ajusta ningún parámetro. Las listas `F52_E.txt` y `F52_H.txt`
  **no cambian** (sus sha256 se comprueban en `f53a_select.py`).

## 1. Qué decide F5-3a

Si el conjunto ampliado (E de F5-2 + E nueva de MINLPLib) alcanza **K ≥ 20 familias con alguna instancia R en E**,
con la regla principal de §3:
- **sí** → se propone al equipo la evaluación conjunta de no inferioridad (V1 frente a V2);
- **no** → se vuelve al diseño actual de F5-2 como estudio de estimación y robustez.

En ambos casos se informan K y la potencia con las agrupaciones alternativas (§3.6, §8). **Alcanzar 20 familias no
garantiza potencia suficiente.** La decisión final se toma con el equipo, después de ver el informe; ninguna
comparación V1/V2 se ejecuta en F5-3a.

## 2. Fuente, licencia y procedencia

| Punto | Comprobado (2026-12-22) |
|---|---|
| Sitio | https://www.minlplib.org, «Last updated: 2026-12-22», git hash `a3162f89` |
| Responsable | GAMS Software GmbH (página «Imprint»); mantenedor indicado en el sitio |
| Licencia | **CC-BY 4.0**: el pie de cada página dice «License: CC-BY 4.0» y enlaza a https://creativecommons.org/licenses/by/4.0/ (la ruta `license.html` responde 404; la licencia está en el pie) |
| `robots.txt` | vacío (HTTP 200): sin restricciones |
| Archivos | página de cada instancia `https://www.minlplib.org/<nombre>.html`; modelo `https://www.minlplib.org/nl/<nombre>.nl` (enlaces de `instances.html`). No se usa el zip completo |
| Metadatos | la instantánea `instancedata.csv` del equipo (sha256 `8df52de7…`, ya usada en F5-3v). El CSV actual del sitio (sha256 `d5d14fda…`) es equivalente para las instancias continuas: solo cambia el orden de impresión de dos conjuntos y las cotas de 4 instancias MBNLP |

**Descarga** (`fetch_minlplib.sh`):
- secuencial, una petición a la vez, con pausa de 0,2 s;
- cada tipo de archivo en un directorio nuevo y vacío, fuera del repositorio;
- sin sobrescribir; escribe `MANIFEST.sha256` y `FETCH_LOG.txt` (fecha, URL base, código HTTP por archivo);
- los archivos descargados son datos no confiables: se leen con `python3 -I` o con las herramientas compiladas,
  nunca se ejecutan.

Las 575 páginas ya se descargaron así (575 con HTTP 200, 0 fallos). Su manifiesto está en
`results/f53a/pages_MANIFEST.sha256`; son idénticas byte a byte a una primera copia exploratoria.

**Qué se publica** (CC-BY 4.0 exige atribución, enlace a la licencia e indicación de cambios; ver `ATRIBUCION_MINLPLIB.md`):
- los `.bch` convertidos (`f53a/bch/`), con una nota de atribución;
- `results/f53a/minlplib_bib.csv`: referencias, procedencia y aplicación de cada instancia, tal como las publica
  MINLPLib, más nuestra clase H/T;
- nuestras clasificaciones y resultados.

**Qué no se publica:**
- los `.nl` ni las páginas HTML: se reproducen con `fetch_minlplib.sh` y se verifican con los manifiestos;
- el CSV de MINLPLib (decisión de F5-3v, que se mantiene).

## 3. Familias (regla principal fijada ahora, antes de descargar los modelos)

### 3.1 La pregunta sobre st_* y st_e*

¿Son las instancias `st_*` (y en especial `st_e*`) problemas matemáticamente distintos o variantes y reformulaciones
de problemas relacionados? Se estudió con cuatro fuentes, sin ningún dato de rendimiento:

1. **Metadatos estructurales** del CSV: tipo de problema, curvatura del objetivo y de las restricciones, tamaño.
2. **Bibliografía**: las referencias de cada página. Se emparejan con las claves del CSV en orden: 575 páginas, 0
   discrepancias. La cita completa de cada clave se leyó y se clasificó.
3. **Procedencia**: el campo «Source» de la página. Por ejemplo, «BARONBOOK(misc/…)» o «BARONBOOK(iqp/…)».
4. **Texto del modelo**: el GAMS que publica cada página. Las 194 candidatas lo tienen.

### 3.2 Hallazgos sobre las subcolecciones st_* (84 instancias continuas; detalle en `results/f53a/st_study.csv`)

| Subcolección | n | Estructura | Bibliografía y procedencia | Conclusión |
|---|---|---|---|---|
| **st_e** (libro de BARON, «misc») | 27 | Heterogénea: 10 QCP, 10 NLP, 5 QP, 2 QCQP; objetivos lineales, signomiales, polinómicos y cuadráticos; tamaños de 2 a 14 variables | Cada una cita su artículo original (Swaney 1990, Stephanopoulos y Westerberg 1975, Konno y Kuno 1992, Al-Khayyal y Falk 1983, Thoai 1991…) o un libro de texto distinto (Stoecker, Liebman, Beck y Arnold…). El libro de BARON solo las **recopila** | **Problemas distintos**, como los de Hock-Schittkowski, salvo los vínculos documentados abajo |
| **concave** (Shectman y Sahinidis 1998) | 31 | Homogénea: todas QP con objetivo cóncavo y restricciones lineales | Todas citan el mismo conjunto de prueba (g00434). Incluye problemas de Floudas y Pardalos ya usados: `st_fp7a`-`e` tienen las mismas 10 restricciones que `ex2_1_7`; `st_fp8` es `ex2_1_8` (31 de 31 constantes) | **Una familia** (conjunto de prueba homogéneo), con contacto → **excluida entera** |
| **iqp** (libro de BARON, «iqp») | 17 | Homogénea: QP con restricciones lineales (8 indefinidas, 9 cóncavas) | Solo citan el libro de BARON y la tesis de Shectman; los originales no están documentados | **Una familia** (`st_iqp`), por prudencia |
| **glmp** | 8 | Homogénea: QP indefinidas, programas multiplicativos lineales reformulados | Konno y Kuno 1992, Falk y Polocsay, Konno-Kuno-Yajima, Schaible y Sodini: una misma clase de problema | **Una familia** (`st_glmp`), por prudencia |
| input | 1 | `st_robot` | Tsai y Morgan 1985 | Es `ex14_1_6` (13 de 13 constantes) → excluida |

**st_e en detalle**, vínculos encontrados (cada uno con su evidencia en `results/f53a/links.csv`):
- **Mismo artículo original**, una familia: `st_e08` + `st_e09` (Swaney 1990); `st_e12` + `st_e21` (Stephanopoulos
  y Westerberg 1975).
- **Mismo modelo que una instancia usada** → excluidas:
  - `st_e05`: la red de tres intercambiadores de HS106 (`ex3_1_1`, `ex7_2_3`) con variables eliminadas. Mismas
    ecuaciones de balance y mismo óptimo, 7049,2493.
  - `st_e34`: es HS95 (`hs095` de COCONUT). Las mismas 46 constantes, las mismas cotas y el mismo óptimo.
  - `st_e22`: tiene las mismas restricciones que `st_phex`, del conjunto cóncavo, que está excluido.
  - `st_e19`: mismo artículo original (Manousiouthakis y Sourlas 1992) que `ex7_2_2`, que está usada.
- **Ya fuera de la lista de F5-3v** por metadatos (tamaño y óptimo): `st_e03` (es el proceso de alquilación de
  `process`), `st_e07` (Haverly), `st_e28` (mismas restricciones que `himmel11`), `st_e24` y `st_e33`. Las dos
  últimas son probablemente falsos positivos. Se mantienen fuera: la lista de F5-3v está publicada y no se reabre, y
  excluir de más solo reduce la población.

**Las recopilaciones que reúnen las st_* no las cita ninguna instancia usada:** ni el libro de BARON (g00407) ni la
tesis de Shectman (g00435). Por eso tratar las st_e como una sola familia **no excluiría ninguna**: solo cambiaría
cuántas familias se cuentan (16 o 1). Esa alternativa es el análisis de sensibilidad S1 (§3.6).

### 3.3 Regla principal

Las familias son las **componentes conexas** de un grafo. Sus nodos son las instancias continuas de MINLPLib y las
instancias ya usadas: `benchs/optim` y COCONUT. Hay cuatro tipos de vínculo, todos fijados ahora:

| Vínculo | Definición | Implementación |
|---|---|---|
| L1 nombre | La familia fina de F5-3v (`f53v_minlplib.fine_generic`, sin cambios). Para las instancias usadas, además, su familia de F4-2 o F5-2a | `f53a_lib.fine_generic`. El script comprueba que reproduce la columna publicada `family_fine` |
| L2 referencia | Una referencia común de **clase T**: la publicación original de un modelo o de sus instancias, o un conjunto de prueba homogéneo. Las de **clase H** (recopilaciones heterogéneas: libros, manuales, libros de texto, colecciones de prueba, documentación de software, actas) no vinculan | `f53a_lib.KEY_CLASS`: 100 claves (32 H, 68 T), cada una con su motivo. Una clave sin clasificar vincularía por prudencia; hoy no queda ninguna en componentes con candidatas |
| L3 conjunto | Subconjuntos homogéneos del libro de BARON sin referencia propia: fuente «BARONBOOK(iqp/…)» → `st_iqp`; nombre `st_glmp_*` → `st_glmp` | `f53a_lib.testset` |
| L4 mismo modelo | (a) El **mismo multiconjunto de restricciones** en el texto GAMS (automático). (b) **Señales adjudicadas**: el óptimo de MINLPLib (≠ 0) cae dentro del intervalo de una instancia usada, con tolerancia relativa 1e-6; o el índice de Jaccard de las constantes distintivas es ≥ 0,25 con ≥ 5 constantes comunes. Se comparan con los archivos usados y también entre candidatas de componentes distintas | `f53a_lib.ADJ` y `ADJ_CC`. **Toda señal debe tener una adjudicación** («vincular» o «no», con el motivo, leyendo los dos modelos); si no, el script se detiene |

- **Exclusión.** Una componente que contiene una instancia usada se excluye **entera**. Se publica el camino de
  evidencia más corto (`families.txt`).
- **Constantes distintivas**: los números del modelo, sin el cero ni los enteros ≤ 10, sin los nombres de variables ni
  los exponentes enteros. En los `.nl` de COCONUT se leen de los segmentos n, J, G, b y r; en los `.bch`, de todo el
  archivo.

**Adjudicaciones** (`f53a_lib.ADJ` y `ADJ_CC`; detalle en `families.txt`):

| Señal | Decisión | Motivo |
|---|---|---|
| `alkylation` ~ `hs114` (óptimo y constantes) | vincular | El mismo proceso de alquilación (Bracken y McCormick); 32 de 42 constantes comunes |
| `st_e05` ~ `ex3_1_1`, `ex7_2_3` (óptimo) | vincular | HS106 con variables eliminadas |
| `st_fp8` ~ `ex2_1_8` (óptimo y constantes) | vincular | Problema 8 de Floudas y Pardalos |
| `st_fp7e` ~ `ex2_1_7` (constantes) | vincular | Misma matriz de restricciones |
| `st_e34` ~ `hs095`…`hs098` (constantes) | vincular | HS95 |
| `st_robot` ~ `ex14_1_6` (constantes) | vincular | Tsai y Morgan |
| `knp4-24`, `pointpack04` ~ `eigminc`, `ex9_1_5`, `ex9_2_6` (óptimo 1) | no | Entero pequeño; modelos distintos |
| `st_bpk1` ~ `ex9_1_1` (óptimo −13) | no | Programa bilineal disjunto frente a otro binivel |
| `st_glmp_kk90`, `st_glmp_ss2` ~ `ex8_1_3`, `exbaron` (óptimo 3) | no | Programas multiplicativos frente a Goldstein-Price y otro problema |
| `knp4-24` ~ `pointpack04`; `st_bpv1` ~ `st_glmp_fp1` (entre candidatas) | no | Mismo óptimo, modelos distintos (texto leído) |

### 3.4 Resultado de la regla principal (antes de descargar los modelos)

| Paso | Instancias | Familias |
|---|---|---|
| Candidatas de F5-3v con ≤ 100 variables | 194 | 84 finas de F5-3v; 55 con la regla principal |
| Excluidas por vínculo con una instancia usada | 58 | 6 componentes (abajo) |
| **Para descargar, convertir y cribar** | **136** | **49** (33 con una sola instancia) |

Componentes excluidas:
- `st_concave`: 32 instancias, por `st_fp7*`/`st_fp8` → `ex2_1`;
- pooling: 18, por Adhya et al. 1999 → `haverly`;
- 5 instancias (`prob06`, `prob07`, `prob09`, `st_e05`, `st_e19`), por Maranas y Floudas 1997 / Manousiouthakis y
  Sourlas 1992 → `ex7_2_2`;
- `alkylation`, `st_e34` y `st_robot`: una cada una.

Las 49 familias para el cribado (instancias): ann (6), bayes (3), demo (1), dispatch (1), elec (1), eq (1),
etamac (1), ex8_3 (1), filter (1), gsg (1), hs62 (1), inscribedsquare (3), kall (29), knp (2), korcns (1),
kriging_peaks (3), lakes (1), mathopt (4), maxmin (1), minlphi (1), nemhaus (1), orth (3), pointpack (7),
powerflow (2), pricing (1), shiporig (1), 16 familias st_e (st_e01, e02, e04, e06, e08+e09, e11, e12+e21, e16, e18,
e23, e25, e26, e30, e37, e41, e42), st_glmp (8), st_iqp (17), trig (1), trigx (1), wallfix (1), wastewater (7),
waterund (5).

Composición de las 136: 60 QCP, 43 NLP, 29 QP y 4 QCQP; de 1 a 100 variables (mediana 14).

### 3.5 Diagnósticos de la clasificación

- **Recopilaciones (H) que comparten una candidata con una instancia usada**: solo tres (`families.txt`):
  - Floudas et al., Handbook: `ex8_3_9` frente a las `ex*` usadas. Cada sección `exC_S` es una familia, como en
    F4-2;
  - Hock y Schittkowski: `hs62` frente a `ex3_1_1` (HS106). Cada problema HS es su familia, como en F5-2;
  - COPS: `elec25` frente a `polygon25`, que está en H de F5-2. COPS reúne problemas distintos.

  Si estas recopilaciones vincularan, esas tres candidatas quedarían excluidas o unidas a familias de F5-2.
- **Cobertura de la comparación de constantes**: 88 de las 136 tienen menos de 5 constantes distintivas, así que
  esa señal no las cubre. Para ellas cuentan los nombres, las referencias, el texto y el óptimo, y después de la
  conversión la firma D2 (§5), que detecta duplicados exactos sin depender de las constantes.

### 3.6 Agrupaciones alternativas (análisis de sensibilidad, se informan siempre)

| Regla | Definición | Familias para cribar |
|---|---|---|
| **Principal** | §3.3 | 49 |
| **S1 «hs y st_e unidas»** | La principal, y además `hs*` → «hs» (unida a la de E de F5-2) y `st_e*` → «st_e» | 34 |
| **S2 «agrupada»** | El primer token del nombre (`st_*` → «st», `ex8_*` → «ex8», …), sin dividir nunca una familia principal. Una etiqueta igual a una de E de F5-2 se une a ella | 32 |
| Referencia descriptiva | La familia fina de F5-3v (menos conservadora) | — |

**La reserva H se elige siempre con la regla principal**, antes de reagrupar (corrección de F5-3v).

### 3.7 La misma regla aplicada al E/H congelado de F5-2 (sin modificar las listas)

La comparación de constantes **dentro** de E y H de F5-2 encuentra dos vínculos entre fuentes. Se confirmaron leyendo
los modelos (`families.txt` §E):
- **`process` (GLOBALLib) ~ `hs114` (COCONUT)**: el mismo proceso de alquilación y el mismo objetivo. `process` tiene
  igualdades; HS114, tolerancias de ±1 %. Jaccard 0,75. **Las dos están en E-R.**
- **`hs101` ~ `hs102` ~ `hs103`**: la misma función de HS con otro parámetro. Jaccard 0,87 a 0,95. `hs101` y `hs102`
  están en E-D; **`hs103` está en H**.

Consecuencias, fijadas ahora:
- **Base de K.** Con la regla principal aplicada de forma coherente a todo el conjunto ampliado, `process` y `hs114`
  son una familia. La base de E-R baja de **15 a 14** familias, con tamaños [2, 2, 2, 1 × 11]. **K_conjunto = 14 +
  familias nuevas de MINLPLib con R en E.** Es la dirección conservadora. También se informa la base 15, la regla de
  F5-2, como referencia.
- **Contaminación de H.** `hs103` (H) es una variante de datos de dos familias de E. Se declara como limitación de la
  reserva de F5-2. Cuando se analice H, se informará también **sin `hs103`**. Las listas no cambian hasta que el equipo
  apruebe otra composición.
- `f53a_lib.JOINT_E_MERGE` registra estos vínculos. `f53a_power.py` los usa solo para contar.

### 3.8 Por qué la regla no se eligió por su potencia

- Se fijó con metadatos, bibliografía y texto de los modelos, sin ninguna corrida de las candidatas.
- Las decisiones con margen de juicio van todas en la dirección que **reduce** K:
  - el conjunto cóncavo entero como una familia excluida;
  - `st_iqp` y `st_glmp` como una familia cada una;
  - la base de 15 a 14;
  - vincular ante la duda las claves sin clasificar.
- La única decisión que aumenta K es separar las st_e. Se justifica por su heterogeneidad estructural y por sus
  orígenes distintos (§3.2), igual que la regla de HS de F5-2. S1 informa siempre el caso contrario.

### 3.9 Limitaciones declaradas

- La clase H/T de cada referencia es una clasificación hecha leyendo la cita; está publicada con su motivo.
- Los originales de `iqp` no están documentados: por eso, una familia.
- `wastewater` y `waterund` son del mismo grupo de autores, con temas parecidos, pero no comparten ninguna referencia:
  quedan separadas. Lo mismo `kriging_peaks` y `ann_peaks`.
- Los umbrales de la señal de constantes (0,25 y 5) se fijaron mirando la distribución de solapamientos, sin datos
  de rendimiento.
- La señal de constantes no cubre los modelos con pocas constantes (§3.5).
- Como en F5-2a (A3.6), la validación comprueba que el `.bch` reproduce el `.nl`, no que el `.nl` represente el
  problema publicado.

## 4. Listas fijadas ahora (`f53a/lists/`)

| Lista | Contenido |
|---|---|
| `screen_candidates.txt` | Las 136 instancias para cribar, si se validan, en orden sha256 |
| `g2_converted.txt`, `g2_original.txt` | Las 12 del G2 análogo (§6) |
| `download_nl.txt` | Las 148 instancias cuyo `.nl` se descarga (136 + 12) |

## 5. Conversión y validación (herramientas y criterios de F5-2a, sin cambios)

- `run_f53a_convert.sh <bin> <dir .nl>`:
  - comprueba los sha256 de `nl2bch`, `nlcheck` y `bchsig` (los de F5-2a) y el manifiesto de los `.nl`;
  - convierte con `nl2bch` (los parches P1-P5 de F5-2a, ningún cambio por modelo);
  - valida con `nlcheck` (300 puntos, semilla 20261219);
  - calcula las firmas.

  Se ejecuta una sola vez.
- `f53a_validate.py`:
  - **V-a**: `nl2bch` termina con 0. El código 3 indica un operador o una estructura no admitidos; queda excluida,
    con su motivo.
  - **V-b**: estructura igual.
  - **V-c**: ≥ 30 puntos válidos por función, `max_disc` ≤ 1e-8, `domain_mismatch` = 0 y `asl_err_ibex_ok` = 0.
    Detecta los problemas numéricos.
  - **D2**: firma igual a un archivo de `benchs/optim` o de COCONUT (`results/f52a/sig_*.tsv`) → «posible» o
    «confirmado»; ambos excluyen. Dentro de MINLPLib se conserva un representante: primero el nombre sin variante,
    luego sha256.
  - Escribe `lists/screen_validated.txt`.
- **No se modifica ningún modelo para hacerlo compatible con IBEX.** Una instancia que falla se excluye y se informa
  el motivo.

## 6. G2 análogo y criterios de A3

- **Muestra.** Instancias continuas de MINLPLib que también están en `benchs/optim` con:
  - el mismo número de variables y restricciones;
  - operadores compatibles y ≤ 100 variables;
  - el óptimo de MINLPLib dentro de nuestro intervalo previo de V1 sobre el archivo de IBEX. Esto asegura que el
    original representa el mismo problema; el G2 prueba la cadena de conversión, no los archivos originales.

  Son 77 elegibles. Se toman las **12 primeras** por sha256(«F5-3|g2|» + nombre): ex2_1_9, ex7_3_3, ex4_1_9,
  ex14_1_3, ex14_2_6, ex2_1_8, ex3_1_1, ex14_2_8, ex14_2_7, ex5_2_2_case3, ex6_2_12, ex6_1_2.
- **Criterio** (`f53a_g2.py`, el de F5-2a sin cambios): V1, semilla 1, 60 s, sobre el convertido y el original. Los
  intervalos [uplo, loup] deben cortarse; un CRASH, o INFEASIBLE en uno solo, falla.
- **Si G2 falla**: `f53a_g2_a3.py` aplica las clases de A3 sin cambios:
  - PASA;
  - EC: no validada → detiene;
  - DF: certificado exacto de infactibilidad del `.nl` (`f52a_source_cert.py --nl`) y V1 INFEASIBLE → excluida, sin
    corregir el modelo;
  - IN: cualquier otro fallo → detiene.

  G2-A3 PASA si no hay EC ni IN y al menos 2 cumplen el criterio. Con 12 instancias, la exigencia real es que todo
  fallo sea un DF demostrado.
- **El cribado solo se ejecuta si «G2: PASA» o «G2-A3: PASA».** Si no, F5-3a se detiene y se informa.

## 7. Cribado y población (reglas de F5-2a sin cambios)

- `run_f53a_screen.sh <f4_run> <dir .nl> screen`:
  - `f4_run` congelado (sha `875183…c29f`), sin `--v2` ni `--v2n` y sin registros;
  - semilla 1, 60 s, 4 procesos, `ulimit -v` de 3 GB;
  - cada salida se escribe una vez.
- `f53a_select.py`:
  - **R**: SUCCESS con ≥ 50 celdas y LP ≥ 0,5.
  - **D**: TIME_OUT con LP ≥ 0,5.
  - El resto queda fuera, con su motivo.
  - Un representante por grupo de reformulación (`f53a_lib.group`: `_exp`/`_tanh`, `_pl`, `pq`/`stp`/`tp`,
    `-full`/`-red`, `powerflow…p`/`r`, `wastewater…m1`/`m2`): primero el nombre sin variante, luego sha256.
  - Topes: ≤ 3 instancias por familia, ≤ 2 en D.
- **Reserva H.** Todas las familias nuevas carecen de contacto previo. En cada estrato («la familia tiene R» sí o no),
  floor(k/3 + 0,5) familias van a H, en orden sha256(«F5-3|holdout|» + familia).
- **D3.** Bandera para revisión manual: el mismo óptimo y el mismo nvar que una instancia ya cribada de GLOBALLib o de
  COCONUT. Se excluye solo si la lectura de los dos modelos demuestra que son el mismo problema. La adjudicación se
  registra en una enmienda, antes de cualquier corrida de V2.
- **Salidas**:
  - `results/f53a/population.csv` y `.txt`;
  - `lists/F53_E.txt` y `F53_H.txt`, solo la parte nueva. `F52_E/F52_H` no cambian.
- Las INFEASIBLE del cribado reciben el certificado del modelo fuente, solo como información.

## 8. Regla de decisión, potencia y presupuesto (`f53a_power.py`)

- **K** = familias con R en E: las de F5-2, con la fusión de §3.7, más las nuevas.
- **Reglas**:
  - principal (decide);
  - S1, S2;
  - referencias: la base 15 de F5-2 y la familia fina de F5-3v.
- **Decisión: K_principal ≥ 20** → proponer la evaluación conjunta de no inferioridad; si no, F5-2 como estudio de
  estimación y robustez.
- **Potencia**: el modelo de F5-3v, sin cambios:
  - IC t sobre las medias de familia;
  - margen log 1,10;
  - escenarios optimista, central y pesimista;
  - θ = 0 y θ = −3,4 %;
  - con los tamaños reales de R por familia.
- **Presupuesto de la evaluación conjunta**: V1 y V2 × semillas 2, 3 y 4 × 300 s, solo E.
  - R: 6 × el tiempo del cribado (cota: 6 × 300 s);
  - D: ≤ 6 × 300 s;
  - con registro: ≈ 1/4 de las cronometradas;
  - más las ≈ 11-12 h de la parte de F5-2.

## 9. Calendario y cómputo de F5-3a

Unos cuatro días de trabajo efectivos, sin pedir revisiones al profesor durante su semana de descanso.

| Paso | Cómputo |
|---|---|
| Familias y prerregistro (hecho) | — |
| Descarga de 148 `.nl` | minutos |
| Conversión y validación | minutos (148 archivos con 4 procesos; la prueba sintética tardó 23 s) |
| G2 análogo | 24 corridas ≤ 60 s con 4 procesos: ≤ 6 min |
| Cribado | ≤ 136 corridas ≤ 60 s con 4 procesos: ≤ 35 min |
| Selección, potencia, informe | — |

## 10. Prueba sintética de la cadena (hecha; no es un resultado)

En una copia temporal del repositorio:
- **Conversión.** 148 archivos de COCONUT con los nombres de la lista, convertidos con los binarios congelados.
  - D2 los detectó como duplicados confirmados de COCONUT.
  - V-c excluyó los mismos tipos de archivo que en F5-2a.
- **Firmas alteradas a mano.** Representante correcto dentro de MINLPLib y G2 marcado solo como validación.
- **G2 fabricado con un fallo.** G2: FALLA; A3 la clasificó IN; G2-A3: FALLA. El cribado se negó a correr.
- **Guardas.** También se negaron:
  - un binario con otro sha;
  - sobrescribir una salida.
- **Corrida real mínima.** Dos `.bch` de `f53a/bch/` con `run_f4.sh`, para comprobar las rutas.
- **Cribado fabricado.** Selección (grupos, topes, reserva), K por regla, potencia y presupuesto.

## 11. Archivos y hashes

`prereg_hashes_f53a.txt` registra, antes de descargar los `.nl`:
- los sha256 de este documento, de todos los scripts, de las listas y de las salidas del estudio de familias;
- los de las entradas: CSV, `f53v/minlplib_continuous.csv`, manifiesto de páginas y listas F52;
- los de las herramientas congeladas.

Cualquier cambio posterior se documenta como **enmienda**, con fecha, motivo y nuevos hashes, antes de ver el
resultado al que afecta.
