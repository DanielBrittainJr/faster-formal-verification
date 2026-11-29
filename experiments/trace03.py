"""Generate actual Z3 trace for a quantified synthetic query; not SMTScope analysis."""
from solver import bind,P,S,cfg,ctx,dc,destroy,ev
from pathlib import Path
from collections import Counter
import json
setp=bind('Z3_global_param_set',None,S,S)
setp(b'trace',b'true');setp(b'proof',b'true');setp(b'trace_file_name',b'trace03.log')
c=cfg();k=ctx(c);dc(c)
try:
 q=b'(set-option :smt.mbqi false) (declare-fun f (Int) Int) (assert (forall ((x Int)) (! (> (f x) x) :pattern ((f x)) :qid increasing))) (assert (<= (f 0) 0)) (check-sat)'
 status=ev(k,q).decode().strip();assert status=='unsat',status
finally:destroy(k)
p=Path('trace03.log'); data=p.read_text();counts=Counter(line.split()[0] for line in data.splitlines() if line.startswith('['))
result=dict(status=status,bytes=p.stat().st_size,event_counts=dict(counts));Path('results03.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
