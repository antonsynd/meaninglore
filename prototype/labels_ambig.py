# independent check of unambiguity: enumerate every derivation up to N words, look for duplicate strings
from labels import *
from functools import lru_cache
from collections import Counter
import sys
@lru_cache(None)
def gen(sym,n):          # multiset of strings of exactly n terminals derivable from sym, one entry per derivation
    if sym not in NT: return [(sym,)] if n==1 else []
    out=[]
    for l,r,_ in G:
        if l==sym: out+=seq(tuple(r),n)
    return out
@lru_cache(None)
def seq(r,n):
    if not r: return [()] if n==0 else []
    if len(r)==1: return gen(r[0],n)
    out=[]
    for k in range(0,n+1):
        if r[0]==r[-1] and k==n and r[0] in NT and len(r)==1: continue
        a=gen(r[0],k) if not(r[0] in('AS','ASN') and False) else []
        if a:
            b=seq(r[1:],n-k); out+=[x+y for x in a for y in b]
    return out
sys.setrecursionlimit(10000)
tot=0
for n in range(1,int(sys.argv[1])+1):
    g=gen('S',n);c=Counter(g);d=[s for s,k in c.items() if k>1];tot+=len(g)
    print(n,len(g),'duplicates',len(d))
print('total derivations',tot)
