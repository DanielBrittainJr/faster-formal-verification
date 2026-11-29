"""Audit proof-only ancestry; not a complete SMT proof checker or SMTScope port."""
import collections,json,pathlib,sys

def audit(path):
    terms={}; proofs={}; nodes=[]; users=[]; expressions=[]
    for line in path.open():
        f=line.split()
        if not f: continue
        if f[0] in ('[mk-app]','[mk-var]','[mk-quant]','[mk-lambda]'):
            terms[f[1]]=len(expressions); expressions.append((f[0],f[2],tuple(terms.get(a,-1) for a in f[3:])))
        elif f[0]=='[mk-proof]':
            _,ident,kind,*args=f; parents=tuple(proofs[p] for p in args[:-1]); result=terms[args[-1]]
            proofs[ident]=len(nodes); nodes.append((kind,result,parents)); users.append(0)
            for p in parents: users[p]+=1
    costs=[1.]*len(nodes); flags=[]
    for i,(kind,result,parents) in enumerate(nodes):
        mask=(1 if kind=='asserted' else 2 if kind=='hypothesis' else 0)
        for p in parents:
            costs[i]+=costs[p]/users[p]; mask |= flags[p]
        flags.append(mask)
    groups=collections.defaultdict(list)
    for i,(kind,result,_) in enumerate(nodes):
        if kind=='lemma': groups[result].append(i)
    def ancestors(ids):
        seen=set(); stack=list(ids)
        while stack:
            i=stack.pop()
            if i in seen: continue
            seen.add(i); stack.extend(nodes[i][2])
        return seen
    rows=[]
    for result,ids in sorted(groups.items(),key=lambda kv:-sum(costs[i] for i in kv[1]))[:20]:
        a=ancestors(ids); kinds=collections.Counter(nodes[i][0] for i in a)
        rows.append(dict(term_event=result,cost=sum(costs[i] for i in ids),proof_ancestors=len(a),asserted_result_ids=len({nodes[i][1] for i in a if nodes[i][0]=='asserted'}),hypothesis_events=kinds['hypothesis'],ancestor_kinds=dict(kinds)))
    return dict(proof_events=len(nodes),lemma_groups=len(groups),lemma_events=sum(map(len,groups.values())),lemma_events_with_asserted_ancestor=sum(bool(flags[i]&1) for ids in groups.values() for i in ids),lemma_events_with_hypothesis_ancestor=sum(bool(flags[i]&2) for ids in groups.values() for i in ids),top=rows)
if __name__=='__main__': print(json.dumps(audit(pathlib.Path(sys.argv[1])),indent=2))
