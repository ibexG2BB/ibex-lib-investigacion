FROM ubuntu:26.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    coinor-libipopt-dev=3.14.19-1build1 coinor-libipopt3=3.14.19-1build1 \
    libmumps-dev=5.8.2-1ubuntu1 libmumps-5.8=5.8.2-1ubuntu1 \
    liblapack3=3.12.1-7ubuntu1 libblas3=3.12.1-7ubuntu1 liblapack-dev libblas-dev \
    g++ gcc cmake bison flex pkg-config make git python3 python3-numpy ca-certificates patch \
 && rm -rf /var/lib/apt/lists/*
