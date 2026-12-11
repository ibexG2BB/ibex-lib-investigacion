# Ablación de componentes (generado por scripts/comparar.py)

Límite 60 s por corrida. Corridas por brazo: {'completo': 275, 'ipopt': 275, 'ipopt_cvx': 275, 'ref': 275, 'relax': 275, 'relax_ipopt': 275}

### Suites benchs/optim (177 instancias) — 'agregar uno' (referencia: ref)

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−      |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:---------|
| ref         | referencia (= ibexopt base)   |         130 |       33.9 | 1.00                    |          1    | +0 / −0  |
| relax       | + X-Taylor/ART + LSmear-lffix |         138 |       28.7 | 0.80 [0.70, 0.91]       |          0.67 | +9 / −1  |
| ipopt       | + Ipopt (cota superior)       |         132 |       32.3 | 0.76 [0.63, 0.94]       |          0.26 | +2 / −0  |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |         139 |       27.6 | 0.68 [0.53, 0.84]       |          0.23 | +9 / −0  |
| relax_ipopt | completo − cota lagrangiana   |         139 |       27.5 | 0.62 [0.50, 0.78]       |          0.18 | +10 / −1 |
| completo    | relax + Ipopt + lagrangiana   |         144 |       23.8 | 0.58 [0.45, 0.74]       |          0.16 | +15 / −1 |

### Suites — 'quitar uno' (referencia: completo)

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−      |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:---------|
| ref         | referencia (= ibexopt base)   |         130 |       33.9 | 1.73 [1.37, 2.24]       |          6.24 | +1 / −15 |
| relax       | + X-Taylor/ART + LSmear-lffix |         138 |       28.7 | 1.41 [1.15, 1.76]       |          4.08 | +2 / −8  |
| ipopt       | + Ipopt (cota superior)       |         132 |       32.3 | 1.33 [1.14, 1.58]       |          1.6  | +2 / −14 |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |         139 |       27.6 | 1.15 [1.03, 1.32]       |          1.4  | +2 / −7  |
| relax_ipopt | completo − cota lagrangiana   |         139 |       27.5 | 1.15 [1.04, 1.30]       |          1.18 | +1 / −6  |
| completo    | relax + Ipopt + lagrangiana   |         144 |       23.8 | 1.00                    |          1    | +0 / −0  |

### Suite easy

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−     |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:--------|
| ref         | referencia (= ibexopt base)   |          95 |        7.2 | 1.00                    |          1    | +0 / −0 |
| relax       | + X-Taylor/ART + LSmear-lffix |          96 |        6   | 0.89 [0.78, 1.00]       |          0.76 | +1 / −0 |
| ipopt       | + Ipopt (cota superior)       |          96 |        6   | 0.87 [0.70, 1.07]       |          0.27 | +1 / −0 |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |          96 |        6   | 0.83 [0.67, 1.03]       |          0.26 | +1 / −0 |
| relax_ipopt | completo − cota lagrangiana   |          97 |        4.8 | 0.77 [0.62, 0.97]       |          0.2  | +2 / −0 |
| completo    | relax + Ipopt + lagrangiana   |          97 |        4.8 | 0.77 [0.62, 0.96]       |          0.2  | +2 / −0 |

### Suite medium

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−     |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:--------|
| ref         | referencia (= ibexopt base)   |          26 |       25.3 | 1.00                    |          1    | +0 / −0 |
| relax       | + X-Taylor/ART + LSmear-lffix |          29 |       11.3 | 0.55 [0.33, 0.87]       |          0.44 | +3 / −0 |
| ipopt       | + Ipopt (cota superior)       |          26 |       24.7 | 0.54 [0.27, 0.93]       |          0.23 | +0 / −0 |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |          26 |       23.3 | 0.47 [0.25, 0.78]       |          0.2  | +0 / −0 |
| relax_ipopt | completo − cota lagrangiana   |          29 |       10.7 | 0.31 [0.15, 0.58]       |          0.11 | +3 / −0 |
| completo    | relax + Ipopt + lagrangiana   |          29 |       10.2 | 0.28 [0.14, 0.53]       |          0.1  | +3 / −0 |

### Suite hard

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−     |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:--------|
| ref         | referencia (= ibexopt base)   |           2 |       91.7 | 1.00                    |          1    | +0 / −0 |
| relax       | + X-Taylor/ART + LSmear-lffix |           5 |       56.9 | 0.47 [0.40, 0.54]       |          0.32 | +3 / −0 |
| ipopt       | + Ipopt (cota superior)       |           2 |       90.8 | 0.73 [0.61, 0.87]       |          0.64 | +0 / −0 |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |           3 |       74.7 | 0.87 [0.72, 1.05]       |          0.64 | +1 / −0 |
| relax_ipopt | completo − cota lagrangiana   |           5 |       53.2 | 0.45 [0.40, 0.51]       |          0.26 | +3 / −0 |
| completo    | relax + Ipopt + lagrangiana   |           4 |       57.8 | 0.47 [0.41, 0.53]       |          0.26 | +2 / −0 |

### Suite unsolved

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−     |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:--------|
| ref         | referencia (= ibexopt base)   |           7 |      101.1 | 1.00                    |          1    | +0 / −0 |
| relax       | + X-Taylor/ART + LSmear-lffix |           8 |       98.1 | 0.96 [0.78, 1.19]       |          0.77 | +2 / −1 |
| ipopt       | + Ipopt (cota superior)       |           8 |       97.4 | 0.50 [0.39, 0.63]       |          0.19 | +1 / −0 |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |          14 |       79.8 | 0.15 [0.03, 0.53]       |          0.04 | +7 / −0 |
| relax_ipopt | completo − cota lagrangiana   |           8 |       96.8 | 0.44 [0.31, 0.63]       |          0.12 | +2 / −1 |
| completo    | relax + Ipopt + lagrangiana   |          14 |       78.9 | 0.13 [0.03, 0.54]       |          0.02 | +8 / −1 |

![perfil_suites](../figuras/perfil_suites.png)

### Familias escalables (todas las corridas)

| brazo       | descripción                   |   resueltas |   PAR2 (s) | razón tiempo [IC 95%]   |   razón nodos | +/−      |
|:------------|:------------------------------|------------:|-----------:|:------------------------|--------------:|:---------|
| ref         | referencia (= ibexopt base)   |          61 |       47.7 | 1.00                    |          1    | +0 / −0  |
| relax       | + X-Taylor/ART + LSmear-lffix |          61 |       45.9 | 0.70 [0.58, 0.81]       |          0.71 | +1 / −1  |
| ipopt       | + Ipopt (cota superior)       |          61 |       46.8 | 0.57 [0.44, 0.72]       |          0.19 | +0 / −0  |
| ipopt_cvx   | + Ipopt + cota lagrangiana    |          77 |       26.5 | 0.30 [0.18, 0.47]       |          0.07 | +16 / −0 |
| relax_ipopt | completo − cota lagrangiana   |          63 |       43.7 | 0.37 [0.27, 0.50]       |          0.12 | +2 / −0  |
| completo    | relax + Ipopt + lagrangiana   |          77 |       26.1 | 0.28 [0.17, 0.43]       |          0.06 | +16 / −0 |

### Familias escalables: mayor n resuelto en el límite (factor de nodos por variable)

| familia    | ref         | relax       | ipopt       | ipopt_cvx   | relax_ipopt   | completo    |
|:-----------|:------------|:------------|:------------|:------------|:--------------|:------------|
| bola       | n≤8 (×5.1)  | n≤10 (×2.8) | n≤8 (×5.4)  | n≤50 (×nan) | n≤10 (×3.5)   | n≤50 (×nan) |
| cadena     | n≤20 (×1.5) | n≤15 (×1.5) | n≤20 (×1.6) | n≤20 (×1.6) | n≤20 (×1.6)   | n≤20 (×1.6) |
| esfera_eq  | n≤8 (×4.7)  | n≤8 (×2.9)  | n≤8 (×5.4)  | n≤50 (×nan) | n≤10 (×4.1)   | n≤50 (×nan) |
| rastrigin  | n≤50 (×1.1) | n≤50 (×1.1) | n≤50 (×1.1) | n≤50 (×1.1) | n≤50 (×1.1)   | n≤50 (×1.1) |
| rosenbrock | n≤50 (×1.1) | n≤50 (×1.1) | n≤50 (×nan) | n≤50 (×nan) | n≤50 (×nan)   | n≤50 (×nan) |
| styblinski | n≤6 (×7.0)  | n≤6 (×6.0)  | n≤6 (×7.4)  | n≤6 (×7.4)  | n≤6 (×5.6)    | n≤6 (×5.6)  |
| trid       | n≤8 (×4.2)  | n≤8 (×3.5)  | n≤8 (×4.3)  | n≤8 (×4.3)  | n≤8 (×3.6)    | n≤8 (×3.6)  |

![familias](../figuras/familias_nodos.png)

<details><summary>Nodos por instancia de familia (TO = timeout, – = omitida)</summary>

| instancia     | ref   | relax   | ipopt   | ipopt_cvx   | relax_ipopt   | completo   |
|:--------------|:------|:--------|:--------|:------------|:--------------|:-----------|
| bola_02       | 4     | 4       | 2       | 0           | 2             | 0          |
| bola_03       | 16    | 20      | 6       | 0           | 2             | 0          |
| bola_04       | 86    | 32      | 48      | 0           | 8             | 0          |
| bola_05       | 484   | 114     | 318     | 0           | 22            | 0          |
| bola_06       | 2748  | 364     | 1522    | 0           | 134           | 0          |
| bola_08       | 51160 | 3422    | 29590   | 0           | 1728          | 0          |
| bola_10       | TO    | 18444   | TO      | 0           | 9606          | 0          |
| bola_12       | TO    | TO      | TO      | 0           | TO            | 0          |
| bola_15       | –     | TO      | –       | 0           | TO            | 0          |
| bola_20       | –     | –       | –       | 0           | –             | 0          |
| bola_25       | –     | –       | –       | 0           | –             | 0          |
| bola_30       | –     | –       | –       | 0           | –             | 0          |
| bola_40       | –     | –       | –       | 0           | –             | 0          |
| bola_50       | –     | –       | –       | 0           | –             | 0          |
| cadena_02     | 18    | 18      | 2       | 2           | 2             | 2          |
| cadena_03     | 12    | 12      | 2       | 2           | 2             | 2          |
| cadena_04     | 28    | 28      | 2       | 2           | 2             | 2          |
| cadena_05     | 32    | 32      | 2       | 2           | 2             | 2          |
| cadena_06     | 60    | 60      | 6       | 6           | 6             | 6          |
| cadena_08     | 112   | 134     | 32      | 32          | 22            | 22         |
| cadena_10     | 488   | 482     | 50      | 50          | 58            | 58         |
| cadena_12     | 374   | 452     | 146     | 146         | 148           | 148        |
| cadena_15     | 2032  | 2268    | 472     | 472         | 476           | 476        |
| cadena_20     | 18986 | TO      | 4352    | 4352        | 4324          | 4324       |
| cadena_25     | TO    | TO      | TO      | TO          | TO            | TO         |
| cadena_30     | TO    | –       | TO      | TO          | TO            | TO         |
| esfera_eq_02  | 10    | 10      | 2       | 0           | 2             | 0          |
| esfera_eq_03  | 24    | 24      | 8       | 0           | 2             | 0          |
| esfera_eq_04  | 132   | 20      | 46      | 0           | 4             | 0          |
| esfera_eq_05  | 346   | 110     | 274     | 0           | 22            | 0          |
| esfera_eq_06  | 3232  | 246     | 1444    | 0           | 124           | 0          |
| esfera_eq_08  | 55998 | 3674    | 35862   | 0           | 1444          | 0          |
| esfera_eq_10  | TO    | TO      | TO      | 0           | 28524         | 0          |
| esfera_eq_12  | TO    | TO      | TO      | 0           | TO            | 0          |
| esfera_eq_15  | –     | –       | –       | 0           | TO            | 0          |
| esfera_eq_20  | –     | –       | –       | 0           | –             | 0          |
| esfera_eq_25  | –     | –       | –       | 0           | –             | 0          |
| esfera_eq_30  | –     | –       | –       | 0           | –             | 0          |
| esfera_eq_40  | –     | –       | –       | 0           | –             | 0          |
| esfera_eq_50  | –     | –       | –       | 0           | –             | 0          |
| rastrigin_02  | 8     | 8       | 6       | 6           | 6             | 6          |
| rastrigin_03  | 6     | 6       | 10      | 10          | 10            | 10         |
| rastrigin_04  | 16    | 16      | 8       | 8           | 8             | 8          |
| rastrigin_05  | 20    | 20      | 12      | 12          | 12            | 12         |
| rastrigin_06  | 24    | 24      | 12      | 12          | 12            | 12         |
| rastrigin_08  | 32    | 32      | 16      | 16          | 16            | 16         |
| rastrigin_10  | 40    | 40      | 20      | 20          | 20            | 20         |
| rastrigin_12  | 48    | 48      | 24      | 24          | 24            | 24         |
| rastrigin_15  | 60    | 60      | 30      | 30          | 30            | 30         |
| rastrigin_20  | 80    | 80      | 40      | 40          | 40            | 40         |
| rastrigin_25  | 100   | 100     | 50      | 50          | 50            | 50         |
| rastrigin_30  | 122   | 122     | 60      | 60          | 60            | 60         |
| rastrigin_40  | 162   | 162     | 80      | 80          | 80            | 80         |
| rastrigin_50  | 204   | 204     | 100     | 100         | 100           | 100        |
| rosenbrock_02 | 26    | 26      | 0       | 0           | 0             | 0          |
| rosenbrock_03 | 28    | 28      | 0       | 0           | 0             | 0          |
| rosenbrock_04 | 44    | 44      | 12      | 12          | 12            | 12         |
| rosenbrock_05 | 62    | 62      | 0       | 0           | 0             | 0          |
| rosenbrock_06 | 76    | 76      | 0       | 0           | 0             | 0          |
| rosenbrock_08 | 102   | 102     | 0       | 0           | 0             | 0          |
| rosenbrock_10 | 130   | 130     | 0       | 0           | 0             | 0          |
| rosenbrock_12 | 154   | 154     | 0       | 0           | 0             | 0          |
| rosenbrock_15 | 192   | 192     | 0       | 0           | 0             | 0          |
| rosenbrock_20 | 252   | 252     | 0       | 0           | 0             | 0          |
| rosenbrock_25 | 398   | 398     | 0       | 0           | 0             | 0          |
| rosenbrock_30 | 478   | 478     | 12      | 12          | 12            | 12         |
| rosenbrock_40 | 664   | 664     | 0       | 0           | 0             | 0          |
| rosenbrock_50 | 936   | 936     | 0       | 0           | 0             | 0          |
| styblinski_02 | 12    | 12      | 12      | 12          | 12            | 12         |
| styblinski_03 | 274   | 166     | 274     | 274         | 180           | 180        |
| styblinski_04 | 1796  | 1080    | 1160    | 1160        | 1084          | 1084       |
| styblinski_05 | 10842 | 5464    | 11246   | 11246       | 5748          | 5748       |
| styblinski_06 | 99742 | 37220   | 102324  | 102324      | 33088         | 33088      |
| styblinski_08 | TO    | TO      | TO      | TO          | TO            | TO         |
| styblinski_10 | TO    | TO      | TO      | TO          | TO            | TO         |
| trid_02       | 16    | 14      | 14      | 14          | 10            | 10         |
| trid_03       | 52    | 42      | 44      | 44          | 36            | 36         |
| trid_04       | 218   | 154     | 206     | 206         | 140           | 140        |
| trid_05       | 890   | 582     | 792     | 792         | 502           | 502        |
| trid_06       | 4096  | 1880    | 3926    | 3926        | 1818          | 1818       |
| trid_08       | 64326 | 23212   | 61038   | 61038       | 22178         | 22178      |
| trid_10       | TO    | TO      | TO      | TO          | TO            | TO         |
| trid_12       | TO    | TO      | TO      | TO          | TO            | TO         |

</details>

### Los dos modos de falla de la base

**sin punto factible en la referencia (UB = +∞)** (12 instancias)

| brazo       |   resueltas |   con UB finito |
|:------------|------------:|----------------:|
| ref         |           0 |               0 |
| relax       |           0 |               1 |
| ipopt       |           1 |              10 |
| ipopt_cvx   |           1 |              10 |
| relax_ipopt |           0 |              10 |
| completo    |           0 |              10 |

**con UB finito pero brecha abierta en la referencia** (32 instancias)

| brazo       |   resueltas |   con UB finito |
|:------------|------------:|----------------:|
| ref         |           0 |              32 |
| relax       |           9 |              31 |
| ipopt       |           1 |              31 |
| ipopt_cvx   |           8 |              31 |
| relax_ipopt |          10 |              32 |
| completo    |          15 |              32 |

### Rigor

- Familias con f* conocido: 341/341 corridas resueltas encierran f* (UB con holgura ε_h·|f*| en instancias con igualdades; 41 corridas usan esa holgura, todas con UB ≥ óptimo del problema relajado).

- Instancias donde los intervalos [LB, UB] de dos brazos **no** se intersectan: 0.

- Instancias con algún estado infactible / no acotada / sin punto factible:

| instancia   | completo   | ipopt      | ipopt_cvx   | ref        | relax      | relax_ipopt   |
|:------------|:-----------|:-----------|:------------|:-----------|:-----------|:--------------|
| ex7_3_6     | infactible | infactible | infactible  | infactible | infactible | infactible    |
