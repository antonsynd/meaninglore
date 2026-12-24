"""Bounded checking with Z3, and evaluation over a concrete log."""
from lang import *
import z3, itertools
CONTROL=LEX['control']
ENV_THING={'server':1,'client':1,'admin':2,'service':2,'owner':2,'token':2,'span':2}
def sorts_in(t,acc):
    if isinstance(t,tuple):
        if t and t[0]=='q': acc.add(t[3])
        for c in t: sorts_in(c,acc)
    return acc
ROLE={}   # event sort -> {role: target sort}
ROLE.update({'answer':{'by':'server','of':'request'},'retry':{'by':'client','of':'request'},'failure':{'of':'request'},
 'request':{'sender':'client'},'approval':{'by':'admin','of':'deploy'},'log':{'by':'server','of':'request'},'deploy':{},'maintenance':{}})
class World:
    def __init__(s,sizes,tag):
        s.k=sizes;s.tag=tag;s.vars={'env':[],'sys':[]};s.wf={'env':[],'sys':[]};s.obj={}
        for so,k in sizes.items():
            side=CONTROL.get(so,'env');s.obj[so]=[]
            for i in range(k):
                o={'id':(so,i),'p':z3.Bool('%s_%s%d'%(tag,so,i))}
                s.vars[side].append(o['p'])
                if so in('server','client','admin') or so in LEX['unique']: s.wf['env'].append(o['p'])
                if LEX['nouns'].get(so,'event')!='thing':
                    o['t']=z3.Int('%s_%s%d_t'%(tag,so,i));s.vars[side].append(o['t']);s.wf[side].append(o['t']>=0)
                    if LEX['nouns'].get(so)=='state':
                        o['end']=z3.Int('%s_%s%d_end'%(tag,so,i));s.vars[side].append(o['end']);s.wf[side].append(o['end']>=o['t'])
                    for r,tg in ROLE.get(so,{}).items():
                        v=z3.Int('%s_%s%d_%s'%(tag,so,i,r));o[r]=(tg,v);s.vars[side].append(v)
                        s.wf[side].append(z3.And(v>=0,v<max(sizes.get(tg,0),1)))
                        if tg in sizes: s.wf[side].append(z3.Implies(o['p'],z3.Or([z3.And(v==j,s.obj[tg][j]['p']) for j in range(sizes[tg])])))
                        if r=='of' and tg in sizes and LEX['nouns'].get(tg)=='event': # an event about X is not earlier than X
                            for j in range(sizes[tg]): s.wf[side].append(z3.Implies(z3.And(o['p'],v==j),o['t']>=s.obj[tg][j]['t']))
                s.obj[so].append(o)
    def term(s,t,g): # -> list of (guard, object)
        if t[0]=='v': return [(True,g[t[1]])]
        if t[0]=='name': return [(True,s.obj[t[1]][0])]
        if t[0]=='fun':
            out=[]
            for c,o in s.term(t[2],g):
                tg,v=o[t[1]]
                for j,x in enumerate(s.obj[tg]): out.append((z3.And(c,v==j),x))
            return out
    def ev(s,t,g={}):
        k=t[0]
        if k=='top': return z3.BoolVal(True)
        if k=='not': return z3.Not(s.ev(t[1],g))
        if k=='and': return z3.And(s.ev(t[1],g),s.ev(t[2],g))
        if k=='imp': return z3.Implies(s.ev(t[1],g),s.ev(t[2],g))
        if k=='q':
            bs=[(o['p'],s.ev(t[4],{**g,t[2]:o})) for o in s.obj[t[3]]]
            if t[1]=='all': return z3.And([z3.Implies(p,b) for p,b in bs])
            if t[1]=='ex': return z3.Or([z3.And(p,b) for p,b in bs])
            n=z3.Sum([z3.If(z3.And(p,b),1,0) for p,b in bs]);m=t[1][1]
            return {'=':n==m,'<=':n<=m,'>=':n>=m}[t[1][0]]
        two=lambda a,b,f:z3.Or([z3.And(c,d,f(x,y)) for c,x in s.term(a,g) for d,y in s.term(b,g)])
        if k=='eq': return two(t[1],t[2],lambda x,y:x['id']==y['id'])
        if k=='neq': return two(t[1],t[2],lambda x,y:x['id']!=y['id'])
        if k=='after': return two(t[1],t[2],lambda x,y:x['t']>y['t'])
        if k=='holds': raise Err('the solver does not know facts that last yet; check them on a story with facts.py')
        if k=='win': return two(t[3],t[4],lambda x,y:z3.And(t[1]<=x['t']-y['t'],True if t[2] is None else x['t']-y['t']<=t[2]))
        if k=='in': return two(t[1],t[2],lambda x,y:z3.And(y['t']<=x['t'],x['t']<=y['end']))
        if k=='apart': return two(t[2],t[3],lambda x,y:z3.Or(x['t']-y['t']>=t[1],y['t']-x['t']>=t[1]))
        if k=='rel': return two(t[2],t[3],lambda x,y:s.rel(t[1],x['id'],y['id']))
        raise Exception(k)
    def rel(s,name,a,b):   # stative relations: one free truth value per pair
        return z3.Bool('%s_%s_%s%d_%s%d'%(s.tag,name,a[0],a[1],b[0],b[1]))
def show(m,w,side):
    out=[]
    for so,os in w.obj.items():
        if CONTROL.get(so)!=side: continue
        for o in os:
            if z3.is_true(m.eval(o['p'],model_completion=True)):
                s='%s at %s'%(so,m.eval(o['t'],model_completion=True))
                if 'end' in o: s='%s from %s to %s'%(so,m.eval(o['t'],model_completion=True),m.eval(o['end'],model_completion=True))
                out.append(s)
    return out
def analyse(rules,sizes,extra=lambda w:[]):
    F=[compile_(r) for r in rules]
    # 1. plain satisfiability
    w=World(sizes,'a');s=z3.Solver();s.add(w.wf['env']+w.wf['sys']+[w.ev(f) for f in F]);sat=str(s.check())
    # 2. is there an environment history no system behaviour can meet?
    def trap(fs):
        w=World(sizes,'b');s=z3.Solver();s.set('timeout',120000)
        good=z3.And(w.wf['sys']+[w.ev(f) for f in fs]+extra(w))
        s.add(w.wf['env']);s.add(z3.ForAll(w.vars['sys'],z3.Not(good)))
        r=str(s.check());return r,(show(s.model(),w,'env') if r=='sat' else None)
    r,m=trap(F);core=None
    if r=='sat':
        core=list(range(len(F)))
        for i in list(core):
            c=[j for j in core if j!=i]
            if trap([F[j] for j in c])[0]=='sat': core=c
    return dict(plain=sat,trap=r,env=m,core=core)

if __name__=='__main__':
    A="The server must answer every request within 200 ms after the request."
    B="During every maintenance, the server must not answer any request."
    A2="The server must answer every request that arrives outside every maintenance within 200 ms after the request."
    L="Every answer must be at least 20 ms after the request of the answer."
    C="When a request fails, the sender of the request must retry the request within 10 s after the failure, exactly 3 times in that period."
    D="Every 2 retries of the same request must be at least 6 s apart."
    D5=D.replace('6 s','5 s')
    print('LR(1) states',NST,'conflicts',len(CONF),'rules',len(G))
    for r in (A,B,A2,L,C,D): print(r,'\n   ',pretty(compile_(r)))
    sz=dict(server=1,client=1,request=1,maintenance=1,answer=2)
    for n,rs in [('A',[A]),('A+B',[A,B]),('A2+B',[A2,B]),('A2+B+L',[A2,B,L]),('A+L',[A,L])]: print(n,analyse(rs,sz))
    sz=dict(client=1,request=1,failure=1,retry=4)
    for n,rs in [('C',[C]),('C+D',[C,D]),('C+D5',[C,D5])]: print(n,analyse(rs,sz))
    sz=dict(server=1,client=1,request=2,maintenance=2,answer=3)
    for n,rs in [('A+B big',[A,B]),('A2+B big',[A2,B]),('A2+B+L big',[A2,B,L])]: print(n,analyse(rs,sz))
    sz=dict(server=1,client=1,request=1,failure=1,maintenance=1,answer=1,retry=4)
    print('A,B,C,D5',analyse([A,B,C,D5],sz))
