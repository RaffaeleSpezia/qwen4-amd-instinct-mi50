"""Build and run inside the same isolated HIP image under the operator's MI50 lock."""
import json,os,subprocess
from pathlib import Path
src=Path(os.environ['C']).resolve()
binary=Path('/tmp/fixture-q8-indexed')
subprocess.run(['g++','-D__HIP_PLATFORM_AMD__','-I/opt/rocm/include','-O2','-march=ivybridge','-mno-avx2','-mno-fma','fixture.cpp','backend_cuda.o','cu_xb.o','-o',binary,'-L/opt/rocm/lib','-Wl,-rpath,/opt/rocm/lib','-lamdhip64','-pthread'],cwd=src,check=True)
result=subprocess.run([binary],check=True,text=True,capture_output=True,env={**os.environ,'COLI_CUDA_BD_FLOAT':'1'})
print(json.dumps(json.loads(result.stdout.splitlines()[-1]),indent=2))
