# Confirmación: relajación afín sola contra X-Taylor + afín (275 instancias, 60 s)

## Determinismo y corridas anteriores

- `completo_r2` vs `completo` (antigua): mismo estado 271/275; mismos nodos 219/221 resueltas por ambas; razón de tiempo 0.81 [0.78, 0.83].
- `relax_r2` vs `relax` (antigua): mismo estado 269/275; mismos nodos 199/199 resueltas por ambas; razón de tiempo 0.79 [0.77, 0.82].

## `--relax affine` frente a `--relax both`

| par                               | conjunto   |   instancias | resueltas (nuevo/base)   | +/−     | PAR2 (nuevo/base)   | tiempo, ambas resueltas   | tiempo, alguna > 1 s     | más rápida/más lenta (>10%, > 1 s)   |   nodos |
|:----------------------------------|:-----------|-------------:|:-------------------------|:--------|:--------------------|:--------------------------|:-------------------------|:-------------------------------------|--------:|
| `completo_affine` / `completo_r2` | todas      |          260 | 223 / 225                | +0 / −2 | 18.2 / 17.7         | 1.04 [1.00, 1.09] (n=223) | 0.94 [0.81, 1.12] (n=31) | 18 / 5                               |    1.19 |
| `completo_affine` / `completo_r2` | suites     |          177 | 146 / 148                | +0 / −2 | 22.3 / 21.7         | 1.02 [0.97, 1.07] (n=146) | 0.88 [0.81, 0.95] (n=26) | 15 / 3                               |    1.26 |
| `completo_affine` / `completo_r2` | familias   |           83 | 77 / 77                  | +0 / −0 | 9.6 / 9.0           | 1.08 [0.99, 1.19] (n=77)  | 1.36 [0.60, 3.17] (n=5)  | 3 / 2                                |    1.08 |
| `relax_affine` / `relax_r2`       | todas      |          250 | 202 / 203                | +1 / −2 | 24.8 / 24.6         | 0.90 [0.86, 0.95] (n=201) | 0.86 [0.76, 1.01] (n=39) | 24 / 9                               |    1.15 |
| `relax_affine` / `relax_r2`       | suites     |          177 | 139 / 140                | +0 / −1 | 27.4 / 27.3         | 0.90 [0.85, 0.96] (n=139) | 0.83 [0.72, 0.97] (n=29) | 18 / 6                               |    1.18 |
| `relax_affine` / `relax_r2`       | familias   |           73 | 63 / 63                  | +1 / −1 | 18.3 / 18.2         | 0.90 [0.84, 0.97] (n=62)  | 0.98 [0.75, 1.37] (n=10) | 6 / 3                                |    1.09 |

### Por suite, con Ipopt y cota

| suite    |   instancias | resueltas (nuevo/base)   | +/−     | PAR2 (nuevo/base)   | tiempo, ambas resueltas   | tiempo, alguna > 1 s     | más rápida/más lenta (>10%, > 1 s)   |   nodos |
|:---------|-------------:|:-------------------------|:--------|:--------------------|:--------------------------|:-------------------------|:-------------------------------------|--------:|
| easy     |          101 | 97 / 97                  | +0 / −0 | 4.8 / 4.8           | 1.06 [1.00, 1.13] (n=97)  | 0.89 [0.76, 1.01] (n=3)  | 1 / 0                                |    1.25 |
| medium   |           31 | 29 / 29                  | +0 / −0 | 9.4 / 9.5           | 0.97 [0.89, 1.08] (n=29)  | 0.94 [0.85, 1.04] (n=12) | 6 / 1                                |    1.44 |
| hard     |            7 | 7 / 7                    | +0 / −0 | 16.6 / 22.3         | 0.94 [0.74, 1.23] (n=7)   | 0.85 [0.69, 1.06] (n=6)  | 4 / 2                                |    1.1  |
| unsolved |           38 | 13 / 15                  | +0 / −2 | 80.2 / 76.4         | 0.88 [0.77, 1.00] (n=13)  | 0.77 [0.63, 0.94] (n=5)  | 4 / 0                                |    1.04 |

### Instancias que cambian de estado (`completo_affine` / `completo_r2`)

| grupo    | instancia   | affine       | both          |
|:---------|:------------|:-------------|:--------------|
| unsolved | chenery-1   | timeout 60.0 | resuelta 58.8 |
| unsolved | ex5_4_4     | timeout 60.0 | resuelta 31.2 |

### Familias: n máximo resuelto

| brazo           |   bola |   cadena |   esfera_eq |   rastrigin |   rosenbrock |   styblinski |   trid |
|:----------------|-------:|---------:|------------:|------------:|-------------:|-------------:|-------:|
| completo_r2     |     50 |       20 |          50 |          50 |           50 |            6 |      8 |
| completo_affine |     50 |       20 |          50 |          50 |           50 |            6 |      8 |
| relax_r2        |     10 |       20 |          10 |          50 |           50 |            6 |      8 |
| relax_affine    |     10 |       15 |          10 |          50 |           50 |            6 |     10 |

## Rigor

Instancias con [lb, ub] contradictorios entre los 4 brazos: 0 de 254.

