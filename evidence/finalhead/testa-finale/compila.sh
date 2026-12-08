#!/usr/bin/env bash
set -euo pipefail
dir=$(dirname "$(realpath "$0")")
src="$dir/../../../build-74e7f44/src-vulkan"
runtime="$dir/../../../../../runtimes/mi50-vulkan-mapped-kv"
g++ -std=c++17 -Wall -Wextra -Wpedantic -O3 -I"$src/include" -I"$src/ggml/include" \
    "$dir/testa.cpp" -L"$runtime" -Wl,-rpath,"$(realpath "$runtime")" \
    -lllama -lggml -lggml-base -o "$dir/testa"
