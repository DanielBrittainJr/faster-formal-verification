"""Cross-environment exact core reuse via independently replayed common declarations.
Leino/Wuestholz 2015 dependency reuse; Cache-a-lot 2025 core reuse.
No renaming or claim of faithful upstream implementation.
"""
import pathlib,sys,json,time,hashlib
from real05 import parse,solve

def run(root):
 files=sorted(root.rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]
 cache=[]; rows=[]; trials=[]
 for p in files:
  d,a=parse(p); aset=set(a); ds=set(d)
  base,_=solve(d,a); hit=None; candidates=0
  for old,od,core in cache:
   if not core<=aset: continue
   candidates+=1
   # Full common declaration sequence, preserving source order. Only attempt
   # when target has the same relative order. No syntactic dependency guessing.
   common=tuple(x for x in od if x in ds)
   if common!=tuple(x for x in d if x in set(od)): continue
   # Avoid invalid SMT scripts: only replay if all source declarations retained.
   # For smaller intersections use a lexical overapproximation below.
   needed=closure(od,core)
   if needed is None or not set(needed)<=set(common): continue
   r,_=solve(needed,sorted(core)); trials.append(dict(source=old,target=p.name,status=r,declarations=len(needed)))
   if r=='unsat': hit=old; break
  if hit is None:
   status,core=solve(d,a,True)
   if status=='unsat' and solve(d,core)[0]=='unsat': cache.append((p.name,d,frozenset(core)))
  else: status='unsat'
  rows.append(dict(file=p.name,baseline=base,status=status,exact_core_candidates=candidates,hit=hit)); print(rows[-1],flush=True)
  assert status==base
 # Independently reduce declaration environment of each learned core.
 reductions=[]; controlled=[]
 for name,d,core in cache:
  needed=closure(d,core)
  if needed is None: continue
  r,_=solve(needed,sorted(core)); reductions.append(dict(file=name,original=len(d),retained=len(needed),status=r)); print(reductions[-1],flush=True)
   # Controlled environment change: add an unrelated fresh constant.
  fresh='research06_fresh_unused'
  assert all(fresh not in x for x in (*d,*core))
  target=(*d,f'(declare-const {fresh} Int)')
  target_status,_=solve(target,sorted(core))
  controlled.append(dict(file=name,environment_changed=target!=d,subset=set(needed)<=set(target),reduced_status=r,target_status=target_status))
 return dict(rows=rows,trials=trials,reductions=reductions,controlled=controlled)

import re
# Dataset-specific lexical tokens. Retain every datatype declaration (including
# constructors/selectors), and every declaration whose name occurs anywhere in
# retained text. Quoted symbols/strings are rejected rather than guessed.
def closure(d,core):
 if any('|' in s or '"' in s or ';' in s for s in (*d,*core)): return None
 names={}; keep=set(); tokens=lambda s:set(re.findall(r'[^\s()]+',s))
 for i,s in enumerate(d):
  if s.startswith('(declare-datatypes '): keep.add(i); continue
  m=re.match(r'\((?:declare-sort|declare-fun|declare-const|define-fun) ([^\s()]+)',s)
  if not m:return None
  names.setdefault(m[1],set()).add(i)
 pending=set().union(*(tokens(s) for s in core),*(tokens(d[i]) for i in keep)); seen=set()
 while pending:
  n=pending.pop()
  if n in seen:continue
  seen.add(n)
  for i in names.get(n,()):
   if i not in keep:keep.add(i);pending.update(tokens(d[i])-seen)
 return tuple(s for i,s in enumerate(d) if i in keep)
if __name__=='__main__':
 result=run(pathlib.Path(sys.argv[1])); pathlib.Path('results06.json').write_text(json.dumps(result,indent=2))
