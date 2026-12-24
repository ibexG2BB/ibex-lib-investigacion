# P1: margen para aprender en familias con redes embebidas

Pregunta: en una familia homogénea (Sec. 10.7 del paper), ¿hay más margen para
aprender decisiones que en COCONUT, y crece con el tamaño de la red?

## Instancias (`scripts/generar_redes.py`)

MLP con `tanh` entrenados (scikit-learn, lbfgs) como sustitutos de
Styblinski-Tang (no convexa) y Trid (convexa) sobre x ∈ [-1,1]^d, escritos en
Minibex con **una función por capa** (espacio reducido: solo las d entradas
son variables; cada neurona aparece una vez en el DAG). Dos problemas por red:
`min` (minimizar la salida) y `ctr` (minimizar Σx sujeto a NN(x) ≤ cuantil 20%).
Ejes, uno a la vez desde (d=2, L=2, w=8): profundidad L 1–4, ancho w 4–32,
dimensión d 2–8. 44 instancias (`instancias/redes.csv`).

Ajuste: Trid R² ≥ 0.999 en todas; Styblinski R² 0.99–1.00 hasta d=3, pero
0.87 (d=4), 0.67 (d=6), 0.48 (d=8): 8 neuronas no alcanzan. Como problema de
optimización la red es válida igual; como sustituto, esas tres son poco
realistas.

## P1a: qué relajación usar, por instancia (`resultados/resumen_p1a.md`)

`scripts/brazos_redes.sh`: cada instancia con `both`, `affine` y `xtaylor`
(todas con Ipopt y cota lagrangiana), 60 s.

| Brazo | Resueltas | Tiempo vs `both` | Nodos vs `both` |
|---|---|---|---|
| `both` | 42/44 | 1.00 | 1.00 |
| `affine` | **43/44** | **0.84** | 1.02 |
| `xtaylor` | 39/44 | 3.43 | 6.05 |

- **En las redes, la aritmética afín hace todo el trabajo:** X-Taylor no le
  agrega contracción (nodos 1.02) y sola es mucho peor (6× nodos, hasta
  ×11 en tiempo en las instancias > 1 s), y empeora con la profundidad y la
  dimensión. Es lo esperado: una red es una composición profunda donde el
  problema de dependencia domina, y la afín lo maneja; X-Taylor (primer orden
  con gradiente intervalar) no.
- **Techo de elegir por instancia: 0.** La afín es la mejor (o empata) en todas
  las instancias: el regret de `affine` fija frente al oráculo por instancia
  es 1.00. El margen de `both` (1.19; 1.38 en las 11 que tardan > 1 s) lo
  captura una regla fija, sin aprender nada.
- Por la misma razón no se corrió el oráculo por región para la relajación:
  si X-Taylor no agrega contracción, en cada región el oráculo elige la afín.
- **Lo que hace difícil una red es la dimensión de entrada**, no su tamaño: con
  d=2, profundidad 4 o ancho 32 se resuelven en < 0.5 s; con L=2, w=8,
  Styblinski `min` pasa de 124 nodos (d=2) a 78 000 (d=6) y timeout en d=8.
  En espacio reducido solo se bisecta sobre las entradas; el tamaño de la red
  cambia el costo por nodo y la calidad de la relajación.

## P1c: margen de la bisección (`resultados/resumen_headroom.md`)

`scripts/headroom_redes.sh`: mismo experimento y parámetros que la fase 0
(trayectoria de `lsmear-guard:10`, en 20 nodos se prueban todos los candidatos
con 500 nodos de presupuesto), en 12 redes de dificultad media.

| Conjunto | Instancias | Nodos informativos | Candidatos por nodo | Regret de LSmear |
|---|---|---|---|---|
| Redes | 12 | 171 | 2–9 | **1.09** |
| COCONUT (fase 0, 12 instancias de margen alto) | 11 | 113 | 12–57 | 1.95 |
| COCONUT (estudio original, 45 instancias) | 38 | 590 | mediana 10 | 1.54 |

- **El margen de la bisección es menor en las redes** (1.09 contra 1.54 en
  COCONUT): en espacio reducido hay pocos candidatos (las d entradas), y LSmear
  acierta el mejor en 25–100% de los nodos.
- **Crece con la dimensión**: Styblinski `min` 1.03 (d=3), 1.16 (d=4), 1.20
  (d=6, LSmear acierta en 25%). Trid `min` 1.06 → 1.01 → 1.10. Hasta d=8 sigue
  siendo bajo.

## Conclusión de P1

La hipótesis era que una familia homogénea abriría margen para aprender. En
las redes embebidas pasa lo contrario: la relajación tiene una respuesta fija
(la afín) y la bisección tiene **menos** margen que en COCONUT, porque el
espacio reducido deja pocas variables para elegir. Lo que decide la
dificultad es otra vez la calidad de la cota: la relajación correcta (×6 en
nodos) y la dimensión de entrada.

Hallazgo práctico: para redes embebidas, `--relax affine` es la configuración
correcta (0.84 en tiempo, +1 resuelta frente a `both`).

Limitaciones: 44 instancias, una semilla de entrenamiento, d ≤ 8, MLP chicos
con `tanh` (sin ReLU); el margen de la bisección en d > 8 no se midió porque
esas instancias no terminan.

## Revisión tras corregir la relajación afín de `tanh` (16-12)

La relajación afín de `tanh` de Ibex subestimaba su error en intervalos asimétricos
(ver `experiments/auditoria/redes/README.md` y `afin-tanh.patch`). Se repitieron los
brazos `both` y `affine` con el parche (`resultados/{both,affine}_tanhfix.csv`):

* Las conclusiones se mantienen: X-Taylor usa 5,9× los nodos de `both` corregido (antes 6,05×);
  nodos de `both` corregido / con error = 0,97 (media geométrica, 41 instancias resueltas por ambos).
* Ninguna cota de las corridas con error queda por encima de una solución conocida
  (no se detectó una respuesta incorrecta en P1).
* Cambian solo las 3 instancias más difíciles (d = 6 y 8): `both` pierde `styb_min_d6_L2_w8`
  (resuelta con 77 780 nodos con el error, timeout con el parche) y `affine` pierde
  `trid_min_d8_L2_w8`. Las corridas con el parche se hicieron en paralelo con otras, así
  que parte de la diferencia de tiempo puede ser contención de CPU.
