# Entorno común del árbitro (Ubuntu 26.04)

Imagen con las mismas versiones que el WSL de referencia (Ubuntu 26.04.1 LTS):
GCC 15.2.0-16ubuntu1, CMake 4.2.3, Ipopt 3.14.19-1build1, MUMPS 5.8.2-1ubuntu1,
BLAS/LAPACK 3.12.1-7ubuntu1. Las versiones están fijadas en el `Dockerfile`.

```bash
docker build -t ibex26 entorno/
# ibex_best: fork ibexG2BB/ibex_best, rama auditoria/atanh-fix (bfee81b; árbol d373addc…)
docker run --rm -v ~/ibex_best:/src -w /src ibex26 sh -c "mkdir -p build26 && cd build26 && \
  cmake -DCMAKE_BUILD_TYPE=Release -DINTERVAL_LIB=gaol -DLP_LIB=soplex -DIBEX_WITH_IPOPT=ON .. && make -j4 ibexopt"
docker run --rm -v $PWD:/w -v ~/ibex_best:/src -w /w -e IBEX_BEST_PARCHE=/src/build26/bin/ibexopt ibex26 \
  python3 scripts/ibex_best.py correr --config full-parche --salida resultados/ibex_best_<máquina>.jsonl
```

Igualar el software no iguala el procesador: veredictos y cotas son comparables entre máquinas;
los tiempos, solo dentro de una misma máquina.
