# Ambienti RADV e ROCm · Runtime images

Questi sono i Dockerfile archiviati sul server. Gli inventari dei pacchetti provengono dalle immagini effettivamente usate. I digest dei due sistemi di base riportati sotto sono quelli disponibili nella cache locale. I repository APT erano mobili all'epoca della build. Le immagini finali hanno un ID locale e nessun digest di distribuzione registrato. Le build dei runner documentate in RIPRODUZIONE.md sono state verificate in questi ambienti.

| Backend | Immagine base presente sul banco | ID dell’immagine finale |
|---|---|---|
| Vulkan/RADV 26.3.2 | ubuntu:24.04, manifest sha256:186072bba1b2f436cbb91ef2567abca677337cfc786c86e107d25b7072feef0c | sha256:5e98c65c677a9b1d238e29feb056702cb8bb8f619af046ab14359bb823bc9aec |
| HIP gfx906 | rocm/dev-ubuntu-24.04:6.3.3, manifest sha256:17811ff26c4c9067e774aeb0829742633dff5927caaead1e78434a975e15af64 | sha256:cf58147b4467a7ae65b3023b4ca1c9b99fb1b69d1ac431d6260b317e49e184cd |

## Build inputs

For ROCm use the supplied hip/Dockerfile. It installs the development packages and checks for gfx906 Tensile data. For Vulkan prepare an empty Docker build context with these inputs:

- Copy vulkan/Dockerfile to the context root. In its mesa directory place the Mesa 26.3.2 and libdrm 2.4.134 release tarballs, and copy mesa-sha256.txt as SHA256SUMS. Check the original release signatures and the recorded hashes.
- Populate src from ggml-org/llama.cpp revision `74e7f44650e264c311e777cd894e24f9847dc050` and apply iq4-build.patch in src. Put 10-mapped-kv.patch in a separate patch directory for the Dockerfile to apply.
- Use the x86_64 Vulkan SDK 1.4.363.0. Copy its bin/glslc, include and share/cmake into the context's sdk directory. glslc SHA256 is `83e677ff5240c39319087824a0595d073b928e272e334c9a929f233b0acb2ae8`.
- Build on Ivy Bridge, with BASE=ubuntu:24.04, MESA=sorgente, MESA_VERSION=26.3.2 and MESA_SHA256 from the recorded checksum. The image builds RADV and the host Vulkan toolchain inside the container.

The original Dockerfiles and binary package manifests are provided for external reconstruction. A clean rebuild of the entire container stack on a separate machine is outstanding. The verified clean-source runner builds used the previously built images.
