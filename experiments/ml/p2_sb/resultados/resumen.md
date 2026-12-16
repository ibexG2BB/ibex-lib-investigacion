# P2: strong branching en la búsqueda completa (275 instancias, 60 s)

## `completo_sb` / `completo_r3`

| conjunto   |   instancias | resueltas (nuevo/base)   | +/−      | PAR2 (nuevo/base)   | tiempo, ambas resueltas   | tiempo, alguna > 1 s        | más rápida/más lenta (>10%, > 1 s)   |   nodos |
|:-----------|-------------:|:-------------------------|:---------|:--------------------|:--------------------------|:----------------------------|:-------------------------------------|--------:|
| todas      |          259 | 209 / 225                | +0 / −16 | 25.2 / 17.2         | 2.81 [2.39, 3.36] (n=209) | 13.92 [9.15, 21.57] (n=42)  | 1 / 40                               |    0.98 |
| suites     |          177 | 133 / 148                | +0 / −15 | 31.9 / 21.6         | 2.89 [2.42, 3.52] (n=133) | 8.60 [5.70, 13.54] (n=26)   | 1 / 24                               |    0.97 |
| familias   |           82 | 76 / 77                  | +0 / −1  | 10.8 / 7.6          | 2.66 [1.93, 3.77] (n=76)  | 30.45 [15.19, 66.10] (n=16) | 0 / 16                               |    1.02 |
| easy       |          101 | 97 / 97                  | +0 / −0  | 5.0 / 4.8           | 2.32 [1.95, 2.76] (n=97)  | 6.76 [2.46, 21.82] (n=8)    | 1 / 6                                |    0.88 |
| medium     |           31 | 25 / 29                  | +0 / −4  | 31.5 / 9.4          | 6.90 [4.96, 9.28] (n=25)  | 7.97 [6.20, 10.62] (n=14)   | 0 / 14                               |    1.26 |
| hard       |            7 | 1 / 7                    | +0 / −6  | 105.2 / 20.8        | nan [nan, nan] (n=1)      | nan [nan, nan] (n=1)        | 0 / 1                                |   10.95 |
| unsolved   |           38 | 10 / 15                  | +0 / −5  | 90.3 / 76.2         | 1.92 [1.09, 4.37] (n=10)  | 9.34 [3.90, 36.10] (n=3)    | 0 / 3                                |    0.96 |

Instancias resueltas por ambos con alguna corrida > 1 s (n=42): nodos 1.14 [0.87, 1.49], tiempo 13.92 [9.14, 22.11], tiempo por nodo 12.22. Menos nodos en 14, más en 18; menos tiempo en 1, más en 40.

Extremos (razón SB / referencia):

| grupo    | instancia    |   nodos |   tiempo |
|:---------|:-------------|--------:|---------:|
| easy     | ship-1       |    0.04 |     0.86 |
| easy     | ex9_2_5      |    0.25 |     1.04 |
| easy     | ex7_2_3      |    0.4  |     4.02 |
| unsolved | ex7_2_9      |    0.61 |     5.79 |
| familias | cadena_12    |    0.66 |     7.88 |
| familias | cadena_15    |    0.66 |    10.87 |
| familias | rastrigin_08 |    3.5  |   571.79 |
| medium   | ex7_3_4bis   |    4.19 |    28.91 |
| familias | rastrigin_10 |    4.8  |   471.35 |
| easy     | m4wd         |    5.26 |    21.39 |
| familias | rastrigin_12 |    7.75 |   371.08 |
| hard     | sambal       |   10.95 |   131.6  |

## `completo_sbcons` / `completo_r3`

| conjunto   |   instancias | resueltas (nuevo/base)   | +/−      | PAR2 (nuevo/base)   | tiempo, ambas resueltas   | tiempo, alguna > 1 s       | más rápida/más lenta (>10%, > 1 s)   |   nodos |
|:-----------|-------------:|:-------------------------|:---------|:--------------------|:--------------------------|:---------------------------|:-------------------------------------|--------:|
| todas      |          259 | 212 / 225                | +0 / −13 | 23.6 / 17.2         | 2.52 [2.21, 2.88] (n=212) | 8.20 [6.43, 10.71] (n=38)  | 0 / 37                               |    0.93 |
| suites     |          177 | 136 / 148                | +0 / −12 | 29.7 / 21.6         | 2.70 [2.33, 3.14] (n=136) | 6.22 [4.89, 7.87] (n=26)   | 0 / 25                               |    0.91 |
| familias   |           82 | 76 / 77                  | +0 / −1  | 10.4 / 7.6          | 2.23 [1.75, 2.89] (n=76)  | 14.89 [9.46, 23.84] (n=12) | 0 / 12                               |    0.96 |
| easy       |          101 | 97 / 97                  | +0 / −0  | 5.0 / 4.8           | 2.21 [1.90, 2.56] (n=97)  | 3.53 [1.87, 6.65] (n=5)    | 0 / 4                                |    0.9  |
| medium     |           31 | 27 / 29                  | +0 / −2  | 23.7 / 9.4          | 5.81 [4.54, 7.33] (n=27)  | 6.65 [5.33, 8.46] (n=16)   | 0 / 16                               |    0.93 |
| hard       |            7 | 2 / 7                    | +0 / −5  | 87.2 / 20.8         | 9.21 [7.39, 11.49] (n=2)  | 9.21 [7.39, 11.49] (n=2)   | 0 / 2                                |    0.78 |
| unsolved   |           38 | 10 / 15                  | +0 / −5  | 89.8 / 76.2         | 1.84 [1.05, 3.86] (n=10)  | 8.69 [3.55, 18.35] (n=3)   | 0 / 3                                |    0.97 |

Instancias resueltas por ambos con alguna corrida > 1 s (n=38): nodos 0.83 [0.73, 0.93], tiempo 8.20 [6.39, 10.79], tiempo por nodo 9.91. Menos nodos en 15, más en 2; menos tiempo en 0, más en 37.

Extremos (razón SB / referencia):

| grupo    | instancia     |   nodos |   tiempo |
|:---------|:--------------|--------:|---------:|
| easy     | ship-1        |    0.2  |     2.28 |
| easy     | ex9_2_5       |    0.25 |     1.05 |
| easy     | ex7_2_3       |    0.39 |     4.42 |
| familias | trid_08       |    0.54 |     4.79 |
| medium   | ex7_3_4bis    |    0.64 |     5.12 |
| hard     | sambal        |    0.67 |    11.49 |
| familias | rastrigin_50  |    1    |    52.48 |
| familias | rosenbrock_30 |    1    |    21.03 |
| medium   | ex7_3_5bis    |    1.02 |     5.27 |
| medium   | ex6_2_8       |    1.03 |     4.35 |
| easy     | ex7_2_3bis    |    1.17 |    10.56 |
| medium   | ex7_3_4       |    2.08 |    17.04 |

