#!/bin/sh
exec /opt/rocm/bin/rocprofv3 --kernel-trace --memory-copy-trace --output-format csv -d /ram/trace -- /runner-native/qwen38 "$@"
