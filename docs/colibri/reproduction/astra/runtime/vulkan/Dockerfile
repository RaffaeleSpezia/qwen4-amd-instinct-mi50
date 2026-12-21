# Collaudo — ambiente di prova del server AI (MI50, Vulkan).
# Ricostruisce la build di produzione di llama.cpp e la fa girare con un
# driver Mesa scelto, SENZA toccare il sistema del server.
#
#   BASE    immagine Ubuntu di partenza
#   MESA    sistema | kisak (stabile recente) | oibaf (sviluppo, git)
#           sorgente: compila RADV dal pacchetto ufficiale contesto/mesa/mesa-<MESA_VERSION>.tar.xz
#           (impronta MESA_SHA256 obbligatoria; firma GPG verificata da prepara-contesto.sh)
#   OLD     1 se BASE è una release Ubuntu fuori supporto (usa old-releases)
ARG BASE=ubuntu:24.04
FROM ${BASE}
ARG MESA=sistema
ARG OLD=0
ARG MESA_VERSION=
ARG MESA_SHA256=
ARG JOBS=12
ENV DEBIAN_FRONTEND=noninteractive

RUN if [ "$OLD" = 1 ]; then \
      sed -i -E 's#https?://(archive|security)\.ubuntu\.com#http://old-releases.ubuntu.com#g' \
        /etc/apt/sources.list.d/*.sources /etc/apt/sources.list 2>/dev/null || true; fi \
 && apt-get update \
 && apt-get install -y --no-install-recommends build-essential cmake ca-certificates \
      libvulkan1 libvulkan-dev mesa-vulkan-drivers vulkan-tools libssl-dev libgomp1 \
      python3 curl patch software-properties-common gpg-agent \
 && case "$MESA" in \
      kisak) add-apt-repository -y ppa:kisak/kisak-mesa ;; \
      oibaf) add-apt-repository -y ppa:oibaf/graphics-drivers ;; \
      sorgente) apt-get install -y --no-install-recommends ninja-build pkg-config python3-pip python3-mako python3-yaml \
          python3-packaging glslang-tools libdrm-dev libelf-dev zlib1g-dev libzstd-dev libexpat1-dev bison flex xz-utils \
        && pip3 install --break-system-packages 'meson>=1.6,<1.8' ;; \
      sistema) ;; *) echo "MESA sconosciuto: $MESA"; exit 1 ;; esac \
 && apt-get update && apt-get -y full-upgrade \
 && dpkg-query -W -f='${Package} ${Version}\n' mesa-vulkan-drivers libvulkan1 > /etc/collaudo-driver.txt \
 && case "$MESA" in kisak|oibaf) grep -q "$MESA" /etc/collaudo-driver.txt || { echo "ERRORE: il PPA $MESA non ha fornito Mesa"; cat /etc/collaudo-driver.txt; exit 1; } ;; esac \
 && rm -rf /var/lib/apt/lists/*

# Mesa dai sorgenti (solo MESA=sorgente): solo il driver Vulkan AMD (RADV), senza LLVM,
# installato in /opt/mesa; il suo ICD sostituisce quello di sistema nel container.
COPY mesa /opt/mesa-src
RUN set -eu; if [ "$MESA" = sorgente ]; then \
      [ -n "$MESA_VERSION" ] && [ -n "$MESA_SHA256" ] || { echo "MESA_VERSION/MESA_SHA256 mancanti"; exit 1; }; \
      cd /opt/mesa-src && echo "$MESA_SHA256  mesa-$MESA_VERSION.tar.xz" | sha256sum -c - \
      && sha256sum -c SHA256SUMS \
      && for d in libdrm-*.tar.xz; do [ -f "$d" ] || continue; tar -xf "$d"; ( cd "${d%.tar.xz}" \
           && meson setup build --prefix=/opt/mesa --libdir=lib --buildtype=release -Damdgpu=enabled -Dradeon=disabled \
                -Dintel=disabled -Dnouveau=disabled -Dvmwgfx=disabled -Dfreedreno=disabled -Dvc4=disabled -Detnaviv=disabled \
                -Dexynos=disabled -Domap=disabled -Dtegra=disabled -Dcairo-tests=disabled -Dman-pages=disabled -Dvalgrind=disabled -Dtests=false \
           && ninja -C build install ); done \
      && export PKG_CONFIG_PATH=/opt/mesa/lib/pkgconfig LD_LIBRARY_PATH=/opt/mesa/lib \
      && tar -xf mesa-$MESA_VERSION.tar.xz && cd mesa-$MESA_VERSION \
      && meson setup build --prefix=/opt/mesa --libdir=lib --buildtype=release -Db_ndebug=true \
           -Dplatforms= -Dgallium-drivers= -Dvulkan-drivers=amd -Dllvm=disabled -Damd-use-llvm=false \
           -Dglx=disabled -Degl=disabled -Dgbm=disabled -Dgles1=disabled -Dgles2=disabled -Dopengl=false \
           -Dvideo-codecs= -Dvulkan-layers= -Dtools= -Dbuild-tests=false \
      && ninja -C build -j${JOBS} && ninja -C build install \
      && echo /opt/mesa/lib > /etc/ld.so.conf.d/00-mesa-privato.conf && ldconfig \
      && rm -f /usr/share/vulkan/icd.d/radeon_icd*.json \
      && cp /opt/mesa/share/vulkan/icd.d/radeon_icd*.json /usr/share/vulkan/icd.d/radeon_icd.json \
      && { echo "mesa-vulkan-drivers $MESA_VERSION (sorgente ufficiale, sha256 $MESA_SHA256, /opt/mesa)"; ls /opt/mesa-src/libdrm-*.tar.xz 2>/dev/null | sed "s#.*/#  con #"; \
           dpkg-query -W -f='${Package} ${Version}\n' libvulkan1; } > /etc/collaudo-driver.txt \
      && cd / && rm -rf /opt/mesa-src; fi

# Vulkan SDK 1.4.363.0 (solo glslc, header e SPIRV-Headers): stesso compilatore
# di shader della produzione.
COPY sdk /opt/vulkansdk
COPY src /opt/llama-src
COPY patch /opt/patch

RUN set -eu; cd /opt/llama-src \
 && for p in /opt/patch/*.patch; do [ -f "$p" ] && patch -p1 --forward < "$p"; done \
 && S=/opt/vulkansdk \
 && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF \
      -DVulkan_GLSLC_EXECUTABLE=$S/bin/glslc -DVulkan_INCLUDE_DIR=$S/include \
      -DVulkan_LIBRARY=/usr/lib/x86_64-linux-gnu/libvulkan.so.1 \
      -DSPIRV-Headers_DIR=$S/share/cmake/SPIRV-Headers \
      -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON \
      -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
 && cmake --build build --target llama-server llama-bench -j${JOBS} \
 && mkdir -p /opt/llama && cp -a build/bin/. /opt/llama/ \
 && sha256sum /opt/llama/libggml-vulkan.so* /opt/llama/llama-server > /etc/collaudo-build.txt \
 && rm -rf build

ENV LD_LIBRARY_PATH=/opt/llama PATH=/opt/llama:$PATH
WORKDIR /collaudo
