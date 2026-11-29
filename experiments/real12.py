"""Approximate SMTScope ProofCost on chronological proof-event DAG, not frame-aware."""
import pathlib,sys,json,subprocess,tempfile,collections

def rank(path):
 latest={}; nodes=[]; users=[]; missing=0
 for line in path.open(errors='replace'):
  f=line.split()
  if len(f)<4 or f[0]!='[mk-proof]':continue
  _,ident,kind,*args=f; parents=[]
  for p in args[:-1]:
   if p in latest:parents.append(latest[p])
   else:missing+=1
  idx=len(nodes);nodes.append((kind,args[-1],parents));users.append(0)
  for p in parents:users[p]+=1
  latest[ident]=idx
 costs=[1.0]*len(nodes)
 for i,(_,_,parents) in enumerate(nodes):
  for p in parents:costs[i]+=costs[p]/users[p]
 grouped=collections.defaultdict(float)
 for i,(kind,result,_) in enumerate(nodes):
  if kind=='lemma':grouped[result]+=costs[i]
 return dict(proof_events=len(nodes),unresolved_edges=missing,lemma_result_ids=len(grouped),top=[dict(term=k,cost=v) for k,v in sorted(grouped.items(),key=lambda x:-x[1])[:10]])
if __name__=='__main__':
 files=sorted(pathlib.Path(sys.argv[1]).rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p))); rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  for p in files[:20]+[files[len(files)*i//6] for i in range(1,6)]:
   trace=pathlib.Path(tmp)/'trace.log'
   try:
    r=subprocess.run([sys.executable,'real09.py','--one',str(p),str(trace)],capture_output=True,text=True,timeout=12); meta=json.loads(r.stdout); row=dict(file=p.name,bytes=p.stat().st_size,status=meta['status'],**rank(trace))
   except Exception as e:row=dict(file=p.name,error=str(e))
   rows.append(row);print(row['file'],row.get('status'),row.get('top',[None])[0] if row.get('top') else None,flush=True)
   pathlib.Path('results12.json').write_text(json.dumps(rows,indent=2));trace.unlink(missing_ok=True)
