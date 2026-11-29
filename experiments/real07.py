"""Restricted structural candidate retrieval; all hits independently replayed.
Cache-a-lot: https://arxiv.org/abs/2504.07642
Not a general SMT-LIB substitution engine. No solver bypass claimed.
"""
import pathlib,sys,re,json,time,collections
from real05 import parse,solve
TOK=re.compile(r'[^\s()]+|[()]')
def constants(d,a):
 # Only simple free Int/Bool constants. Exclude names appearing in any
 # binder/definition conservatively by excluding all names in quantified/let assertions.
 out={}
 for s in d:
  m=re.fullmatch(r'\(declare-const ([^\s()]+) (Int|Bool)\)',s)
  if m:out[m[1]]=m[2]
 for s in (*d,*a):
  if s.startswith('(declare-const '):continue
  if re.search(r'\b(?:forall|exists|let|lambda|match|define-fun)\b',s):
   for t in TOK.findall(s):out.pop(t,None)
 return out
# For candidate generation only, allow all simple constants, even in binders.
# Replay in target signature is mandatory; never trust the syntactic match.
def candidates(d):
 return {m[1]:m[2] for s in d if (m:=re.fullmatch(r'\(declare-const ([^\s()]+) (Int|Bool)\)',s))}
def shape(s,c):return tuple(('var',c[t]) if t in c else ('literal',t) for t in TOK.findall(s))
def match(core,source,target,tc,limit=20000):
 index=collections.defaultdict(list)
 for s in target:index[shape(s,tc)].append(s)
 tables=[(s,index.get(shape(s,source),[])) for s in core]
 if any(not t for _,t in tables):return None,False,0
 tables.sort(key=lambda x:len(x[1])); steps=0
 def visit(i,m,used,selected):
  nonlocal steps
  if i==len(tables):return selected
  s,opts=tables[i]
  for t in opts:
   steps+=1
   if steps>limit:return None
   mm=m.copy(); uu=used.copy(); ok=True
   for x,y in zip(TOK.findall(s),TOK.findall(t)):
    if x in source:
     if (x in mm and mm[x]!=y) or (x not in mm and y in uu):ok=False;break
     mm[x]=y;uu.add(y)
   if ok:
    r=visit(i+1,mm,uu,selected+[t])
    if r is not None:return r
  return None
 return visit(0,{},set(),[]),True,steps

def run(root):
 files=sorted(root.rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]; cache=[]; rows=[]; controls=[]
 for p in files:
  d,a=parse(p); tc=candidates(d); base,core=solve(d,a,True); pairs=0; passes=0; steps=0; hits=[]; t=time.perf_counter()
  for name,sc,old in cache:
   pairs+=1; selected,passed,n=match(old,sc,a,tc);passes+=passed;steps+=n
   if selected is not None:
    status,_=solve(d,selected);hits.append(dict(source=name,replay=status,assertions=len(selected)))
    assert status!='unsat' or base=='unsat'
  rows.append(dict(file=p.name,baseline=base,pairs=pairs,shape_pass=passes,join_steps=steps,hits=hits,lookup_and_replay_ms=(time.perf_counter()-t)*1000));print(rows[-1],flush=True)
  if base=='unsat' and solve(d,core)[0]=='unsat':
   cache.append((p.name,tc,core))
   safe=constants(d,a); rename={k:'research07_fresh_'+str(i) for i,k in enumerate(sorted(safe))}; assert not any(v in s for v in rename.values() for s in (*d,*a))
   def ren(s):return TOK.sub(lambda m:rename.get(m[0],m[0]),s)
   dd=tuple(map(ren,d)); aa=tuple(map(ren,a)); selected,passed,n=match(core,tc,aa,candidates(dd)); status=solve(dd,selected)[0] if selected is not None else None
   controls.append(dict(file=p.name,renamed_constants=len(rename),core_changed=tuple(map(ren,core))!=tuple(core),matched=selected is not None,replay=status));print('control',controls[-1],flush=True)
 return dict(rows=rows,controls=controls)
if __name__=='__main__':pathlib.Path('results07.json').write_text(json.dumps(run(pathlib.Path(sys.argv[1])),indent=2))
