"""Deterministic pilot: smallest Verismo files from supplied SMT-LIB archive."""
import ctypes as C, pathlib, sys, time, json, hashlib, subprocess, statistics
from solver import cfg,ctx,dc,destroy,ev,z,bind
OPTIONS='''(set-option :auto_config false)
(set-option :smt.mbqi false)
(set-option :smt.case_split 3)
(set-option :smt.qi.eager_threshold 100.0)
(set-option :smt.delay_units true)
(set-option :smt.arith.solver 2)
(set-option :smt.arith.nl false)
(set-option :pi.enabled false)
(set-option :rewriter.sort_disjunctions false)
(set-option :timeout 10000)
'''
def solve(p):
 s=p.read_text(); s=s.removesuffix('(exit)\n'); c=cfg(); k=ctx(c); dc(c)
 try:
  t=time.perf_counter(); r=ev(k,(OPTIONS+s).encode()).decode().strip(); return r,(time.perf_counter()-t)*1000
 finally: destroy(k)
if __name__=='__main__':
 if sys.argv[1]=='--one': print(json.dumps(solve(pathlib.Path(sys.argv[2])))); sys.exit()
 root=pathlib.Path(sys.argv[1]); files=sorted(root.rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p))); rows=[]
 for p in files[:5]:
  row={'file':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'runs':[]}
  for _ in range(3):
   try:
    r=subprocess.run([sys.executable,__file__,'--one',str(p)],capture_output=True,text=True,timeout=15); row['runs'].append(json.loads(r.stdout) if r.returncode==0 else ['error',r.stdout+r.stderr])
   except subprocess.TimeoutExpired: row['runs'].append(['process_timeout',None])
  rows.append(row); print(row,flush=True)
 pathlib.Path('results04.json').write_text(json.dumps(rows,indent=2))
