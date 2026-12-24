"""Tiny typed lambda calculus + LR(1) check + parser for a controlled-English fragment."""
import itertools, re
from dataclasses import dataclass
from typing import Any
# ---------- types: 'e','t', or ('->',a,b)
def fn(*ts):
    r=ts[-1]
    for a in reversed(ts[:-1]): r=('->',a,r)
    return r
E,T='e','t'; ET=fn(E,T); Q=fn(ET,T)          # Q = <et,t>: NPs AND verbs
def ty(t):
    if isinstance(t,str): return t
    return '⟨%s,%s⟩'%(ty(t[1]),ty(t[2]))
# ---------- terms (tuples)
# ('v',name) ('lam',x,type,b) ('app',f,a) ('top',) ('not',p) ('and',p,q) ('imp',p,q)
# ('q',kind,x,sort,body) kind: all|ex|('=',n)|('<=',n)|('>=',n)
# ('eq',a,b) ('fun',name,a) ('rel',name,a,b) ('ref',noun) ('lab',L) ('name',c)
# ('win',lo,hi,x,y) lo<=t(x)-t(y)<=hi  ('in',x,m)  ('apart',d,x,y)
_c=itertools.count()
def fresh(b='x'): return '%s_%d'%(b,next(_c))
V=lambda n:('v',n)
def lam(ty_,f,b='x'):
    x=fresh(b); return ('lam',x,ty_,f(V(x)))
def app(f,*a):
    for z in a: f=('app',f,z)
    return f
def subst(t,x,s):
    k=t[0]
    if k=='v': return s if t[1]==x else t
    if k=='lam': return t if t[1]==x else ('lam',t[1],t[2],subst(t[3],x,s))
    if k=='q': return t if t[2]==x else ('q',t[1],t[2],t[3],subst(t[4],x,s))
    return tuple(subst(c,x,s) if isinstance(c,tuple) and c and isinstance(c[0],str) and k!='const' else c for c in t)
def rename(t):
    k=t[0]
    if k=='lam': y=fresh(t[1].split('_')[0]); return ('lam',y,t[2],rename(subst(t[3],t[1],V(y))))
    if k=='q': y=fresh(t[2].split('_')[0]); return ('q',t[1],y,t[3],rename(subst(t[4],t[2],V(y))))
    return tuple(rename(c) if isinstance(c,tuple) and c and isinstance(c[0],str) else c for c in t)
KIDS={'app','not','and','imp','q','lam','eq','fun','rel','win','in','apart'}
def nf(t):
    k=t[0]
    if k=='app':
        f=nf(t[1]);a=nf(t[2])
        return nf(subst(f[3],f[1],rename(a))) if f[0]=='lam' else ('app',f,a)
    if k=='lam': return ('lam',t[1],t[2],nf(t[3]))
    if k=='q': return ('q',t[1],t[2],t[3],nf(t[4]))
    if k=='and':
        a,b=nf(t[1]),nf(t[2])
        return b if a==('top',) else a if b==('top',) else ('and',a,b)
    if k in('not',): return ('not',nf(t[1]))
    if k in('imp','eq'): return (k,nf(t[1]),nf(t[2]))
    if k=='fun': return ('fun',t[1],nf(t[2]))
    if k=='rel': return ('rel',t[1],nf(t[2]),nf(t[3]))
    if k=='win': return ('win',t[1],t[2],nf(t[3]),nf(t[4]))
    if k=='in': return ('in',nf(t[1]),nf(t[2]))
    if k=='apart': return ('apart',t[1],nf(t[2]),nf(t[3]))
    return t
def typeof(t,g=()):
    g=dict(g);k=t[0]
    def need(x,w):
        r=typeof(x,g)
        if r!=w: raise TypeError('want %s got %s in %r'%(ty(w),ty(r),x))
    if k=='v': return g[t[1]]
    if k=='lam': return ('->',t[2],typeof(t[3],{**g,t[1]:t[2]}))
    if k=='app':
        f=typeof(t[1],g);a=typeof(t[2],g)
        if isinstance(f,str) or f[1]!=a: raise TypeError('app %s to %s'%(ty(f),ty(a)))
        return f[2]
    if k=='top': return T
    if k=='q': 
        r=typeof(t[4],{**g,t[2]:E}); assert r==T; return T
    if k=='not': need(t[1],T);return T
    if k in('and','imp'): need(t[1],T);need(t[2],T);return T
    if k in('eq','in'): need(t[1],E);need(t[2],E);return T
    if k=='rel': need(t[2],E);need(t[3],E);return T
    if k in('win',): need(t[3],E);need(t[4],E);return T
    if k=='apart': need(t[2],E);need(t[3],E);return T
    if k=='after': need(t[1],E);need(t[2],E);return T
    if k=='holds': [need(u,E) for u in t[2:]];return T
    if k=='fun': need(t[2],E);return E
    if k in('ref','lab','name'): return E
    raise TypeError(k)
# ---------- post-passes
def fixcount(t):
    """count binder gets the event sort, then the one-point rule removes the inner exists"""
    if not isinstance(t,tuple): return t
    if t[0]=='q' and t[3]=='event':
        x=t[2]; found=[]
        def go(u):
            if isinstance(u,tuple) and u and u[0]=='q' and u[1]=='ex':
                cs=conj(u[4]); hit=[c for c in cs if c==('eq',V(u[2]),V(x))]
                if hit:
                    found.append(u[3]); rest=[c for c in cs if c not in hit]
                    return subst(mk(rest),u[2],V(x))
            if isinstance(u,tuple): return tuple(go(c) for c in u)
            return u
        b=go(t[4]); assert len(found)==1
        return ('q',t[1],x,found[0],fixcount(b))
    return tuple(fixcount(c) for c in t)
def conj(t): return conj(t[1])+conj(t[2]) if t[0]=='and' else [] if t==('top',) else [t]
def mk(cs):
    if not cs: return ('top',)
    r=cs[-1]
    for c in reversed(cs[:-1]): r=('and',c,r)
    return r
class Err(Exception): pass
def resolve(t,lex,env=()):
    """definites: exactly one enclosing binder of that noun, or a declared unique individual"""
    k=t[0]
    if k=='q': return ('q',t[1],t[2],t[3],resolve(t[4],lex,env+((t[2],t[3]),)))
    if k=='ref':
        hits=[x for x,s in env if s==t[1]]
        if t[1] in lex['unique'] and not hits: return ('name',t[1])
        if len(hits)==1: return V(hits[0])
        raise Err("'the %s' has %s antecedents here"%(t[1],len(hits) or 'no'))
    if k=='lab':
        hits=[x for x,s in env if x.split('_')[0]==t[1]]
        if len(hits)!=1: raise Err('label %s unbound'%t[1])
        return V(hits[0])
    return tuple(resolve(c,lex,env) if isinstance(c,tuple) and c and isinstance(c[0],str) else c for c in t)
def pretty(t):
    names={};used=set()
    def nm(x,s=None):
        if x not in names:
            b=x.split('_')[0]
            if s and b in('x','e'): b=s[0]
            c=b;i=2
            while c in used: c=b+str(i);i+=1
            used.add(c);names[x]=c
        return names[x]
    def p(t,par=False):
        k=t[0]
        if k=='v': return nm(t[1])
        if k=='lam': return 'λ%s. %s'%(nm(t[1]),p(t[3]))
        if k=='app': return '%s(%s)'%(p(t[1],True),p(t[2]))
        if k=='top': return '⊤'
        if k=='not': return '¬('+p(t[1])+')'
        if k=='q':
            x=nm(t[2],t[3]);b=p(t[4],t[4][0]!='q')
            if t[1]=='all': return '∀%s:%s. %s'%(x,t[3],p(t[4]))if t[4][0]in('q','imp')else'∀%s:%s. %s'%(x,t[3],b)
            if t[1]=='ex':
                s='∃%s:%s. %s'%(x,t[3],p(t[4])); return '('+s+')' if par else s
            return '#{%s:%s | %s} %s %d'%(x,t[3],p(t[4]),{'=':'=','<=':'≤','>=':'≥'}[t[1][0]],t[1][1])
        if k=='and':
            s=' ∧ '.join(p(c,c[0]=='imp' or c[0]=='q' and c[1] in('ex','all')) for c in conj(t)); return '('+s+')' if par else s
        if k=='imp':
            s='%s → %s'%('('+p(t[1])+')' if t[1][0] in('imp','q') and t[1][1]in('all','ex') or t[1][0]=='imp' else p(t[1]),p(t[2])); return '('+s+')' if par else s
        if k=='eq': return '%s = %s'%(p(t[1]),p(t[2]))
        if k=='neq': return '%s ≠ %s'%(p(t[1]),p(t[2]))
        if k=='fun': return '%s(%s)'%(t[1],p(t[2]))
        if k=='rel': return '%s(%s, %s)'%(t[1],p(t[2]),p(t[3]))
        if k=='win':
            lo,hi=t[1],t[2];d='τ(%s) − τ(%s)'%(p(t[3]),p(t[4]))
            return ('%d ≤ %s'%(lo,d))+('' if hi is None else ' ≤ %d'%hi)
        if k=='in': return '%s during %s'%(p(t[1]),p(t[2]))
        if k=='after': return 'τ(%s) < τ(%s)'%(p(t[2]),p(t[1]))
        if k=='holds': return '%s(%s) at τ(%s)'%(t[1],', '.join(p(u) for u in t[2:-1]),p(t[-1]))
        if k=='apart': return '|τ(%s) − τ(%s)| ≥ %d'%(p(t[2]),p(t[3]),t[1])
        if k=='ref': return 'the.%s'%t[1]
        if k=='lab': return t[1]
        if k=='name': return t[1]
        return repr(t)
    return p(t)
