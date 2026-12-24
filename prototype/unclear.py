"""Readings the answer-key author found unclear: how often do they change the verdict?"""
import random,worlds
from oracle_path import ORACLE
def t_in(e,m): return m['t']<=e['t']<=m['end']
def reqs(W): return W['request']
def ans(W,r,by='server'): return [a for a in W['answer'] if a['of']==r['id'] and (by is None or a['by']==by)]
ALT={
 '2':('the request, not the answer, is during the maintenance',lambda W:not any(t_in(r,m) and ans(W,r) for r in reqs(W) for m in W['maintenance'])),
 '22':('the request, not the answer, is during the maintenance',lambda W:not any(t_in(r,m) and ans(W,r,None) for r in reqs(W) for m in W['maintenance'])),
 '28':('the request itself is during a maintenance',lambda W:all(any(t_in(r,m) for m in W['maintenance']) and any(0<=a['t']-r['t']<=200 for a in ans(W,r)) for r in reqs(W))),
 '29':('both answers fall in the same maintenance',lambda W:any(sum(any(t_in(a,m) for a in ans(W,r)) for r in reqs(W))>=2 for m in W['maintenance'])),
 '26':('one log in the whole history, and it is on time',lambda W:all((lambda L:len(L)==1 and 0<=L[0]['t']-r['t']<=200)([l for l in W['log'] if l['of']==r['id'] and l['by']=='server']) for r in reqs(W))),
}
N=20000;rng=random.Random(5);d={k:0 for k in ALT}
for _ in range(N):
    W=worlds.make(rng)
    for k,(n,f) in ALT.items(): d[k]+= bool(ORACLE[k](W))!=bool(f(W))
for k,(n,f) in ALT.items(): print(k,'%d of %d differ'%(d[k],N),'|',n)
