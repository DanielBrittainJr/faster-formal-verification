"""Repeated ablation; independent oracle; fixed signature; no full trace analysis."""
from experiment02 import Solver,Cache,query,ax,noise
from collections import Counter
from statistics import median
from time import perf_counter_ns
import random,json,platform,ctypes
# Include changed/removed axioms and satisfiable near misses, not just positive reuse.
work=[]
for k in range(8):
 v='abcd'[k%4]; q=query(v,k)
 work.extend([('f',q),('f',q),('f',q+[f'(= {"abcd"[(k+1)%4]} 99)']),('f',[f"(= {v} {k})",f"(<= (f {v}) {k})"]),('f',[ax,f"(= {v} {k})",f"(>= (f {v}) {k+1})"]),('f',query('abcd'[(k+1)%4],k))])
# Preserve temporal locality, but shuffle batches reproducibly.
batches=[work[i:i+6] for i in range(0,len(work),6)];random.Random(42).shuffle(batches);work=sum(batches,[])
s=Solver(); oracle=[s.run(q)[0] for _,q in work];s.close();assert 'unknown' not in oracle
runs=[]
for rep in range(3):
 order=list(range(5));random.Random(rep).shuffle(order)
 for mode in order:
  s=Solver();c=Cache(s,mode);t=perf_counter_ns();got=[c.check(q,f) for f,q in work];ms=(perf_counter_ns()-t)/1e6;s.close()
  assert [r for r,p in got]==oracle
  runs.append(dict(rep=rep,mode=mode,ms=ms,paths=dict(Counter(p for r,p in got)),counts=dict(c.count)))
summary=[dict(mode=m,median_ms=median(r['ms'] for r in runs if r['mode']==m),paths=next(r['paths'] for r in runs if r['mode']==m)) for m in range(5)]
z=ctypes.CDLL('libz3.so.4');z.Z3_get_full_version.restype=ctypes.c_char_p
out=dict(requests=len(work),oracle=dict(Counter(oracle)),platform=platform.platform(),z3=z.Z3_get_full_version().decode(),runs=runs,summary=summary)
open('results02.json','w').write(json.dumps(out,indent=2));print(json.dumps(summary,indent=2));print(out['oracle'],out['z3'])
