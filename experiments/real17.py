"""Axolocl-inspired localization pilot on SMTScope's original lurking-axiom example.
Not a reproduction of ComputeEssence: candidate dependencies are enumerated.
"""
from solver import cfg,ctx,dc,destroy,ev
import pathlib,json,re,itertools,time,statistics,sys
p=pathlib.Path(sys.argv[1]); lines=p.read_text().splitlines(); assertions=[l for l in lines if l.startswith('(assert ')]; names=[re.findall(r':named\s+([^\s)]+)',l)[0] for l in assertions]; pre=[l for l in lines if not l.startswith(('(assert ','(check-sat)','(get-unsat-core)'))]; pre.append('(set-option :timeout 1000)')
def run(ids):
 c=cfg(); k=ctx(c); dc(c)
 try:
  t=time.perf_counter_ns(); r=ev(k,('\n'.join(pre+[assertions[i] for i in ids]+['(check-sat)'])).encode()).decode().strip(); ms=(time.perf_counter_ns()-t)/1e6
  core=ev(k,b'(get-unsat-core)').decode().strip() if r=='unsat' else None
  return r,ms,core
 finally:destroy(k)
full=tuple(range(len(names))); base=run(full); core=tuple(i for i,n in enumerate(names) if n in base[2].strip('()').split()) if base[2] else (); rows=[]
for n in range(len(names)+1):
 for ids in itertools.combinations(full,n):
  if not set(core)<=set(ids):continue
  runs=[run(ids) for _ in range(5)]; rows.append(dict(assertions=[names[i] for i in ids],statuses=[r[0] for r in runs],median_ms=statistics.median(r[1] for r in runs)))
out=dict(source=str(p.name),baseline=base,core=[names[i] for i in core],variants=rows); print(json.dumps(out,indent=2)); pathlib.Path('results17.json').write_text(json.dumps(out,indent=2))
