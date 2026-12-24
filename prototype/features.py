"""Does a feature-based (GPSG/HPSG-style) statement of the grammar keep the one-parse guarantee?
Schemas with a finite feature are expanded to a plain CFG, then compared with the hand-written 48 rules."""
import lang_v1 as lang
from collections import Counter
from functools import lru_cache
import sys
sys.setrecursionlimit(100000)
def conflicts(R):
    NT={l for l,_ in R}
    first={n:set() for n in NT};nul=set();ch=True
    while ch:
        ch=False
        for l,r in R:
            ok=True
            for s in r:
                f=first[s] if s in NT else {s}
                if not f<=first[l]: first[l]|=f;ch=True
                if s not in nul: ok=False;break
            if ok and l not in nul: nul.add(l);ch=True
    def fst(seq,la):
        o=set()
        for s in seq:
            o|=first[s] if s in NT else {s}
            if s not in nul: return o
        return o|{la}
    by={}
    for j,(l,_) in enumerate(R): by.setdefault(l,[]).append(j)
    def clos(I):
        I=set(I);st=list(I)
        while st:
            i,d,la=st.pop();r=R[i][1]
            if d<len(r) and r[d] in NT:
                for b in fst(r[d+1:],la):
                    for j in by[r[d]]:
                        if (j,0,b) not in I: I.add((j,0,b));st.append((j,0,b))
        return frozenset(I)
    s0=clos([(0,0,'$')]);S={s0};todo=[s0];bad=set()
    while todo:
        I=todo.pop();mv={};red={}
        for i,d,la in I:
            r=R[i][1]
            if d<len(r): mv.setdefault(r[d],[]).append((i,d+1,la))
            else: red.setdefault(la,set()).add(i)
        for la,rs in red.items():
            if len(rs)>1 or la in mv: bad.add((la,tuple(sorted(R[i] and (R[i][0],R[i][1]) for i in rs)),la in mv))
        for k in mv.values():
            J=clos(k)
            if J not in S: S.add(J);todo.append(J)
    return bad,len(S)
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
    lic={'every':'full','a':'full low','NUM':'full low','no':'full low','any':'neg'}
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
