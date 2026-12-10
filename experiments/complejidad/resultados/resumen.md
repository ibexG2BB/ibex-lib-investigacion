# Resumen automático de corridas (generado por scripts/analizar.py)

## A. Suites del repositorio (`benchs/optim`), límite 60 s

| suite    |   instancias |   resueltas | % resueltas   |   timeout |   otros |   n medio |   n máx |   t geo (s, resueltas) |   nodos mediana (resueltas) |
|:---------|-------------:|------------:|:--------------|----------:|--------:|----------:|--------:|-----------------------:|----------------------------:|
| easy     |          101 |          96 | 95%           |         1 |       4 |       6.3 |      20 |                  0.009 |                          23 |
| medium   |           31 |          29 | 94%           |         0 |       2 |       9.9 |      38 |                  1.626 |                        2782 |
| hard     |            7 |           2 | 29%           |         5 |       0 |      10.4 |      15 |                  9.416 |                        9340 |
| unsolved |           38 |           8 | 21%           |        30 |       0 |      31.4 |      62 |                  4.197 |                        1659 |

Corridas que no terminan ni en éxito ni en timeout:

| grupo   | instancia      | estado       |   nvar |   nctr |      cpu |
|:--------|:---------------|:-------------|-------:|-------:|---------:|
| easy    | ex8_4inf-1     | no_acotada   |      2 |      2 | 0.040467 |
| easy    | ex8_5_6-1      | no_acotada   |      6 |      4 | 0.335663 |
| easy    | test_infinity1 | no_acotada   |      2 |      2 | 0.040187 |
| easy    | ex7_3_6        | infactible   |     17 |     17 | 1e-06    |
| medium  | like-1         | no_acotada   |      9 |      3 | 0.592467 |
| medium  | like           | sin_factible |      9 |      3 | 1.7433   |

### Tasa de éxito según el número de variables (todas las suites)

| n variables   |   instancias |   resueltas |   % resueltas |   t geo (s) |   nodos mediana |
|:--------------|-------------:|------------:|--------------:|------------:|----------------:|
| 1-5           |           66 |          62 |            94 |       0.025 |              46 |
| 6-10          |           53 |          46 |            87 |       0.034 |              34 |
| 11-20         |           27 |          18 |            67 |       0.101 |              50 |
| 21-50         |           27 |           8 |            30 |       2.229 |             364 |
| >50           |            4 |           1 |            25 |       2.065 |            2926 |

### Igualdades vs. sólo desigualdades

| tiene_eq       |   instancias |   resueltas |   n_medio |   % resueltas |
|:---------------|-------------:|------------:|----------:|--------------:|
| con igualdades |          111 |          78 |      15.9 |            70 |
| sin igualdades |           66 |          57 |       6.7 |            86 |

### Instancias no resueltas en el límite

| grupo    | instancia      |   nvar |   nctr |   neq |   dag | estado       |                lb |                ub |   nodos |
|:---------|:---------------|-------:|-------:|------:|------:|:-------------|------------------:|------------------:|--------:|
| easy     | ex8_4inf-1     |      2 |      2 |     0 |    15 | no_acotada   |    -inf           |     -1.79769e+308 |    2312 |
| easy     | test_infinity1 |      2 |      2 |     0 |    15 | no_acotada   |    -inf           |     -1.79769e+308 |    2312 |
| unsolved | ex8_1_3        |      2 |      2 |     0 |    64 | timeout      |      -2.47189e+12 |    600            |  318070 |
| unsolved | least          |      3 |      0 |     0 |    61 | timeout      |       0           |  14984.4          |  225804 |
| hard     | ex6_2_10       |      6 |      3 |     3 |   397 | timeout      |      -4.16837     |     -3.05181      |   92452 |
| easy     | ex8_5_6-1      |      6 |      4 |     4 |   123 | no_acotada   |    -inf           |      0.24832      |    1096 |
| easy     | ex7_2_3        |      8 |      6 |     0 |    83 | timeout      |    4851.26        |   7267.8          |  278984 |
| medium   | like           |      9 |      3 |     1 |  1247 | sin_factible |    -inf           |    inf            |    2632 |
| unsolved | ex6_2_5        |      9 |      3 |     3 |   520 | timeout      |  -14520.5         |    -70.5186       |   73256 |
| unsolved | ex6_2_7        |      9 |      3 |     3 |   702 | timeout      |    -142.625       |     -0.156684     |   60616 |
| medium   | like-1         |      9 |      3 |     1 |  1247 | no_acotada   |    -inf           |   2193.19         |    2620 |
| hard     | chembis        |     11 |      4 |     4 |   111 | timeout      |     -62.4623      |    -47.6581       |   77290 |
| hard     | chem-1         |     11 |      4 |     4 |   118 | timeout      |     -71.5654      |    -47.6521       |   74236 |
| hard     | chem           |     11 |      4 |     4 |   118 | timeout      |     -71.5831      |    -47.6521       |   73558 |
| unsolved | ex8_4_1bis     |     13 |     19 |     0 |   196 | timeout      |       0.270234    |      0.642384     |   98126 |
| hard     | sambal         |     15 |      8 |     8 |   151 | timeout      |       3.12091     |      4.05094      |   28192 |
| unsolved | ex8_4_2bis     |     15 |     21 |     0 |   388 | timeout      |       0           |      0.539594     |   60726 |
| easy     | ex7_3_6        |     17 |     17 |    10 |   819 | infactible   |     nan           |    nan            |       0 |
| unsolved | prolog         |     20 |     22 |     0 |   366 | timeout      | -214114           |      2.25446e-06  |   14806 |
| unsolved | harker         |     20 |      7 |     7 |   203 | timeout      |   -2629.36        |   -918.092        |   33060 |
| unsolved | ex8_4_1        |     22 |     10 |    10 |   152 | timeout      |       0.0792136   |      0.666703     |   23378 |
| unsolved | ex8_4_2        |     24 |     10 |    10 |   216 | timeout      |       0           |      1.11765      |   16726 |
| unsolved | ex8_6_2        |     24 |     24 |     0 |   986 | timeout      |     -45           |    -24.6684       |   47074 |
| unsolved | abelbis        |     28 |     14 |    14 |   426 | timeout      |      -1.9239e+16  |      3.96587e+14  |   32250 |
| unsolved | abelter-1      |     28 |     14 |    14 |   398 | timeout      |      60.5722      |    248.216        |   20376 |
| unsolved | abel           |     28 |     14 |    14 |   454 | timeout      |      -2.676e+06   | 232161            |   22768 |
| unsolved | abelbis-1      |     28 |     14 |    14 |   426 | timeout      |  -47411.2         |    333.693        |    6572 |
| unsolved | ex5_2_5        |     32 |     19 |     3 |   759 | timeout      |  -13986.3         |  -3214.2          |   16994 |
| unsolved | water1         |     41 |     25 |    25 |   426 | timeout      |     628.329       |    inf            |    7312 |
| unsolved | water-abs      |     41 |     25 |    25 |   412 | timeout      |     379.109       |   2387.64         |    6414 |
| unsolved | water1-abs     |     41 |     25 |    25 |   412 | timeout      |     145.416       |    inf            |    6358 |
| unsolved | water          |     41 |     25 |    25 |   426 | timeout      |     629.267       |    inf            |    7608 |
| unsolved | ex8_4_8        |     42 |     30 |    30 |   514 | timeout      |       1.56394e-24 |    inf            |    5878 |
| unsolved | pollut         |     42 |      8 |     2 |   617 | timeout      |      -5.69392e+06 |     -5.35317e+06  |   11998 |
| unsolved | chenery-1      |     43 |     39 |    30 |   402 | timeout      |   -1273.48        |    inf            |    6464 |
| unsolved | chenery        |     43 |     38 |    32 |   396 | timeout      |   -1310.94        |    inf            |    7818 |
| unsolved | qp1-1          |     50 |      2 |     1 | 10294 | timeout      |      -6.60526     |      0.0405509    |    1198 |
| unsolved | qp1            |     50 |      2 |     1 | 10294 | timeout      |      -6.61306     |      0.0364466    |    1162 |
| unsolved | qp2            |     50 |      2 |     1 |  5394 | timeout      |      -4.87919     |      0.0416719    |    2690 |
| unsolved | chakra         |     60 |     41 |    41 |   531 | timeout      |    -214.991       |    inf            |    3342 |
| unsolved | chakra-1       |     60 |     41 |    41 |   531 | timeout      |    -212.972       |    inf            |    3772 |
| unsolved | ex5_3_3        |     62 |     53 |    53 |   454 | timeout      |       2.21125     |    inf            |    4058 |

![suites](../figuras/suites_tiempo_vs_n.png)

## B. Familias escalables, límite 60 s

**Rigor:** 51/51 corridas resueltas con óptimo conocido encierran f* en [LB, UB].

| familia    |   n máx resuelto |   primer n no resuelto |   t (s) en n máx |   nodos en n máx |   factor nodos por +1 var |   exponente polinomial |
|:-----------|-----------------:|-----------------------:|-----------------:|-----------------:|--------------------------:|-----------------------:|
| bola       |                8 |                     10 |            29.74 |            51160 |                      5.07 |                    8.3 |
| cadena     |               20 |                     25 |            41.01 |            18986 |                      1.51 |                    3.6 |
| esfera_eq  |                8 |                     10 |            35.78 |            55998 |                      4.75 |                    7.9 |
| rastrigin  |               50 |                        |             0.7  |              204 |                      1.06 |                    1.1 |
| rosenbrock |               50 |                        |             2.22 |              936 |                      1.07 |                    1.2 |
| styblinski |                6 |                      8 |            22.04 |            99742 |                      7.02 |                    8.3 |
| trid       |                8 |                     10 |            15.2  |            64326 |                      4.17 |                    7.2 |

*factor nodos por +1 var*: 10^pendiente del ajuste log10(nodos) ~ n (≈1 indica crecimiento sub-exponencial); *exponente polinomial*: pendiente de log(nodos) ~ log(n).

### Tiempo CPU (s) por familia y tamaño (TO = timeout, – = omitida tras 2 TO)

|   n | bola   | cadena   | esfera_eq   |   rastrigin |   rosenbrock | styblinski   | trid   |
|----:|:-------|:---------|:------------|------------:|-------------:|:-------------|:-------|
|   2 | 0.00   | 0.00     | 0.00        |        0    |         0    | 0.00         | 0.00   |
|   3 | 0.01   | 0.00     | 0.01        |        0    |         0    | 0.03         | 0.00   |
|   4 | 0.03   | 0.01     | 0.05        |        0    |         0.01 | 0.25         | 0.03   |
|   5 | 0.22   | 0.01     | 0.16        |        0    |         0.01 | 1.98         | 0.14   |
|   6 | 1.33   | 0.04     | 1.69        |        0.01 |         0.02 | 22.04        | 0.71   |
|   8 | 29.74  | 0.08     | 35.78       |        0.01 |         0.03 | TO           | 15.20  |
|  10 | TO     | 0.50     | TO          |        0.02 |         0.04 | TO           | TO     |
|  12 | TO     | 0.43     | TO          |        0.02 |         0.06 | –            | TO     |
|  15 | –      | 3.06     | –           |        0.04 |         0.1  | –            | –      |
|  20 | –      | 41.01    | –           |        0.07 |         0.19 | –            | –      |
|  25 | –      | TO       | –           |        0.11 |         0.4  | –            | –      |
|  30 | –      | TO       | –           |        0.18 |         0.53 | –            | –      |
|  40 | –      | –        | –           |        0.38 |         1.1  | –            | –      |
|  50 | –      | –        | –           |        0.7  |         2.22 | –            | –      |

![familias](../figuras/familias_escalabilidad.png)

## C. Sensibilidad a la precisión pedida (`-r`, con `-a` igual)

Nodos por precisión relativa pedida:

|    eps |   bola_06 |   cadena_12 |   esfera_eq_06 |   rosenbrock_20 |   styblinski_05 |   trid_06 |
|-------:|----------:|------------:|---------------:|----------------:|----------------:|----------:|
| 0.1    |       174 |         432 |             78 |             136 |            7582 |      3990 |
| 0.01   |      1262 |         630 |           1286 |             152 |           11074 |      4024 |
| 0.001  |      2748 |         374 |           3232 |             164 |           10842 |      4096 |
| 0.0001 |      4948 |         436 |           4422 |             176 |           11322 |      4186 |
| 1e-06  |      8118 |         646 |           7486 |             214 |           12778 |      4346 |
| 1e-08  |     11794 |         646 |          10874 |             246 |           13238 |      4544 |

![precision](../figuras/precision.png)
