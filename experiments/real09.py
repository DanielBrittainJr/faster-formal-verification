"""Trace-level lemma inventory, not a proof checker or complete SMTScope parser."""
import pathlib,sys,json,hashlib,subprocess,tempfile,collections,re
from solver import bind,S,cfg,ctx,dc,destroy,ev
from real05 import parse,OPTIONS

def one(p,trace):
 setp=bind('Z3_global_param_set',None,S,S)
 for k,v in [('trace','true'),('proof','true'),('trace_file_name',str(trace))]:setp(k.encode(),v.encode())
 d,a=parse(p); c=cfg(); k=ctx(c);dc(c)
 try: status=ev(k,(OPTIONS+'\n'+'\n'.join(d)+'\n'+'\n'.join('(assert '+x+')' for x in a)+'\n(check-sat)').encode()).decode().strip()
 finally:destroy(k)
 counts=collections.Counter(); lemmas=[]
 for line in trace.open(errors='replace'):
  if line.startswith('[mk-proof] '):
   fields=line.split(); counts[fields[2]]+=1
   if fields[2]=='lemma':lemmas.append(line.strip())
 return dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),status=status,trace_bytes=trace.stat().st_size,proof_events=sum(counts.values()),lemma_events=len(lemmas),examples=lemmas[:5],proof_kinds=dict(counts))
if __name__=='__main__':
 if sys.argv[1]=='--one':print(json.dumps(one(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]))));sys.exit()
 files=sorted(pathlib.Path(sys.argv[1]).rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]; rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  for i,p in enumerate(files):
   try:
    r=subprocess.run([sys.executable,__file__,'--one',str(p),str(pathlib.Path(tmp)/f'{i}.log')],capture_output=True,text=True,timeout=15)
    row=json.loads(r.stdout) if r.returncode==0 else dict(file=p.name,error=(r.stdout+r.stderr)[-1000:])
   except subprocess.TimeoutExpired:row=dict(file=p.name,error='timeout')
   rows.append(row);print(row['file'],row.get('status'),row.get('lemma_events'),flush=True)
   pathlib.Path('results09.json').write_text(json.dumps(rows,indent=2))
