### Métricas principales (estrato X, conjunto 𝓘)

| Métrica | θ | IC95 | IC90 | p bootstrap | p cambio de signo | Holm (boot / signo) | Significativa | Categoría |
|---|---|---|---|---|---|---|---|---|
| P-A | -0.1136 | [-0.1860, -0.0412] | [-0.1727, -0.0525] | 0.0020 | 0.0052 | sí / sí | sí | DESFAVORABLE (|theta| >= SESOI) |
| P-B | +0.0018 | [-0.0048, +0.0101] | [-0.0038, +0.0084] | 0.6873 | 0.6749 | no / no | no | EQUIVALENTE |

Veredicto global: **EQUIVALENTE** (desventaja inmediata que no persiste). Cajas: 1329 (P-A), 1329 (P-B); instancias: 18.

### Robustez R1-R5 (para el signo observado de θ)

| Métrica | Signo | θ_V1 | θ_V2 | R1 | θ_fam | R2 | LOFO mín / máx | R3 | instancias con el signo / necesarias | R4 | θ sin num_flag | R5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P-A | − | -0.1106 | -0.1234 | sí | -0.1049 | sí | -0.1349 / -0.0917 | sí | 17 / 11 | sí | -0.1171 | sí |
| P-B | + | -0.0023 | +0.0063 | no | +0.0037 | sí | -0.0009 / +0.0044 | no | 7 / 11 | no | +0.0010 | sí |

### Control A/A

| Control | θ | IC95 | p bootstrap | p cambio de signo | Ambas rechazan |
|---|---|---|---|---|---|
| AA-L1 | +0.0002 | [-0.0085, +0.0092] | 0.9993 | 0.9614 | no |
| AA-L2 | -0.0023 | [-0.0061, +0.0010] | 0.1840 | 0.0100 | no |

### Atribución (§9)

Calificativo: (descriptivo: el veredicto no es FAVORABLE ni DESFAVORABLE).

| Cantidad | Estimación | IC95 | Nota |
|---|---|---|---|
| M1 (lejana − cercana, e1) | +0.4295 | [+0.3068, +0.5535] | se cumple si IC95 > 0: sí; 1329 cajas |
| M2_d16 β(bshare) | +0.0009 | [-0.0051, +0.0083] | signo 0; n = 1329; sin covariables 0; β(lw, lm, ld) = +0.0028, +0.0011, -0.0056 |
| M2_d β(bshare) | -0.0281 | [-0.0581, +0.0007] | signo 0; n = 1329; sin covariables 0; β(lw, lm, ld) = +0.0178, -0.0139, -0.0052 |

### Secundarias del estrato X (§10)

| Métrica | θ | IC95 | p bootstrap | SESOI |
|---|---|---|---|---|
| elim | +0.1205 | [+0.0599, +0.1894] | 0.0002 | 0.05 |
| nlv | -0.0668 | [-0.1126, -0.0287] | 0.0002 | 0.01 |
| fmean | -0.0129 | [-0.0539, +0.0300] | 0.5333 | — |
| d1 | -0.0367 | [-0.0769, +0.0101] | 0.1088 | — |
| d2 | -0.0208 | [-0.0525, +0.0170] | 0.2448 | — |
| d4 | -0.0108 | [-0.0285, +0.0092] | 0.2586 | — |
| d8 | +0.0045 | [-0.0090, +0.0207] | 0.5859 | — |
| nlv16 | -0.0314 | [-0.0690, +0.0001] | 0.0524 | 0.01 |
| closed16 | -0.0006 | [-0.0077, +0.0082] | 0.8175 | — |
| nopen16 | +0.0521 | [-0.0892, +0.2487] | 0.6059 | — |
| kclose | +0.1654 | [-0.1584, +0.4207] | 0.2608 | — |
| switch | +0.4292 | [+0.3697, +0.4900] | 0.0002 | — |

### Heterogeneidad de P-A (θ_i con IC95 dentro de la instancia, solo segunda etapa)

- Bootstrap por familias: θ = -0.1049, IC95 [-0.1917, -0.0194].
- Árbol V1: θ = -0.1106, IC95 [-0.1840, -0.0436]; árbol V2: θ = -0.1234, IC95 [-0.2052, -0.0418]; D = θ_V1 − θ_V2 = +0.0128.
- Sin las dos instancias de mayor |θ_i| (ex5_2_4, abel): θ = -0.0776.
- Fracción de cajas con Δ_b = 0 exacto: 0.468.
- Según el ancho: w_j1>w_j2: θ = -0.1390 (n = 354); w_j1<=w_j2: θ = -0.1066 (n = 975).

| Instancia | Familia | θ_i | IC95 dentro de la instancia |
|---|---|---|---|
| abel | abel | -0.3175 | [-0.3949, -0.2390] |
| dualc1 | dualc1 | -0.2187 | [-0.2623, -0.1778] |
| ex2_1_10 | ex2_1 | -0.1247 | [-0.1796, -0.0761] |
| ex2_1_6 | ex2_1 | -0.0186 | [-0.0549, +0.0155] |
| ex2_1_7 | ex2_1 | -0.1707 | [-0.2326, -0.1136] |
| ex2_1_8 | ex2_1 | -0.2532 | [-0.3254, -0.1851] |
| ex2_1_9 | ex2_1 | -0.1515 | [-0.1971, -0.1084] |
| ex5_2_4 | ex5_2 | -0.4845 | [-0.5792, -0.3900] |
| ex7_2_3 | ex7_2 | +0.2500 | [+0.1646, +0.3366] |
| ex8_4_1 | ex8_4 | -0.0210 | [-0.0311, -0.0116] |
| harker | harker | -0.0488 | [-0.0888, -0.0148] |
| himmel16 | himmel16 | -0.0522 | [-0.0987, -0.0087] |
| meanvar | meanvar | -0.0768 | [-0.1199, -0.0358] |
| prolog | prolog | -0.0394 | [-0.0915, +0.0126] |
| qp2 | qp | -0.1162 | [-0.1890, -0.0477] |
| sambal | sambal | -0.0032 | [-0.0069, -0.0005] |
| ship-1 | ship | -0.1969 | [-0.2392, -0.1550] |
| water-abs | water | -0.0000 | [-0.0000, -0.0000] |

Por familia (media simple de θ_i; instancias):

| Familia | media de θ_i | instancias |
|---|---|---|
| ex5_2 | -0.4845 | 1 |
| abel | -0.3175 | 1 |
| dualc1 | -0.2187 | 1 |
| ship | -0.1969 | 1 |
| ex2_1 | -0.1438 | 5 |
| qp | -0.1162 | 1 |
| meanvar | -0.0768 | 1 |
| himmel16 | -0.0522 | 1 |
| harker | -0.0488 | 1 |
| prolog | -0.0394 | 1 |
| ex8_4 | -0.0210 | 1 |
| sambal | -0.0032 | 1 |
| water | -0.0000 | 1 |
| ex7_2 | +0.2500 | 1 |

Signos de θ_i: 1 positivos, 17 negativos, 0 nulos.

### Heterogeneidad de P-B (θ_i con IC95 dentro de la instancia, solo segunda etapa)

- Bootstrap por familias: θ = +0.0037, IC95 [-0.0033, +0.0140].
- Árbol V1: θ = -0.0023, IC95 [-0.0103, +0.0028]; árbol V2: θ = +0.0063, IC95 [-0.0041, +0.0227]; D = θ_V1 − θ_V2 = -0.0086.
- Sin las dos instancias de mayor |θ_i| (ex7_2_3, ex2_1_7): θ = +0.0003.
- Fracción de cajas con Δ_b = 0 exacto: 0.784.
- Según el ancho: w_j1>w_j2: θ = +0.0061 (n = 354); w_j1<=w_j2: θ = -0.0046 (n = 975).

| Instancia | Familia | θ_i | IC95 dentro de la instancia |
|---|---|---|---|
| abel | abel | -0.0164 | [-0.0265, -0.0072] |
| dualc1 | dualc1 | -0.0016 | [-0.0050, +0.0022] |
| ex2_1_10 | ex2_1 | +0.0053 | [-0.0007, +0.0126] |
| ex2_1_6 | ex2_1 | -0.0031 | [-0.0090, +0.0000] |
| ex2_1_7 | ex2_1 | -0.0211 | [-0.0523, +0.0037] |
| ex2_1_8 | ex2_1 | -0.0032 | [-0.0151, +0.0068] |
| ex2_1_9 | ex2_1 | -0.0029 | [-0.0066, +0.0001] |
| ex5_2_4 | ex5_2 | -0.0000 | [-0.0000, +0.0000] |
| ex7_2_3 | ex7_2 | +0.0481 | [+0.0034, +0.0987] |
| ex8_4_1 | ex8_4 | +0.0160 | [-0.0019, +0.0323] |
| harker | harker | +0.0001 | [-0.0129, +0.0141] |
| himmel16 | himmel16 | +0.0009 | [-0.0040, +0.0066] |
| meanvar | meanvar | -0.0017 | [-0.0044, +0.0005] |
| prolog | prolog | +0.0136 | [+0.0012, +0.0293] |
| qp2 | qp | +0.0012 | [+0.0001, +0.0026] |
| sambal | sambal | -0.0024 | [-0.0065, +0.0016] |
| ship-1 | ship | -0.0005 | [-0.0026, +0.0013] |
| water-abs | water | -0.0000 | [-0.0000, -0.0000] |

Por familia (media simple de θ_i; instancias):

| Familia | media de θ_i | instancias |
|---|---|---|
| abel | -0.0164 | 1 |
| ex2_1 | -0.0050 | 5 |
| sambal | -0.0024 | 1 |
| meanvar | -0.0017 | 1 |
| dualc1 | -0.0016 | 1 |
| ship | -0.0005 | 1 |
| ex5_2 | -0.0000 | 1 |
| water | -0.0000 | 1 |
| harker | +0.0001 | 1 |
| himmel16 | +0.0009 | 1 |
| qp | +0.0012 | 1 |
| prolog | +0.0136 | 1 |
| ex8_4 | +0.0160 | 1 |
| ex7_2 | +0.0481 | 1 |

Signos de θ_i: 7 positivos, 11 negativos, 0 nulos.

crn_var_ratio_L1 (var Δ emparejada / var A/A): 4.876

crn_var_ratio_L2 (var Δ emparejada / var A/A): 1.673

### Estrato Y (secundario)

Pares (instancia, árbol) con ≥ 10 cajas Y con UB: 33; cajas: 625.

| Métrica | θ | IC95 | IC90 | p bootstrap | p cambio de signo | Categoría |
|---|---|---|---|---|---|---|
| P-A | -0.0912 | [-0.1372, -0.0490] | [-0.1285, -0.0552] | 0.0002 | 0.0004 | DESFAVORABLE (|theta| >= SESOI) |
| P-B | -0.0016 | [-0.0089, +0.0047] | [-0.0076, +0.0038] | 0.6865 | 0.5874 | EQUIVALENTE |

Veredicto descriptivo del estrato Y: EQUIVALENTE (desventaja inmediata que no persiste)

### Estrato N (descriptivo)

Cajas 80, con e1 = e2 4.

| Instancia | cajas | media Δd | media Δd16 | media Δd′ |
|---|---|---|---|---|
| ex7_2_3 | 20 | +0.0000 | +0.0464 | +0.0000 |
| launch | 40 | +0.0000 | +0.0000 | +0.0007 |
| water-abs | 20 | -0.0187 | +0.0000 | +0.1914 |

### Cajas sin UB (§11, descriptivo)

Cajas 105; con UB y G ≤ 0 excluidas: 0.

| Instancia | cajas | Δd′ | Δelim | Δ(−log Vrem) | Δd′16 | Δcierre |
|---|---|---|---|---|---|---|
| ex5_2_4 | 1 | +0.1254 | +0.0000 | +0.1169 | -0.0068 | +0.0000 |
| ex5_3_2 | 36 | -0.0470 | +0.0000 | -0.1527 | +0.0000 | +0.0000 |
| himmel16 | 2 | -0.2097 | -0.3750 | -0.0250 | +0.0306 | +0.0000 |
| launch | 40 | +0.0007 | -0.0750 | +0.0059 | +0.0000 | +0.0000 |
| ramsey | 10 | -0.0084 | +0.0875 | -0.0186 | -0.0003 | +0.0000 |
| water-abs | 16 | -0.0001 | +0.0000 | -0.0761 | -0.0001 | +0.0000 |

Exclusiones: {}; pérdidas: {'primary_boxes': 1329, 'lost': 0, 'frac': 0.0, 'whole_pairs_lost': [], 'instances_left': 18, 'stop': False}; parejas con −log Vrem = +∞ (tríos con ambas hijas eliminadas, nivel 1): 7001; máx |G sonda − G plan| = 9.313225746154785e-10.
