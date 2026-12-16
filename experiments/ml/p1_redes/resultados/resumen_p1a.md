# P1a: relajación por instancia en redes embebidas

44 instancias con los brazos both, affine, xtaylor (60 s).

## Resueltas y tiempo por brazo

| brazo   |   resueltas |   tiempo vs both (geo, PAR2) |   nodos vs both (ambas resueltas) |
|:--------|------------:|-----------------------------:|----------------------------------:|
| both    |          42 |                         1    |                              1    |
| affine  |          43 |                         0.84 |                              1.02 |
| xtaylor |          39 |                         3.43 |                              6.05 |

## Techo de elegir la relajación por instancia, según el tamaño

Regret = t(brazo fijo) / t(mejor brazo en esa instancia). PAR2 con timeouts.

### Eje L (fijo: {'d': 2, 'w': 8})

Celdas: tiempo/nodos, o TO.

| función   | tipo   |   L | both      | affine    | xtaylor    | mejor   |   regret both |
|:----------|:-------|----:|:----------|:----------|:-----------|:--------|--------------:|
| styb      | ctr    |   1 | 0.01s/2   | 0.01s/2   | 0.01s/2    | both    |          1    |
| styb      | ctr    |   2 | 0.01s/4   | 0.01s/6   | 0.01s/8    | both    |          1    |
| styb      | ctr    |   3 | 0.02s/8   | 0.02s/8   | 0.05s/76   | affine  |          1.05 |
| styb      | ctr    |   4 | 0.04s/8   | 0.04s/14  | 0.21s/392  | both    |          1    |
| styb      | min    |   1 | 0.01s/12  | 0.01s/12  | 0.01s/26   | both    |          1    |
| styb      | min    |   2 | 0.05s/124 | 0.04s/136 | 0.08s/232  | affine  |          1.09 |
| styb      | min    |   3 | 0.12s/292 | 0.10s/294 | 0.56s/1908 | affine  |          1.15 |
| styb      | min    |   4 | 0.19s/376 | 0.15s/376 | 3.06s/9522 | affine  |          1.25 |
| trid      | ctr    |   1 | 0.01s/2   | 0.01s/2   | 0.01s/4    | both    |          1    |
| trid      | ctr    |   2 | 0.01s/2   | 0.01s/2   | 0.01s/14   | both    |          1    |
| trid      | ctr    |   3 | 0.01s/12  | 0.01s/12  | 0.05s/94   | affine  |          1.3  |
| trid      | ctr    |   4 | 0.02s/14  | 0.01s/14  | 0.10s/134  | affine  |          1.41 |
| trid      | min    |   1 | 0.01s/16  | 0.01s/14  | 0.01s/22   | both    |          1    |
| trid      | min    |   2 | 0.01s/38  | 0.01s/40  | 0.04s/174  | affine  |          1.14 |
| trid      | min    |   3 | 0.04s/92  | 0.03s/92  | 0.23s/906  | affine  |          1.27 |
| trid      | min    |   4 | 0.06s/110 | 0.05s/110 | 0.39s/1148 | affine  |          1.25 |

### Eje w (fijo: {'d': 2, 'L': 2})

Celdas: tiempo/nodos, o TO.

| función   | tipo   |   w | both      | affine    | xtaylor    | mejor   |   regret both |
|:----------|:-------|----:|:----------|:----------|:-----------|:--------|--------------:|
| styb      | ctr    |   4 | 0.02s/10  | 0.02s/8   | 0.02s/10   | affine  |          1.06 |
| styb      | ctr    |   8 | 0.01s/4   | 0.01s/6   | 0.01s/8    | both    |          1    |
| styb      | ctr    |  16 | 0.02s/4   | 0.02s/4   | 0.04s/28   | affine  |          1.02 |
| styb      | ctr    |  32 | 0.08s/4   | 0.08s/4   | 0.13s/22   | affine  |          1    |
| styb      | min    |   4 | 0.01s/0   | 0.01s/0   | 0.01s/0    | both    |          1    |
| styb      | min    |   8 | 0.05s/124 | 0.04s/136 | 0.08s/232  | affine  |          1.09 |
| styb      | min    |  16 | 0.13s/200 | 0.11s/184 | 0.50s/1104 | affine  |          1.2  |
| styb      | min    |  32 | 0.49s/218 | 0.43s/228 | 1.45s/978  | affine  |          1.14 |
| trid      | ctr    |   4 | 0.01s/2   | 0.01s/2   | 0.01s/6    | both    |          1    |
| trid      | ctr    |   8 | 0.01s/2   | 0.01s/2   | 0.01s/14   | both    |          1    |
| trid      | ctr    |  16 | 0.01s/6   | 0.01s/6   | 0.04s/32   | affine  |          1.38 |
| trid      | ctr    |  32 | 0.05s/6   | 0.03s/6   | 0.19s/40   | affine  |          1.52 |
| trid      | min    |   4 | 0.01s/28  | 0.01s/28  | 0.03s/154  | both    |          1    |
| trid      | min    |   8 | 0.01s/38  | 0.01s/40  | 0.04s/174  | affine  |          1.14 |
| trid      | min    |  16 | 0.04s/54  | 0.04s/54  | 0.13s/260  | affine  |          1.24 |
| trid      | min    |  32 | 0.14s/54  | 0.12s/56  | 0.46s/268  | affine  |          1.18 |

### Eje d (fijo: {'L': 2, 'w': 8})

Celdas: tiempo/nodos, o TO.

| función   | tipo   |   d | both         | affine       | xtaylor       | mejor   |   regret both |
|:----------|:-------|----:|:-------------|:-------------|:--------------|:--------|--------------:|
| styb      | ctr    |   2 | 0.01s/4      | 0.01s/6      | 0.01s/8       | both    |          1    |
| styb      | ctr    |   3 | 0.05s/60     | 0.04s/60     | 0.80s/2424    | affine  |          1.22 |
| styb      | ctr    |   4 | 0.03s/26     | 0.02s/24     | 0.11s/174     | affine  |          1.27 |
| styb      | ctr    |   6 | 0.11s/90     | 0.08s/90     | 1.17s/1300    | affine  |          1.35 |
| styb      | ctr    |   8 | 5.10s/4174   | 3.20s/4176   | TO            | affine  |          1.6  |
| styb      | min    |   2 | 0.05s/124    | 0.04s/136    | 0.08s/232     | affine  |          1.09 |
| styb      | min    |   3 | 0.65s/2862   | 0.47s/2870   | 44.42s/246388 | affine  |          1.39 |
| styb      | min    |   4 | 0.65s/1894   | 0.52s/1922   | 7.10s/18574   | affine  |          1.25 |
| styb      | min    |   6 | 45.24s/77780 | 34.57s/78478 | TO            | affine  |          1.31 |
| styb      | min    |   8 | TO           | TO           | TO            | both    |          1    |
| trid      | ctr    |   2 | 0.01s/2      | 0.01s/2      | 0.01s/14      | both    |          1    |
| trid      | ctr    |   3 | 0.01s/12     | 0.01s/12     | 0.04s/60      | affine  |          1.33 |
| trid      | ctr    |   4 | 0.05s/32     | 0.04s/34     | 0.53s/1002    | affine  |          1.27 |
| trid      | ctr    |   6 | 0.01s/2      | 0.01s/2      | 0.04s/24      | affine  |          1.13 |
| trid      | ctr    |   8 | 0.01s/0      | 0.01s/0      | 0.01s/0       | both    |          1    |
| trid      | min    |   2 | 0.01s/38     | 0.01s/40     | 0.04s/174     | affine  |          1.14 |
| trid      | min    |   3 | 0.05s/160    | 0.04s/170    | 0.15s/676     | affine  |          1.27 |
| trid      | min    |   4 | 0.26s/946    | 0.18s/968    | 4.39s/19722   | affine  |          1.45 |
| trid      | min    |   6 | 4.96s/13972  | 3.30s/14044  | TO            | affine  |          1.5  |
| trid      | min    |   8 | TO           | 52.64s/97246 | TO            | affine  |          2.28 |

## Resumen del techo por instancia

- `both` fijo: regret 1.19 en todas; 1.38 en las 11 donde algún brazo tarda > 1 s.
- `affine` fijo: regret 1.00 en todas; 1.00 en las 11 donde algún brazo tarda > 1 s.
- `xtaylor` fijo: regret 4.09 en todas; 11.12 en las 11 donde algún brazo tarda > 1 s.
