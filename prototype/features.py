"""Does a feature-based (GPSG/HPSG-style) statement of the grammar keep the one-parse guarantee?
Schemas with a finite feature are expanded to a plain CFG, then compared with the hand-written 48 rules."""
import lang_v1 as lang
from lang import lr1
from collections import Counter
from functools import lru_cache
import sys
sys.setrecursionlimit(100000)
def conflicts(R):
    _,_,conf,states=lr1([(l,r,None) for l,r in R]); return conf,states
def strings(R,n):
    NT={l for l,_ in R}
    @lru_cache(None)
    def gen(s,k):
        if s not in NT: return ((s,),) if k==1 else ()
        return tuple(x for l,r in R if l==s for x in seq(r,k))
    @lru_cache(None)
    def seq(r,k):
        if not r: return ((),) if k==0 else ()
        if len(r)==1: return gen(r[0],k)
        out=[]
        for a in range(k+1):
            A=gen(r[0],a)
            if A:
                B=seq(r[1:],k-a);out+=[x+y for x in A for y in B]
        return tuple(out)
    return Counter(x for k in range(1,n+1) for x in gen('S',k))
ORIG=[(l,tuple(r)) for l,r,_ in lang.G]
# x: which determiners the context licenses. full = any order; low = no 'every'; neg = under negation
def schemas(strict=True,extra=()):
    S=[ # (template lhs, rhs, list of feature values)
     ('S','C .',['']),('C','M',['']),('C','when a n vi3 , M',['']),('C','thereis a n label suchthat M',['']),
     ('C','every2 npl ofsame n must be cmp DUR apart',['']),
     ('M','SU[x] must VP[x]',['full','low']),
     ('M','D mustnot VP[neg]',['']),('M','no n may VP[neg]',['']),
     ('M','SU[full] rel3 NP[full]',['']),
     ('SU[full]','every NR',['']),('SU[full]','D',['']),('SU[low]','cmp num NR',['']),
     ('NP[x]','every NR',['full']),('NP[x]','a NR',['full','low']),('NP[x]','cmp num NR',['full','low']),
     ('NP[x]','no n',['full','low']),('NP[x]','any n',['neg']),('NP[x]','D',['full','low','neg']),
     ('VP[x]','vt NP[x] AS[x]',['full','low','neg']),
     ('VP[x]','be vpp by NP[x] AS[x]',['full','low'] if strict else ['full','low','neg']),
     ('VP[x]','be relpp by NP[x]',['full'] if strict else ['full','low','neg']),
     ('VP[x]','be cmp DUR after the n of the n',['full'] if strict else ['full','low','neg']),
     ('NR','n',['']),('NR','n that rel3 OI',['']),('NR','n outside every n',['']),('OI','a n',['']),('OI','D',['']),
     ('D','the n',['']),('D','label',['']),('D','the fun of the n',['']),
     ('AS[x]','',['full','low','neg']),('AS[x]','A[x] AS[x]',['full','low','neg']),
     ('A[x]','within DUR after D',['full','low','neg']),
     ('A[x]','cmp num times',['full','low']),('A[x]','during a n',['full','low']),('A[x]','during any n',['neg']),
     ('DUR','num unit',['']),
    ]+list(extra)
    R=[]
    for l,r,vals in S:
        for v in vals: R.append((l.replace('[x]','[%s]'%v),tuple(r.replace('[x]','[%s]'%v).split())))
    return S,R
if __name__=='__main__':
    N=20
    o=strings(ORIG,N);print('hand-written: rules',len(ORIG),'conflicts',len(conflicts(ORIG)[0]),'strings up to',N,'tokens:',len(o))
    S,R=schemas();s=strings(R,N);c,ns=conflicts(R)
    print('feature version: schemas',len(S),'expanded rules',len(R),'conflicts',len(c),'strings',len(s),'same language up to',N,':',set(o)==set(s),'dups',sum(v>1 for v in s.values()))
    S,R=schemas(False);s=strings(R,N);c,ns=conflicts(R)
    print('gaps closed: schemas',len(S),'rules',len(R),'conflicts',len(c),'strings',len(s),'missing',len(set(o)-set(s)),'dups',sum(v>1 for v in s.values()))
    new=sorted(set(s)-set(o),key=len)[:4];print('   e.g.',[' '.join(x) for x in new])
    # object relative clauses (one finite gap), first without then with a time phrase inside
    for nm,ex in [('object relatives, no adverb inside',[('NR','n that D vt3',[''])]),
                  ('object relatives, adverb allowed inside',[('NR','n that D vt3',['']),('NR','n that D vt3 within DUR after D',[''])]),
                  ('subject relatives with active verbs and adverb inside',[('NR','n that vt3 D',['']),('NR','n that vt3 D within DUR after D',[''])])]:
        S,R=schemas(False,ex);c,ns=conflicts(R);s=strings(R,17)
        d=sorted((x for x,v in s.items() if v>1),key=len)
        print(nm,': conflicts',len(c),'ambiguous strings up to 17 tokens',len(d),'|',' '.join(d[0]) if d else '')
