"""Validate fuel lemma instances against target background only; paired replay, no solver bypass."""
import json,pathlib,re,sys,time,statistics
from real05 import parse,solve
root=pathlib.Path(sys.argv[1]); data=json.load(open('results10.json')); files={p.name:p for p in root.rglob('*.smt2')}; rows=[]
axiom='(=> fuel_defaults (forall ((id FuelId)) (! (= (fuel_bool id) (fuel_bool_default id)) :pattern ((fuel_bool id)))))'
for row in data['rows']:
 name=row['file']; d,a=parse(files[name]); candidates=[]
 for s in data['shared']:
  m=re.fullmatch(r'\(= \(fuel_bool \(([^ ()]+)\)\) \(fuel_bool_default \(\1\)\)\)',s['expression'])
  if not m or not (set(s['files'])-{name}):continue
  v=m[1]
  if f'(declare-const {v} FuelId)' not in d:continue
  candidates.append(f'(= (fuel_bool {v}) (fuel_bool_default {v}))')
 if not candidates or axiom not in a or 'fuel_defaults' not in a:continue
 # One joint entailment check, using only the two relevant premises, never the full contradictory query.
 ds=tuple(x for x in d if x in ('(declare-sort FuelId 0)','(declare-const fuel_defaults Bool)','(declare-fun fuel_bool (FuelId) Bool)','(declare-fun fuel_bool_default (FuelId) Bool)') or any(x==f'(declare-const {v} FuelId)' for v in re.findall(r'\(fuel_bool ([^ ()]+)\)',' '.join(candidates))))
 t=time.perf_counter(); proof=solve(ds,[axiom,'fuel_defaults','(not (and '+' '.join(candidates)+'))'])[0]; validation=(time.perf_counter()-t)*1000
 if proof!='unsat':continue
 times=[[],[]]; statuses=[[],[]]
 for i in range(3):
  for j in ([0,1] if i%2==0 else [1,0]):
   t=time.perf_counter(); status=solve(d,list(a)+(candidates if j else []))[0];times[j].append((time.perf_counter()-t)*1000);statuses[j].append(status)
 rows.append(dict(file=name,lemmas=len(candidates),validation=proof,validation_ms=validation,statuses=statuses,times_ms=times));print(name,len(candidates),proof,statuses,[round(statistics.median(x),2) for x in times],flush=True)
 pathlib.Path('results11.json').write_text(json.dumps(rows,indent=2))
