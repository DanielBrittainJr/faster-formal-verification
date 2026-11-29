"""Research-inspired demonstration, not a port. Python 3 + system libz3.so.4."""
from solver import cfg,ctx,dc,destroy,ev
from time import perf_counter_ns
from collections import Counter
import json
class Solver:
 def __init__(self):
  c=cfg(); self.k=ctx(c); dc(c)
 def close(self): destroy(self.k)
 def run(self, q):
  # reset logical state, reuse context; declarations are fixed and typed
  s='(reset)\n(set-option :produce-unsat-cores true)\n(set-option :timeout 2000)\n'
  s+='(declare-fun f (Int) Int)\n'+''.join(f'(declare-const {v} Int)\n' for v in 'abcd')
  s+=''.join(f'(assert (! {a} :named e{i}))\n' for i,a in enumerate(q))+'(check-sat)'
  r=ev(self.k,s.encode()).decode().strip(); assert r in ('sat','unsat','unknown'),r
  core=tuple(q[int(x[1:])] for x in ev(self.k,b'(get-unsat-core)').decode().strip('()\n ').split()) if r=='unsat' else ()
  return r,core
# Only free integer constants a,b,c,d are renamed; bound x and function f remain fixed.
import re,itertools
names='abcd'; perms=[dict(zip(names,p)) for p in itertools.permutations(names)]
def rename(s,p):return re.sub(r'\b[abcd]\b',lambda m:p[m[0]],s)
def key(q):return tuple(sorted(set(q)))
class Cache:
 def __init__(self,solver,mode):self.s=solver;self.mode=mode;self.answers={};self.cores=set();self.hot={};self.count=Counter()
 def check(self,q,family):
  q=key(q); qs=set(q)
  def done(r,path):
   self.count[path]+=1
   if r!='unknown':self.answers[q]=r
   return r,path
  if self.mode and q in self.answers:return done(self.answers[q],'exact')
  if self.mode>=2:
   for c in self.cores:
    if c<=qs:return done('unsat','dependency')
  if self.mode>=3:
   for c in self.cores:
    for p in perms:
     if all(rename(a,p) in qs for a in c):return done('unsat','rename')
  if self.mode>=4 and family in self.hot:
   # learn axiom names from actual solver core; replay on changed ground facts
   small=tuple(a for a in q if not a.startswith('(forall') or a in self.hot[family])
   if small!=q:
    self.count['localized_calls']+=1;r,c=self.s.run(small)
    if r=='unsat':self.cores.add(frozenset(c));return done(r,'localized')
  self.count['full_calls']+=1;r,c=self.s.run(q)
  if r=='unsat':
   self.cores.add(frozenset(c));self.hot[family]=set(a for a in c if a.startswith('(forall'))
  return done(r,'full')
ax='(forall ((x Int)) (! (>= (f x) (+ x 1)) :pattern ((f x))))'
noise=[f'(forall ((x Int)) (! (>= (f (+ x {i})) (+ x {i})) :pattern ((f (+ x {i})))))' for i in []] # noise below uses independent ground facts
# benign quantified axioms about f at unrelated offsets, logically implied by main axiom
noise=[f'(forall ((x Int)) (>= (f x) (- x {i})))' for i in range(1,21)]
def query(v,k):return [ax,*noise,f'(= {v} {k})',f'(<= (f {v}) {k})']
work=[('f',query('a',0)),('f',query('a',0)),('f',query('a',0)+['(= d 42)']),('f',query('b',0)),('f',query('c',1)),('f',['(= a 0)', '(<= (f a) 0)']),('f',['(= a 0)','(<= (f a) 2)'])]
for k in range(2,32):
 q=query('abcd'[k%4],k);work.extend([('f',q),('f',q),('f',q+[f'(= d {k})'] if 'abcd'[k%4]!='d' else q+['(= a 99)'])])
if __name__=='__main__':
 results=[]; oracle=None
 for mode in range(5):
  s=Solver(); c=Cache(s,mode);t=perf_counter_ns(); got=[c.check(q,f) for f,q in work];ms=(perf_counter_ns()-t)/1e6;s.close()
  statuses=[r for r,p in got]
  if oracle is None:oracle=statuses
  assert statuses==oracle
  results.append(dict(mode=mode,ms=ms,counts=dict(c.count),first_paths=got[:7]))
 print(json.dumps(dict(requests=len(work),statuses=dict(Counter(oracle)),runs=results),indent=2))
