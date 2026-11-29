"""Top-level conjunction decomposition only; every result independently replayed."""
import pathlib,sys,json,re,hashlib,time
from real05 import parse,solve
from real07 import candidates,match

def split(s):
 if not s.startswith('(and ') or any(c in s for c in '|";'): return [s]
 tokens=re.findall(r'[^\s()]+|[()]',s); depth=0; start=2; out=[]
 for i in range(2,len(tokens)-1):
  t=tokens[i]; depth+=(t=='(')-(t==')')
  if depth==0: out.extend(split(' '.join(tokens[start:i+1]).replace('( ','(').replace(' )',')'))); start=i+1
 assert depth==0 and start==len(tokens)-1
 return out

def run(root):
 files=sorted(root.rglob('*.smt2'),key=lambda p:(p.stat().st_size,str(p)))[:20]; cache=[]; rows=[]
 for p in files:
  d,a=parse(p); base,_=solve(d,a); aa=tuple(x for s in a for x in split(s)); status,core=solve(d,aa,True); hits=[]; passes=0; steps=0
  for name,sc,old in cache:
   selected,passed,n=match(old,sc,aa,candidates(d)); passes+=passed;steps+=n
   if selected is not None: hits.append({'source':name,'replay':solve(d,selected)[0]})
  replay=solve(d,core)[0] if core else None
  if replay=='unsat':cache.append((p.name,candidates(d),core))
  row=dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),original=len(a),split=len(aa),baseline=base,status=status,core=len(core),replay=replay,shape_pass=passes,steps=steps,hits=hits);rows.append(row);print(row,flush=True)
  pathlib.Path('results08.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':run(pathlib.Path(sys.argv[1]))
