"""Restricted reference model: conjunctions of strict integer inequalities."""
from solver import solve, match
from itertools import product
from collections import defaultdict, Counter
from time import perf_counter_ns
import json, random, platform, statistics

def key(q): return frozenset(q)
class Index:
    def __init__(self): self.root={}
    def add(self,core):
        node=self.root
        for e in sorted(core): node=node.setdefault(e,{})
        node[None]=True
    def contains(self,q):
        def visit(node):
            return None in node or any(e in node and visit(node[e]) for e in q)
        return visit(self.root)
class Cache:
    def __init__(self,mode): self.mode=mode; self.answers={}; self.cores=set(); self.index=Index(); self.count=Counter()
    def run(self,q):
        q=key(q)
        if self.mode and q in self.answers: r,path=self.answers[q],'exact'
        elif self.mode>=2 and (self.index.contains(q) if self.mode>=4 else any(c<=q for c in self.cores)): r,path='unsat','subset'
        elif self.mode>=3 and any(match(tuple(c),q) for c in self.cores): r,path='unsat','rename'
        else:
            r,c=solve(sorted(q)); path='solver'
            if r=='unsat': self.cores.add(key(c)); self.index.add(key(c))
        if r!='unknown': self.answers[q]=r
        self.count[path]+=1
        return r

def main():
    edges=list(product('abc',repeat=2)); graphs=[key(e for i,e in enumerate(edges) if m>>i&1) for m in range(512)]
    oracle=[solve(sorted(q))[0] for q in graphs]
    # Independently verify every learned core and all potential subset and renaming hits.
    cores={key(solve(sorted(q))[1]) for q,r in zip(graphs,oracle) if r=='unsat'}
    idx=Index()
    for c in cores: assert solve(sorted(c))[0]=='unsat'; idx.add(c)
    for q,r in zip(graphs,oracle):
        assert idx.contains(q)==any(c<=q for c in cores)
        assert not idx.contains(q) or r=='unsat'
        assert not any(match(tuple(c),q) for c in cores) or r=='unsat'
    rng=random.Random(42); order=list(range(512)); rng.shuffle(order); order+=order[:128]
    runs=[]
    for mode in range(5):
        times=[]
        for repeat in range(3):
            c=Cache(mode); t=perf_counter_ns(); got=[c.run(graphs[i]) for i in order]; times.append((perf_counter_ns()-t)/1e6)
            assert got==[oracle[i] for i in order]
        runs.append(dict(mode=mode,ms=times,median_ms=statistics.median(times),paths=dict(c.count)))
    print(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),graphs=512,cores=len(cores),requests=len(order),runs=runs),indent=2))
if __name__=='__main__':main()
