"""Conservative cross-query core reuse: identical ordered declaration environment only."""
import pathlib,sys,time,json,hashlib,re
from solver import cfg,ctx,dc,destroy,ev
from real04 import OPTIONS

def parse(p):
 lines=p.read_text().splitlines(); start=next(i for i,l in enumerate(lines) if l.startswith('(declare-')); decl=[]; assertions=[]
 for l in lines[start:]:
  if l.startswith('(assert ') and l.endswith(')'): assertions.append(l[8:-1])
  elif l.startswith(('(declare-','(define-')): decl.append(l)
  elif l.strip() not in ('','(check-sat)','(exit)'): raise ValueError('unsupported command '+l[:100])
 return tuple(decl),tuple(assertions)
def solve(d,a,core=False):
 c=cfg(); k=ctx(c); dc(c)
 try:
  script=OPTIONS+('(set-option :produce-unsat-cores true)\n' if core else '')+'\n'.join(d)+'\n'+ '\n'.join(f'(assert (! {v} :named cache_core_{i}))' if core else f'(assert {v})' for i,v in enumerate(a))+'\n(check-sat)'
  r=ev(k,script.encode()).decode().strip().splitlines()[-1]; result=[]
  if r=='unsat' and core:
   raw=ev(k,b'(get-unsat-core)').decode(); result=[a[int(i)] for i in re.findall(r'cache_core_(\d+)',raw)]; assert result
  return r,result
 finally: destroy(k)
if __name__=='__main__':
 root=pathlib.Path(sys.argv[1]); files=sorted(root.rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]; rows=[]; cache={}
 for p in files:
  try: d,a=parse(p)
  except ValueError as e: print(p.name,e); continue
  t=time.perf_counter(); base,_=solve(d,a); bt=time.perf_counter()-t
  t=time.perf_counter(); aset=set(a); hit=next((c for c in cache.get(d,[]) if c<=aset),None); lookup=time.perf_counter()-t
  if hit is not None: status='unsat'; core=list(hit); elapsed=lookup; replay,_=solve(d,core)
  else:
   t=time.perf_counter(); status,core=solve(d,a,True); elapsed=lookup+time.perf_counter()-t; replay=solve(d,core)[0] if core else None
   if replay=='unsat': cache.setdefault(d,[]).append(frozenset(core))
  row=dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),assertions=len(a),declarations=len(d),environment=hashlib.sha256('\n'.join(d).encode()).hexdigest(),baseline=base,status=status,core_size=len(core),core_replay=replay,hit=hit is not None,baseline_ms=bt*1000,cache_ms=elapsed*1000)
  rows.append(row); print(row,flush=True); pathlib.Path('results05.json').write_text(json.dumps(rows,indent=2))
