"""Plant wrong meaning rules one at a time; do the histories expose each of them?"""
import sys,random
import lang,histories,worlds,log
from core import *
from histories import S
E_,ET_,Q_=lang.E,lang.ET,lang.Q
O={k:getattr(lang,k) for k in('within','during','times','quant','no','whenc','role','NOT','ent','verb')}
def mapt(f): # rewrite compiled formulas
    def go(t):
        if not isinstance(t,tuple): return t
        return f(tuple(go(c) for c in t))
    return go
inf=10**9
def neglow(t): return t[:4]+(neglow(t[4]),) if t[0]=='q' and t[1]=='ex' else ('not',t)
M={
 'window also allows earlier events':('f',mapt(lambda t:('win',-inf,t[2],t[3],t[4]) if t[:1]==('win',) and t[1]==0 else t)),
 'window works in both directions':('f',mapt(lambda t:('win',-t[2],t[2],t[3],t[4]) if t[:1]==('win',) and t[1]==0 and t[2] else t)),
 'window leaves out its last ms':('f',mapt(lambda t:('win',t[1],t[2]-1,t[3],t[4]) if t[:1]==('win',) and t[2] else t)),
 '"at least 20 ms after" leaves out 20':('f',mapt(lambda t:('win',t[1]+1,None,t[3],t[4]) if t[:1]==('win',) and t[2] is None else t)),
 '6 s apart must be more than 6 s':('f',mapt(lambda t:('apart',t[1]+1,t[2],t[3]) if t[:1]==('apart',) else t)),
 '"exactly n" read as "at least n"':('f',mapt(lambda t:('q',('>=',t[1][1]))+t[2:] if t[:1]==('q',) and t[1][0]=='=' else t)),
 '"every" also needs one to exist':('f',mapt(lambda t:('and',('q','ex')+t[2:4]+(('top',),),t) if t[:2]==('q','all') else t)),
 '"There is an N" read as "every N"':('f',lambda t:('q','all')+t[2:] if t[0]=='q' and t[1]=='ex' and t[2][0].isupper() else t),
 'time phrases ignored by counts':('f',mapt(lambda t:('q',t[1],t[2],t[3],mk([c for c in conj(t[4]) if c[0]!='win'])) if t[:1]==('q',) and isinstance(t[1],tuple) else t)),
 'relative clause joined by "and" under every':('p',dict(quant=lambda k,n,R=None:O['quant'](k,n,R) if R is None or k!='all' else lam(ET_,lambda P:(lambda x:('q','all',x,n,('and',app(R,V(x)),app(P,V(x)))))(fresh('x')),'P'))),
 '"no N may" means "some N does not"':('p',dict(no=lambda n:lam(ET_,lambda P:(lambda x:('q','ex',x,n,('not',app(P,V(x)))))(fresh('x')),'P'))),
 'negation dropped':('p',dict(NOT=lambda:lam(Q_,lambda W:W,'V'))),
 'negation takes narrow scope':('f',mapt(lambda t:neglow(t[1]) if t[:1]==('not',) and t[1][:2]==('q','ex') else t)),
 'subject ignored':('p',dict(role=lambda r,NP:O['role'](r,NP) if r=='of' or NP[0]!='lam' or 'name' not in repr(NP) and "'ref', 'server'" not in repr(NP) else lam(Q_,lambda W:W,'V'))),
 'failure not tied to its request':('f',mapt(lambda t:t[:4]+(t[4][2],) if t[:2]==('q','all') and t[3]=='failure' and t[4][0]=='imp' else t)),
 'retries compared across requests':('f',mapt(lambda t:('imp',t[1][1],t[2]) if t[:1]==('imp',) and t[1][:1]==('and',) and t[1][1][:1]==('neq',) else t)),
 'maintenance ends just before its end':('e',None),
 '"outside every" read as "outside some"':('f',mapt(lambda t:('q','ex',t[1][2],t[1][3],('not',t[1][4])) if t[:1]==('not',) and t[1][:2]==('q','ex') and t[1][3]=='maintenance' and t[1][4][0]=='in' else t)),
 'scope runs right to left':('swap',None),
}
def swapscope(t): # exchange the two outermost quantifiers when they are independent
    if t[0]=='q' and t[4][0]=='q' and t[4][1]!=t[1] and t[2] not in repr(t[4][3]):
        a,b=t,t[4]; return b[:4]+(a[:4]+(b[4],),)
    return t
def build(kind,x):
    for k,v in O.items(): setattr(lang,k,v)
    if kind=='p':
        for k,v in x.items():
            if v is not None: setattr(lang,k,v)
    out=[]
    for s in S:
        f=lang.compile_(s)
        if kind=='f': f=x(f)
        if kind=='swap': f=swapscope(f)
        out.append(f)
    for k,v in O.items(): setattr(lang,k,v)
    return out
if __name__=='__main__':
    names=list(M);part,parts,N=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])
    base=build('f',lambda t:t)
    for nm in names[part::parts]:
        kind,x=M[nm]
        ev0=log.ev
        try: F=build(kind if kind!='e' else 'f',x if kind!='e' else (lambda t:t))
        except Exception as e: print('BUILD FAIL',nm,type(e).__name__,e);continue
        if kind=='e':
            def ev(t,W,g):
                if t[0]=='in': 
                    a,b=log.term(t[1],W,g),log.term(t[2],W,g);return b['t']<=a['t']<b['end']
                return ev0(t,W,g)
            log.ev=ev
        res,first=histories.run(N,7,F)
        log.ev=ev0
        hit=[(i+1,sum(v for k,v in c.items() if k[0]!='agree')) for i,c in enumerate(res)]
        hit=[h for h in hit if h[1]]
        changed=sum(repr(a)!=repr(b) for a,b in zip(F,base))
        print('%-45s %s'%(nm,'CAUGHT by sentences '+', '.join('%d(%d)'%h for h in hit) if hit else 'MISSED'))
