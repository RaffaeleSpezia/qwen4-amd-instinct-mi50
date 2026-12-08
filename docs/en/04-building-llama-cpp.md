# Step 4 — Building llama.cpp: three builds, two failures

Qwen4 support (`qwen4exp`) is recent, so a new source tree was required. All
builds start from the **same** commit, `74e7f44`, archived as `source.tar.gz`
with its SHA-256: without that, a comparison between backends means nothing.

The commit corresponds to llama.cpp's first Qwen4 support
([PR 33626](https://github.com/ggml-org/llama.cpp/pull/33626)); a later fix
concerns the MTP head computation
([PR 33778](https://github.com/ggml-org/llama.cpp/pull/33778)), which is kept off
in production here.

## Build A — HIP on ROCm 7.2 (containerized)

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/src:/src:ro" -v "$PWD/hip:/build" local/rocm72-gfx906:1 bash -ec '
  cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DGGML_HIP=ON \
    -DGPU_TARGETS=gfx906 -DAMDGPU_TARGETS=gfx906 \
    -DGGML_HIP_NO_VMM=ON -DGGML_HIP_GRAPHS=ON \
    -DCMAKE_PREFIX_PATH=/opt/rocm -DCMAKE_HIP_COMPILER=/opt/rocm/llvm/bin/clang++ \
    -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF \
    -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
  cmake --build /build --target llama-server -j12'
```

Details that matter:

- `--network none`: the build must not be able to download anything. If it needs
  the network, the source tree is incomplete and you should know.
- `-DGGML_HIP_NO_VMM=ON`: required on gfx906.
- The `local/rocm72-gfx906:1` image is the official AMD image **plus** gfx906
  rocBLAS kernels extracted from the official 6.3.3 package — ROCm 7.2 alone no
  longer ships Vega 20 kernels.

Outcome: **success**. `hip.ready`, hashes in `evidence/build/hip-sha256.txt`.

[Script](../../evidence/build/build-hip.sh)

## Build B — HIP on ROCm 6.3.3 (containerized, second attempt)

Built to provide a second HIP comparison point. The first attempt failed
(`hip633.failed`), the second succeeded (`hip633.ready`, 14:13).

The important difference from build A is that this one **carries its own
runtime**: the script copies into `runtime/` every `/opt/rocm` library that
`libggml-hip.so` links against, plus rocBLAS's `*gfx906*` kernels, plus the
version file:

```bash
ldd /build/bin/libggml-hip.so > /build/runtime/linked.txt
awk "/=> \/opt\/rocm/{print \$3}" /build/runtime/linked.txt | while read -r lib; do
    cp -L "$lib" "/build/runtime/$(basename "$lib")"
done
cp /opt/rocm/lib/rocblas/library/*gfx906* /build/runtime/rocblas/library/
cp /opt/rocm/.info/version /build/runtime/ROCM_VERSION
```

This is how you make a runtime reproducible without installing anything on the
host, and the reason the host stayed on ROCm 6.1 throughout.

[Script](../../evidence/build/build-hip633.sh)

## Build C — Vulkan: the trivial failure and the shader fix

The **first attempt failed for a reason that has nothing to do with Qwen4**, and
it is worth keeping because it is exactly the kind of error that burns an hour:

```
build-vulkan.sh: line 8: rg: command not found
build-vulkan.sh: line 9: rg: command not found
```

The script used `rg` (ripgrep), which was not installed. `set -eu` did the rest
and `vulkan-attempt1.failed` was created. The corrected script uses `grep -qxF`.

> A recurring lesson in this project: *a red step does not yet tell you who is
> guilty.* Here the guilty party was the script, not the backend.

[First attempt log](../../evidence/build/vulkan-attempt1.log)

### The gfx906 shader edit

Before compiling, the script **edits the shader source**:

```bash
shader=src-vulkan/ggml/src/ggml-vulkan/vulkan-shaders/types.glsl
if grep -qxF 'shared int8_t kvalues_mxfp4[16];' "$shader"; then
  sed -i 's/^shared int8_t kvalues_mxfp4\[16\];/shared int kvalues_mxfp4[16];/' "$shader"
fi
grep -qxF 'shared int kvalues_mxfp4[16];' "$shader"   # verify, don't hope
```

This is the MXFP4 patch from step 0, applied inline. Note the verification line
right after the `sed`: the script **checks** that it actually modified the file
instead of assuming the `sed` matched. Without this patch, the Vulkan backend on
Vega/RADV gets the numbers wrong.

### The command

```bash
sdk=/mnt/lab/ai-provider-build/1.4.363.0/x86_64
export VULKAN_SDK="$sdk" PATH="$sdk/bin:$PATH" LD_LIBRARY_PATH="$sdk/lib"
cmake -S src-vulkan -B vulkan -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF \
  -DCMAKE_PREFIX_PATH="$sdk" \
  -DVulkan_GLSLC_EXECUTABLE="$sdk/bin/glslc" \
  -DVulkan_INCLUDE_DIR="$sdk/include" \
  -DVulkan_LIBRARY=/lib/x86_64-linux-gnu/libvulkan.so.1 \
  -DSPIRV-Headers_DIR="$sdk/share/cmake/SPIRV-Headers" \
  -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON \
  -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
cmake --build vulkan --target llama-server -j12
```

Note:

- The **shader compiler** comes from SDK 1.4.363.0 while the **runtime loader** is
  the system one (`libvulkan.so.1`, 1.3.290.0). That is intentional: you need a
  recent `glslc` to compile, and the system driver to run.
- `-DGGML_AVX2=OFF -DGGML_FMA=OFF`: mandatory on these Xeons (step 0).
- The first thing done after the build is to run `llama-server --help` and save
  its output (`vulkan-help.txt`, 64 KB): it verifies the binary *starts* and
  records exactly which options that build accepts.

Outcome: **success**. `vulkan.ready`, hashes in
`evidence/build/vulkan-sha256.txt`.

[Script](../../evidence/build/build-vulkan.sh)

## Build summary

| Build | Backend | Outcome | Location |
|---|---|---|---|
| A | HIP / ROCm 7.2 (container) | success | `build-74e7f44/hip/bin` |
| B | HIP / ROCm 6.3.3 (container) | success on second attempt | `build-74e7f44/hip633/bin` |
| C₁ | Vulkan | **failed** — missing `rg` in the script | — |
| C₂ | Vulkan + MXFP4 patch | success | `build-74e7f44/vulkan/bin` |
| D | Vulkan + mapped KV | success (step 7) | `build-74e7f44/vulkan-mapped-kv/bin` |

Build D is the variant created in step 7 and the one that ends up in production.
