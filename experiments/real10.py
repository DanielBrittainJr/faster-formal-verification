"""Syntax fingerprints, not typed terms. SMTScope parse.rs mk_proof uses last field as result."""
import pathlib,sys,json,subprocess,tempfile,collections,hashlib

def inventory(path):
 terms={}; found=[]; missing=0
 for line in path.open(errors='replace'):
  f=line.split()
  if len(f)<3: continue
  tag,i,op,*args=f
  if tag=='[mk-app]':
   children=[terms.get(a) for a in args]; terms[i]=(op,tuple(children)) if all(c is not None for c in children) else None
  elif tag in ('[mk-var]','[mk-quant]'): terms[i]=None
  elif tag=='[attach-meaning]' and i in terms and terms[i] is not None: terms[i]=('literal:'+op+':'+ ' '.join(args),())
  elif tag=='[mk-proof]' and op=='lemma' and args:
   term=terms.get(args[-1]);
   if term is None: missing+=1;continue
   def render(t):return '('+t[0]+''.join(' '+render(c) for c in t[1])+')'
   try: found.append(render(term))
   except RecursionError:missing+=1
 return found,missing
if __name__=='__main__':
 files=sorted(pathlib.Path(sys.argv[1]).rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]; rows=[]; occurrences=collections.defaultdict(collections.Counter)
 with tempfile.TemporaryDirectory() as tmp:
  for p in files:
   trace=pathlib.Path(tmp)/'trace.log'
   try:
    r=subprocess.run([sys.executable,'real09.py','--one',str(p),str(trace)],capture_output=True,text=True,timeout=15); meta=json.loads(r.stdout); found,missing=inventory(trace)
    for s in found:occurrences[s][p.name]+=1
    rows.append(dict(file=p.name,status=meta['status'],events=meta['lemma_events'],resolved=len(found),skipped=missing,unique=len(set(found))))
   except Exception as e:rows.append(dict(file=p.name,error=str(e)))
   print(rows[-1],flush=True)
   if trace.exists():trace.unlink()
 shared=[dict(expression=s,files=dict(c),events=sum(c.values())) for s,c in occurrences.items() if len(c)>1];shared.sort(key=lambda x:-x['events'])
 out=dict(rows=rows,distinct=len(occurrences),shared=shared);pathlib.Path('results10.json').write_text(json.dumps(out,indent=2));print('distinct',len(occurrences),'shared',len(shared),'shared events',sum(x['events'] for x in shared))
