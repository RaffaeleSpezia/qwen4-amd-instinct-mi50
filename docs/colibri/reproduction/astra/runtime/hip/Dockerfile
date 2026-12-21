FROM rocm/dev-ubuntu-24.04:6.3.3
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    cmake build-essential rocblas-dev hipblas-dev libgomp1 && \
    test -f /opt/rocm/lib/rocblas/library/TensileLibrary_lazy_gfx906.dat && \
    rm -rf /var/lib/apt/lists/*
