# P1c: margen por nodo de la bisección

| conjunto         |   instancias informativas |   nodos informativos |   regret guard (geo entre inst.) |   regret lsmear (geo entre inst.) |
|:-----------------|--------------------------:|---------------------:|---------------------------------:|----------------------------------:|
| redes            |                        12 |                  171 |                             1.09 |                              1.09 |
| coconut (fase 0) |                        11 |                  113 |                             1.91 |                              1.95 |

Referencia del estudio original de `ml-branching` (45 instancias COCONUT): regret guard 1.58, lsmear 1.54.

## redes

| instancia          |   nodos inf. |   sin informar |   candidatos (mediana) |   regret guard |   regret lsmear | lsmear elige el mejor   |   peor/mejor (mediana) |
|:-------------------|-------------:|---------------:|-----------------------:|---------------:|----------------:|:------------------------|-----------------------:|
| styb_ctr_d3_L2_w8  |            3 |              0 |                      4 |           1.26 |            1.26 | 33%                     |                   2    |
| styb_ctr_d6_L2_w8  |            5 |              0 |                      7 |           1.08 |            1.08 | 80%                     |                   2    |
| styb_ctr_d8_L2_w8  |           18 |              2 |                      9 |           1.05 |            1.05 | 67%                     |                   1.68 |
| styb_min_d2_L2_w32 |           20 |              0 |                      2 |           1.07 |            1.07 | 79%                     |                   1    |
| styb_min_d2_L4_w8  |           20 |              0 |                      2 |           1.04 |            1.04 | 90%                     |                   1    |
| styb_min_d3_L2_w8  |           18 |              2 |                      3 |           1.03 |            1.03 | 78%                     |                   1.11 |
| styb_min_d4_L2_w8  |           18 |              2 |                      4 |           1.16 |            1.16 | 50%                     |                   1.27 |
| styb_min_d6_L2_w8  |           12 |              8 |                      6 |           1.2  |            1.2  | 25%                     |                   1.39 |
| trid_ctr_d4_L2_w8  |            2 |              0 |                      5 |           1    |            1    | 100%                    |                   1.75 |
| trid_min_d3_L2_w8  |           18 |              0 |                      3 |           1.06 |            1.06 | 76%                     |                   1    |
| trid_min_d4_L2_w8  |           19 |              1 |                      4 |           1.01 |            1.01 | 89%                     |                   1.12 |
| trid_min_d6_L2_w8  |           18 |              2 |                      6 |           1.1  |            1.1  | 67%                     |                   1.22 |

## coconut (fase 0)

| instancia   |   nodos inf. |   sin informar |   candidatos (mediana) |   regret guard |   regret lsmear | lsmear elige el mejor   |   peor/mejor (mediana) |
|:------------|-------------:|---------------:|-----------------------:|---------------:|----------------:|:------------------------|-----------------------:|
| batch       |            2 |              0 |                     47 |           1.22 |            1.22 | 50%                     |                   2.5  |
| chenery-1   |            1 |              0 |                     44 |          35.71 |           35.71 | 0%                      |                  35.71 |
| dnieper     |           14 |              0 |                     57 |           2.52 |            2.52 | 36%                     |                  40.5  |
| eigencco    |            0 |              5 |                    nan |         nan    |          nan    | nan                     |                 nan    |
| eigmaxc     |           20 |              0 |                     22 |           2.43 |            2.43 | 5%                      |                   8.25 |
| ex5_4_4     |           19 |              1 |                     27 |           1.4  |            1.4  | 37%                     |                   3    |
| ex7_3_4     |           19 |              1 |                     12 |           1.73 |            1.2  | 26%                     |                   3.53 |
| ex8_2_4     |            2 |              0 |                     55 |           1.09 |          nan    | nan%                    |                   1.09 |
| himmel16    |           19 |              1 |                     16 |           1.29 |            1.29 | 26%                     |                   2.5  |
| hs099       |           11 |              0 |                     20 |           1.23 |            1.23 | 45%                     |                   2.2  |
| launch      |            1 |              0 |                     39 |           1    |            1    | 100%                    |                   1    |
| srcpm       |            5 |              0 |                     39 |           1.12 |            1.12 | 60%                     |                   3    |

