"""Audit costly ground precondition candidates from experiment 013.
SMTScope-inspired selection; independent entailment, not a proof-trace checker.
Only exact declaration environments and premise subsets permit reuse.
"""
import json,pathlib,sys,time,re
from real05 import parse,solve

def main(root):
 files={p.name:p for p in root.rglob('*.smt2')}; rank=json.load(open('results13.json')); source=rank['source']['file']; d,a=parse(files[source]); targets=[r['file'] for r in json.load(open('results15.json')) if r['file']!=source]; others=[parse(files[n]) for n in targets]; rows=[]
 premise_status=solve(d,a[:-1])[0]
 for candidate in rank['top']:
  m=re.fullmatch(r'\((req%[^ ()]+) \(([^ ()]+)\) \(([^ ()]+)\)\)',candidate['expression_preview'])
  if not m:continue
  lemma='('+' '.join(m.groups())+')'; neg='(not '+lemma+')'; row={'lemma':lemma,'estimated_cost':candidate['cost']}
  # Exclude final negated verification condition. Never validate using the known UNSAT query.
  premises=a[:-1]; start=time.perf_counter(); status,core=solve(d,(*premises,neg),True); row.update(status=status,validation_ms=(time.perf_counter()-start)*1000,core_size=len(core))
  if status=='unsat' and neg in core:
   deps=set(core)-{neg}; row['premises']=sorted(deps); row['premises_only_status']=solve(d,sorted(deps))[0]; row['replay']=solve(d,(*sorted(deps),neg))[0]; row['exact_target_matches']=sum(dd==d and deps<=set(aa) for dd,aa in others); row['premise_subset_matches_ignoring_declarations']=sum(deps<=set(aa) for dd,aa in others)
  rows.append(row); print(json.dumps({k:v for k,v in row.items() if k!='premises'}),flush=True)
  pathlib.Path('results16.json').write_text(json.dumps({'source':source,'targets':len(targets),'source_without_final_assertion':premise_status,'rows':rows},indent=2))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
