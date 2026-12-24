"""Evaluate a compiled claim on a concrete, finite log; return the first counterexample."""
from lang import *
def ev(t,W,g):
    k=t[0]
    if k=='top': return True
    if k=='not': return not ev(t[1],W,g)
    if k=='and': return ev(t[1],W,g) and ev(t[2],W,g)
    if k=='imp': return not ev(t[1],W,g) or ev(t[2],W,g)
    if k=='q':
        d=W.get(t[3],[]);bs=(ev(t[4],W,{**g,t[2]:o}) for o in d)
        if t[1]=='all': return all(bs)
        if t[1]=='ex': return any(bs)
        n=sum(bs);return {'=':n==t[1][1],'<=':n<=t[1][1],'>=':n>=t[1][1]}[t[1][0]]
    T=lambda x:term(x,W,g)
    if k=='eq': return T(t[1])['id']==T(t[2])['id']
    if k=='neq': return T(t[1])['id']!=T(t[2])['id']
    if k=='after': return pos(T(t[1]))>pos(T(t[2]))
    if k=='holds': return W['!holds'](t[1],tuple(T(u)['id'] for u in t[2:-1]),pos(T(t[-1])))
    if k=='win' and t[1]==0 and 'seq' in T(t[3]) and T(t[3])['t']==T(t[4])['t']: return T(t[3])['seq']>=T(t[4])['seq']   # same scene: list order decides
    if k=='win': d=T(t[3])['t']-T(t[4])['t']; return t[1]<=d and (t[2] is None or d<=t[2])
    if k=='in': return T(t[2])['t']<=T(t[1])['t']<=T(t[2])['end']
    if k=='apart': return abs(T(t[2])['t']-T(t[3])['t'])>=t[1]
    if k=='rel': return (T(t[2])['id'],T(t[3])['id']) in W['#'+t[1]]
def pos(o): return o.get('seq',o.get('t'))      # place in the story, or time in a log
def term(t,W,g):
    if t[0]=='v': return g[t[1]]
    if t[0]=='name': return {'id':t[1]}
    o=term(t[2],W,g)
    if t[1] in('start','end'): return {'id':(t[1],o['id']),'t':o['t' if t[1]=='start' else 'end']}
    i=o[t[1]]
    return W['@'].get(i,{'id':i})
def cex(t,W,g={}):
    """walk the leading universals to the first failing binding"""
    if t[0]=='q' and t[1]=='all':
        for o in W.get(t[3],[]):
            r=cex(t[4],W,{**g,t[2]:o})
            if r is not None: return [o['id']]+r
        return None
    if t[0]=='imp': return None if not ev(t[1],W,g) else cex(t[2],W,g)
    return None if ev(t,W,g) else []
def world(events,**rels):
    W={'@':{}}
    for so,id_,kw in events: o={'id':id_,**kw};W.setdefault(so,[]).append(o);W['@'][id_]=o
    for r,v in rels.items(): W['#'+r]=set(v)
    return W
if __name__=='__main__':
    LOG=world([('request','r1',dict(t=0,sender='c1')),('answer','a1',dict(t=120,by='server',of='r1')),
     ('request','r2',dict(t=500,sender='c2')),('answer','a2',dict(t=740,by='server',of='r2')),
     ('request','r3',dict(t=900,sender='c1')),('answer','a3',dict(t=1100,by='server',of='r3'))])
    A=compile_("The server must answer every request within 200 ms after the request.")
    print('log:',cex(A,LOG))
    E=world([('admin','ana',{}),('admin','bo',{}),('deploy','d1',dict(t=0)),('deploy','d2',dict(t=5)),
     ('approval','p1',dict(t=1,by='ana',of='d1')),('approval','p2',dict(t=6,by='bo',of='d2'))])
    print('narrow admin:',cex(compile_("Every deploy must be approved by an admin."),E),' wide admin:',cex(compile_("There is an admin X such that X must approve every deploy."),E))
    # a toy text normaliser's alignment: "Dr. Li owes $5" ; the "$5" token is expanded to two spans by mistake, "Li" fine
    toks=[('token','Dr.',{}),('token','Li',{}),('token','owes',{}),('token','$5',{})]
    spans=[('span','s1',{}),('span','s2',{}),('span','s3',{}),('span','s4',{}),('span','s5',{})]
    TN=world(toks+spans,covers=[('s1','Dr.'),('s2','Li'),('s3','owes'),('s4','$5'),('s5','$5')])
    print('spans:',cex(compile_("Every token must be covered by exactly 1 span."),TN))
    print('spans at most 2:',cex(compile_("Every token must be covered by at most 2 spans."),TN))
    print('empty log (vacuous):',cex(A,world([])))
