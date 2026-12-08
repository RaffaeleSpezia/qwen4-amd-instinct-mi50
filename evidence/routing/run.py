"""Use the same fixed input and host FP16 KV cache for each backend."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

run = Path(__file__).resolve().parent
base = run.parents[3]
sys.path.insert(0, str(base))
import provider

model = provider.entry("qwen4-35b-a3b-abliterated")["path"]
vulkan = base / "runtimes/mi50-vulkan-mapped-kv"
hip = run.parents[1] / "build-74e7f44/hip/bin"
rocm = base / "runtimes/mi50-rocm72"


def runtime_env(backend):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_ARG_", "GGML_VK_"))}
    if backend == "rocm":
        env.update(LD_LIBRARY_PATH=f"{hip}:{rocm}", HIP_VISIBLE_DEVICES="0", HSA_OVERRIDE_GFX_VERSION="9.0.6",
                   HSA_ENABLE_SDMA="0", ROCBLAS_TENSILE_LIBPATH=str(rocm / "rocblas/library"))
    else:
        env.update(LD_LIBRARY_PATH=str(vulkan), VK_ICD_FILENAMES="/dev/null" if backend == "cpu"
                   else "/usr/share/vulkan/icd.d/radeon_icd.x86_64.json")
        env["VK_DRIVER_FILES"] = env["VK_ICD_FILENAMES"]
    return env


def measure(backend):
    dest = run / backend
    dest.mkdir(exist_ok=False)
    env = runtime_env(backend)
    cmd = ["taskset", "-c", "6-11" if backend == "cpu" else "0-5", str(run / "routing"),
           backend, model, str(run), str(dest)]
    (dest / "invocation.json").write_text(json.dumps({"command": cmd, "environment": {
        k: env[k] for k in ("LD_LIBRARY_PATH", "HIP_VISIBLE_DEVICES", "HSA_ENABLE_SDMA",
                            "HSA_OVERRIDE_GFX_VERSION", "ROCBLAS_TENSILE_LIBPATH", "VK_DRIVER_FILES") if k in env
    }}, indent=2) + "\n")
    with (dest / "log.txt").open("xb") as log:
        subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    if not (dest / "index.tsv").stat().st_size:
        raise ValueError(f"No tensors recorded for {backend}")
    print(backend, "complete", flush=True)


def measure_op(backend, disable_int_dot=False):
    device = {"rocm":"ROCm0", "vulkan":"Vulkan0"}[backend]
    dest = run / ("expert-op-" + backend + ("-float" if disable_int_dot else ""))
    dest.mkdir(exist_ok=False)
    env = runtime_env(backend)
    if disable_int_dot:
        env["GGML_VK_DISABLE_INTEGER_DOT_PRODUCT"] = "1"
    cmd = ["taskset", "-c", "0-5", str(run / "expert_op"), device, model, str(run / "expert-op-input"), str(dest)]
    (dest / "invocation.json").write_text(json.dumps({"command":cmd, "environment":{
        k:v for k,v in env.items() if k.startswith(("GGML_", "HIP_", "HSA_", "VK_", "ROCBLAS_", "LD_LIBRARY_PATH"))
    }}, indent=2)+"\n")
    with (dest / "log.txt").open("xb") as log:
        subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(dest.name, "complete", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["cpu"]:
        measure("cpu")
    elif sys.argv[1:] in (["gpu"], ["op"], ["op-float"]):
        with (base / "state/mi50.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            provider.cooling_ready()
            if list(Path("/sys/class/kfd/kfd/proc").iterdir()):
                raise RuntimeError("MI50 occupied outside the provider")
            marker = Path("/dev/shm/mi50_occupata")
            marker.write_text(str(os.getpid()) + "\n")
            try:
                backends = ("vulkan",) if sys.argv[1] == "op-float" else ("vulkan", "rocm")
                for backend in backends:
                    provider.cooling_ready()
                    if sys.argv[1] == "gpu":
                        measure(backend)
                    else:
                        measure_op(backend, sys.argv[1] == "op-float")
            finally:
                if marker.exists() and marker.read_text().strip() == str(os.getpid()):
                    marker.unlink()
    else:
        raise SystemExit("use cpu, gpu, op or op-float")
