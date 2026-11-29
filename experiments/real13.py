"""Proof-only cost projection inspired by SMTScope; not its full graph parser.
Stable event identities follow upstream TermStorage / TermIdToIdxMap.
"""
import collections,json,pathlib,sys,subprocess,tempfile,hashlib

def rank(path, disabled=frozenset()):
    terms={}; proofs={}; nodes=[]; users=[]; term_nodes=[]; scopes=[]; frame=0; next_frame=0; reused=0
    for line in path.open(errors='strict'):
        f=line.split()
        if not f: continue
        tag=f[0]
        if tag=='[push]':
            scopes.append(frame); next_frame+=1; frame=next_frame
        elif tag=='[pop]':
            for _ in range(int(f[1])):
                if not scopes: raise ValueError('unsupported frame transition')
                frame=scopes.pop()
        elif tag in ('[mk-app]','[mk-var]','[mk-quant]','[mk-lambda]'):
            # Keep event identity even if a raw ID is reused.
            ident=f[1]; args=f[3:] if tag=='[mk-app]' else []
            children=tuple(terms.get(a) for a in args)
            terms[ident]=len(term_nodes); term_nodes.append((tag,f[2],children,ident))
        elif tag=='[attach-meaning]' and f[1] in terms:
            i=terms[f[1]]; tag0,op,ch,ident=term_nodes[i]; term_nodes[i]=(tag0,' '.join(f[2:]),ch,ident)
        elif tag=='[mk-proof]':
            _,ident,kind,*args=f
            parents=tuple(proofs[p] for p in args[:-1]); result=terms[args[-1]]
            i=len(nodes); reused+=ident in proofs; proofs[ident]=i
            nodes.append((kind,result,parents,frame)); users.append(0)
            for p in parents: users[p]+=1
    costs=[0.0 if i in disabled else 1.0 for i in range(len(nodes))]
    for i,(_,_,parents,_) in enumerate(nodes):
        for p in parents: costs[i]+=costs[p]/users[p]
    grouped=collections.defaultdict(float)
    for i,(kind,result,_,_) in enumerate(nodes):
        if kind=='lemma': grouped[result]+=costs[i]
    def render(i,depth=0):
        if i is None or depth>40: return '?'
        tag,op,ch,_=term_nodes[i]
        if tag!='[mk-app]': return '?'+tag+':'+op
        return '('+op+''.join(' '+render(c,depth+1) for c in ch)+')'
    top=[]
    for i,c in sorted(grouped.items(),key=lambda x:-x[1])[:10]:
        top.append(dict(term=term_nodes[i][3],term_event=i,cost=c,expression_preview=render(i)[:2000]))
    return dict(proof_events=len(nodes),reused_proof_ids=reused,frames_observed=next_frame,lemma_result_events=len(grouped),top=top)

def test():
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'t'; p.write_text('[mk-app] #1 A\n[mk-proof] #2 asserted #1\n[mk-proof] #3 lemma #2 #1\n[mk-app] #1 B\n[mk-proof] #2 asserted #1\n[mk-proof] #3 lemma #2 #1\n')
        r=rank(p); assert r['lemma_result_events']==2 and [x['cost'] for x in r['top']]==[2,2]
        assert sorted(x['cost'] for x in rank(p,{0})['top'])==[1,2]
        p.write_text('[mk-app] #1 A\n[mk-proof] #2 asserted #1\n[mk-proof] #3 lemma #2 #1\n[mk-proof] #4 lemma #2 #1\n'); assert rank(p)['top'][0]['cost']==3
    print('3 regression checks passed')
if __name__=='__main__':
    test()
    if len(sys.argv)>1:
        p=pathlib.Path(sys.argv[1]); print(json.dumps(rank(p),indent=2))
