"""Chronological, restricted fuel lemma reuse; SMTScope-inspired, not a port.
Soundness: universal instantiation + modus ponens under exact declarations.
No target entailment solver call on reuse path. Independent audit uses only premises.
"""
import pathlib,sys,json,re,time,statistics
from real05 import parse,solve
AX='(=> fuel_defaults (forall ((id FuelId)) (! (= (fuel_bool id) (fuel_bool_default id)) :pattern ((fuel_bool id)))))'
DECL={'(declare-sort FuelId 0)','(declare-const fuel_defaults Bool)','(declare-fun fuel_bool (FuelId) Bool)','(declare-fun fuel_bool_default (FuelId) Bool)'}
def select(d,a,known):
 if not DECL<=set(d) or not {AX,'fuel_defaults'}<=set(a):return []
 return [f'(= (fuel_bool {v}) (fuel_bool_default {v}))' for v in sorted(known) if f'(declare-const {v} FuelId)' in d]
def run(root):
 data=json.load(open('results10.json')); files={p.name:p for p in root.rglob('*.smt2')}; known=set(); rows=[]
 for row in data['rows']:
  name=row['file']; d,a=parse(files[name]); t=time.perf_counter_ns(); lemmas=select(d,a,known); lookup=(time.perf_counter_ns()-t)/1e6
  audit=None
  if lemmas:
   ds=[x for x in d if x in DECL or any(x==f'(declare-const {v} FuelId)' for v in known)]
   audit=solve(ds,[AX,'fuel_defaults','(not (and '+' '.join(lemmas)+'))'])[0]; assert audit=='unsat'
  times=[[],[]]; statuses=[[],[]]
  for i in range(3):
   for j in ([0,1] if i%2==0 else [1,0]):
    t=time.perf_counter_ns(); r=solve(d,list(a)+(lemmas if j else []))[0]; times[j].append((time.perf_counter_ns()-t)/1e6); statuses[j].append(r)
  # Only learn from earlier query traces; inventory contains shared signatures only (offline selection bias).
  for s in data['shared']:
   m=re.fullmatch(r'\(= \(fuel_bool \(([^ ()]+)\)\) \(fuel_bool_default \(\1\)\)\)',s['expression'])
   if m and name in s['files']:known.add(m[1])
  rows.append(dict(file=name,lemmas=len(lemmas),audit=audit,lookup_ms=lookup,times_ms=times,statuses=statuses)); print(name,len(lemmas),statuses,flush=True)
  pathlib.Path('results15.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':
 assert not select(tuple(DECL),[AX],{'x'})
 assert not select(tuple(DECL-{'(declare-sort FuelId 0)'})+('(declare-const x FuelId)',),[AX,'fuel_defaults'],{'x'})
 assert len(select(tuple(DECL)+('(declare-const x FuelId)',),[AX,'fuel_defaults'],{'x'}))==1
 run(pathlib.Path(sys.argv[1]))
