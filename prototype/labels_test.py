import random,itertools
from labels import *
import labels,log,worlds
inm=lambda e,m:m['t']<=e['t']<=m['end']
A=lambda W,r,by='server':[a for a in W['answer'] if a['of']==r['id'] and a['by']==by]
L=lambda W,r:[a for a in W['log'] if a['of']==r['id'] and a['by']=='server']
M=lambda W:W['maintenance'];R=lambda W:W['request']
an_=lambda W,e:any(inm(e,m) for m in M(W))
ot=lambda r,l:0<=l['t']-r['t']<=200
# reading -> (independent check written by hand, sentences that should mean it)
READ={
'1 answer in maintenance':(lambda W:not any(an_(W,a) for r in R(W) for a in A(W,r)),
  ["During every maintenance, the server must not answer any request.",
   "For every maintenance X, during X, the server must not answer any request.",
   "The server must not answer any request with an answer X such that X happens during any maintenance.",
   "No answer by the server may happen during any maintenance."]),
'1 request in maintenance':(lambda W:not any(an_(W,r) and A(W,r) for r in R(W)),
  ["The server must not answer any request that arrives during any maintenance.",
   "The server must not answer any request X such that X arrives during any maintenance."]),
'2 count in the window':(lambda W:all(sum(ot(r,l) for l in L(W,r))==1 for r in R(W)),
  ["The server must log every request within 200 ms after the request, exactly 1 time in that period."]),
'2 count of all':(lambda W:all(len(L(W,r))==1 and ot(r,L(W,r)[0]) for r in R(W)),
  ["The server must log every request exactly 1 time in total, within 200 ms after the request."]),
'3 any, answers':(lambda W:sum(any(an_(W,a) for a in A(W,r)) for r in R(W))>=2,
  ["The server must answer at least 2 requests, each answer during a maintenance."]),
'3 one, answers':(lambda W:any(sum(any(inm(a,m) for a in A(W,r)) for r in R(W))>=2 for m in M(W)),
  ["There is a maintenance during which the server must answer at least 2 requests.",
   "There is a maintenance X such that during X, the server must answer at least 2 requests."]),
'3 any, requests':(lambda W:sum(an_(W,r) and bool(A(W,r)) for r in R(W))>=2,
  ["The server must answer at least 2 requests, each request arriving during a maintenance."]),
'3 one, requests':(lambda W:any(sum(inm(r,m) and bool(A(W,r)) for r in R(W))>=2 for m in M(W)),
  ["There is a maintenance X such that the server must answer at least 2 requests that arrive during X.",
   "There is a maintenance X such that the server must answer at least 2 requests Y such that Y arrive during X."]),
'outside, request':(lambda W:all(an_(W,r) or any(ot(r,a) for a in A(W,r)) for r in R(W)),
  ["The server must answer every request that arrives outside every maintenance within 200 ms after the request.",
   "The server must answer every request X such that X arrives outside every maintenance within 200 ms after the request."]),
'outside, answer':(lambda W:all(any(not an_(W,a) for a in A(W,r)) for r in R(W)),
  ["The server must answer every request with an answer X such that X happens outside every maintenance."]),
'2 logs, all in maintenance':(lambda W:all(len(L(W,r))==2 and all(an_(W,l) for l in L(W,r)) for r in R(W)),
  ["The server must log every request exactly 2 times in total, each log during a maintenance."]),
'at most 2 in total':(lambda W:all(len(L(W,r))<=2 and all(ot(r,l) for l in L(W,r)) for r in R(W)),
  ["The server must log every request at most 2 times in total, within 200 ms after the request."]),
}
OLD=["The server must not answer any request during any maintenance.",
 "The server must log every request within 200 ms after the request exactly 1 time.",
 "The server must answer at least 2 requests during a maintenance.",
 "The server must answer every request outside every maintenance within 200 ms after the request.",
 "The server must answer every request during a maintenance.",
 "When a deploy fails, the server must not answer any request within 10 s after the failure.",
 "The server must log every request exactly 1 time within 200 ms after the request.",
 "The server must answer at least 2 requests that arrive during a maintenance.",
 "The server must log every request exactly 2 times during a maintenance.",
 "At least 2 admins must approve a deploy during a maintenance.",
 "No server may answer any request during any maintenance.",
 "The server must answer every request within 200 ms after the request during a maintenance."]
def canon(t):   # rename bound variables, sort conjuncts
    def go(t,env,d):
        k=t[0]
        if k=='q':
            v='v%d'%d; return ('q',t[1],v,t[3],go(t[4],{**env,t[2]:v},d+1))
        if k=='v': return ('v',env.get(t[1],t[1]))
        if k=='and': return ('AND',tuple(sorted((go(c,env,d) for c in conj(t)),key=repr)))
        return tuple(go(c,env,d) if isinstance(c,tuple) and c and isinstance(c[0],str) else c for c in t)
    return go(t,{},0)
def prep(W):
    W=dict(W); W['@']={o['id']:o for k,v in W.items() if k not in('has','covers') for o in v}
    W['#owned']=set(W['has']);W['#covers']=set(W['covers']); return W
if __name__=='__main__':
    print('rules',len(G),'states',NST,'conflicts',len(CONF))
    F={}
    for k,(o,ss) in READ.items():
        print('\n['+k+']')
        for s in ss:
            try: F[s]=compile_(s); print('  ',s,'\n       ',pretty(F[s]))
            except Exception as e: print('  !!',s,type(e).__name__,e)
        c=[canon(F[s]) for s in ss if s in F]; print('   same formula:',[x==c[0] for x in c])
    def dense(rng):      # answers, logs and maintenance windows packed together, so the readings come apart
        W={so:[] for so in ('server','client','admin','service','owner','token','span','deploy','failure','retry','approval','has','covers')}
        W['server']=[{'id':'server'}]
        W['request']=[dict(id='r%d'%i,t=rng.choice([0,50,100,300,400,500]),sender='c') for i in range(rng.randint(1,3))]
        W['maintenance']=[dict(id='m%d'%i,t=(a:=rng.randrange(0,700,50)),end=a+rng.choice([0,50,150])) for i in range(rng.randint(0,3))]
        for so in('answer','log'): W[so]=[dict(id=so+str(i),of=(r:=rng.choice(W['request']))['id'],t=r['t']+rng.choice([0,50,150,200,250,300]),by='server') for i in range(rng.randint(0,5))]
        return W
    N=20000;rng=random.Random(11);bad={s:0 for s in F};fired={k:0 for k in READ}
    pairs=[('1 answer in maintenance','1 request in maintenance'),('2 count in the window','2 count of all'),('3 any, answers','3 one, answers'),('3 any, requests','3 one, requests'),('outside, request','outside, answer')]
    diff={p:0 for p in pairs}
    for i in range(2*N):
        if i==N: print('\nsparse set done, readings differ in:',{' / '.join(p):d/N for p,d in diff.items()}); diff={p:0 for p in pairs};fired={k:0 for k in READ}
        W=prep(worlds.make(rng) if i<N else dense(rng))
        v={k:bool(o(W)) for k,(o,_) in READ.items()}
        for k in v: fired[k]+=v[k]
        for p in pairs: diff[p]+=v[p[0]]!=v[p[1]]
        for k,(o,ss) in READ.items():
            for s in ss:
                if s in F: bad[s]+=bool(log.ev(F[s],W,{}))!=v[k]
    print('\n%d random histories x %d sentences; wrong verdicts:'%(2*N,len(F)),sum(bad.values()),{s:b for s,b in bad.items() if b})
    print('reading true in (share):',{k:round(x/N,3) for k,x in fired.items()}); print('readings differ in:',{' / '.join(p):d/N for p,d in diff.items()})
    print('\nold wordings')
    for s in OLD:
        try: compile_(s); print('  ACCEPTED',s)
        except Two as e:
            print('  refused:',s,'\n    ',e.why)
            for k,r in e.rw.items():
                try: compile_(r); ok='ok'
                except Exception as x: ok='!! '+str(x)[:90]
                print('      [%s] %s  %s'%(k,r,ok))
        except Err as e: print('  other error',s,e)
    print('\nmisuse')
    for s in ["When a deploy fails, within 10 s after the failure, the server must not answer any request.","The server must answer every request X within 200 ms after the request.","The server must not answer any request X such that Y arrives during any maintenance.",
      "There is a maintenance X such that the server must answer at least 2 requests during X.","No answer X by the server may happen during any maintenance.",
      "The server must not answer any request with a log X such that X happens during any maintenance.","During every maintenance, every service has exactly 1 owner.",
      "There is a maintenance X such that the server must answer at least 2 requests X such that X arrive during a maintenance."]:
        try: print('  ACCEPTED',s,pretty(compile_(s)))
        except Exception as e: print('  refused',s,'--',str(e)[:140])
    print('\npins')
    P=[("The server must not answer any request during any maintenance.",['during -> answer'],"During every maintenance, the server must not answer any request."),
     ("The server must answer at least 2 requests during a maintenance.",['during -> request','maintenance: one'],"There is a maintenance X such that the server must answer at least 2 requests that arrive during X."),
     ("The server must answer at least 2 requests during a maintenance.",['during -> request'],None),
     ("The server must not answer any request that arrives during any maintenance.",['during -> answer'],None),
     ("The server must not answer any deploy during any maintenance.",['during -> request'],None)]
    for s,p,w in P:
        try: f=pin(s,p); print('  ',s,p,'same as the rewrite:',canon(f)==canon(compile_(w)))
        except Err as e: print('  ',s,p,'--',e)
