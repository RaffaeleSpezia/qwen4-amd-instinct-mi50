"""Extract the original HIP kernel and assemble both paths in the same translation unit."""
import sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:]);s=src.read_text()
a=s.index('__global__ static void __launch_bounds__(128) cc_qsa_score_k(')
b=s.index('\n}',a)+2
dst.write_text(s[a:b]+'\n')
