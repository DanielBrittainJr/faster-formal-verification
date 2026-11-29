"""Restricted integer strict-order UNSAT core reuse; not a Verus integration."""
import ctypes as C, itertools, random, time, statistics
z=C.CDLL('libz3.so.4'); P=C.c_void_p; S=C.c_char_p
def bind(n,r,*a):
 f=getattr(z,n); f.restype=r; f.argtypes=a; return f
cfg=bind('Z3_mk_config',P); ctx=bind('Z3_mk_context',P,P); dc=bind('Z3_del_config',None,P); destroy=bind('Z3_del_context',None,P); ev=bind('Z3_eval_smtlib2_string',S,P,S)
def solve(edges):
 names={v:f'v{i}' for i,v in enumerate(sorted({v for e in edges for v in e}))}
 c=cfg(); k=ctx(c); dc(c)
 try:
  script='(set-option :produce-unsat-cores true)\n'+''.join(f'(declare-const {v} Int)\n' for v in names.values())+''.join(f'(assert (! (> {names[a]} {names[b]}) :named e{i}))\n' for i,(a,b) in enumerate(edges))+'(check-sat)'
  status=ev(k,script.encode()).decode().strip()
  core=[edges[int(n[1:])] for n in ev(k,b'(get-unsat-core)').decode().strip().strip('()').split()] if status=='unsat' else []
  return status,core
 finally: destroy(k)
def match(core,edges):
 # Exact structural matching under a consistent injective variable renaming.
 edges=set(edges); mapping={}; used=set()
 def visit(i):
  if i==len(core): return True
  a,b=core[i]
  for x,y in edges:
   added=[]; ok=True
   for u,v in ((a,x),(b,y)):
    if u in mapping:
     if mapping[u]!=v: ok=False; break
    elif v in used: ok=False; break
    else: mapping[u]=v; used.add(v); added.append(u)
   if ok and visit(i+1): return True
   for u in added: used.remove(mapping.pop(u))
  return False
 return visit(0)
class Cache:
 def __init__(self): self.cores=[]
 def check(self,edges):
  for core in self.cores:
   if match(core,edges): return 'unsat','hit'
  status,core=solve(edges)
  if status=='unsat': self.cores.append(core)
  return status,'solver'
if __name__=='__main__':
 c=Cache(); seed=[('x','y'),('y','z'),('z','x')]; target=[('a','b'),('b','c'),('c','d'),('d','b')]
 for e in [seed,target,target[:-1]]:
  r=c.check(e); assert r[0]==solve(e)[0]; print(e,r)
 # Freeze learned core for exhaustive test of every directed graph on 3 vertices, including loops.
 c=Cache(); c.check(seed); hits=0; possible=list(itertools.product('abc',repeat=2))
 for mask in range(512):
  e=[p for i,p in enumerate(possible) if mask>>i&1]; h=match(c.cores[0],e); oracle=solve(e)[0]; assert not h or oracle=='unsat'; hits+=h
 print('512 graphs checked; sound hits:',hits)
 def bench(f,n):
  ts=[]
  for _ in range(n):
   t=time.perf_counter_ns(); f(); ts.append(time.perf_counter_ns()-t)
  return statistics.median(ts)
 a=bench(lambda:solve(target),100); b=bench(lambda:c.check(target),10000)
 print(f'fresh {a/1e6:.3f} ms; cache {b/1e3:.3f} us; ratio {a/b:.1f}x')
