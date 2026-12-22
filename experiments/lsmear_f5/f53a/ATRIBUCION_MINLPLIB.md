# Atribución de los datos derivados de MINLPLib (F5-3a)

Algunos archivos de este repositorio derivan de **MINLPLib** (https://www.minlplib.org), una biblioteca de instancias
de programación no lineal mantenida por GAMS Software GmbH. Se publican bajo la licencia
**Creative Commons Atribución 4.0 Internacional (CC-BY 4.0)**: https://creativecommons.org/licenses/by/4.0/.

La licencia se comprobó el 2026-12-22 en el pie de página del sitio («License: CC-BY 4.0»), versión del sitio
«Last updated: 2026-12-22», git hash `a3162f89`.

| Archivo | Origen | Cambios |
|---|---|---|
| `experiments/lsmear_f5/f53a/bch/*.bch` | Archivo `.nl` de cada instancia (`https://www.minlplib.org/nl/<nombre>.nl`) | Conversión automática al formato Minibex de IBEX con `nl2bch` (F5-2a: lector AMPL de IBEX con los parches documentados P1-P5). **El modelo no se modifica.** Los números se escriben con sus bits IEEE-754 exactos |
| `experiments/lsmear_f5/results/f53a/minlplib_bib.csv` | Página de cada instancia (`https://www.minlplib.org/<nombre>.html`): referencias, fuente y aplicación | Extraídas tal como se publican; añadimos la clave de referencia y nuestra clase H/T |
| `experiments/lsmear_f5/results/f53a/families.csv`, `links.csv`, `st_study.csv`, `families.txt` | Metadatos y texto de los modelos de MINLPLib | Clasificación propia (familias, vínculos, exclusiones) |

No se redistribuyen los archivos `.nl`, las páginas HTML ni el archivo `instancedata.csv`. Se reproducen con
`experiments/lsmear_f5/f53a/fetch_minlplib.sh` y se verifican con los manifiestos sha256 publicados
(`results/f53a/pages_MANIFEST.sha256` y, después de la descarga, `results/f53a/nl_MANIFEST.sha256`).

Las referencias bibliográficas de cada instancia corresponden a los autores originales de los modelos, citados en
`minlplib_bib.csv`.
