"""Test sentences. S keeps the numbering of the blind answer key: 8 of its sentences were reworded on Dec 24, each to the
reading the key gave it. X adds sentences for the adopted wordings, each with a check written by hand from its meaning."""
inm=lambda e,m:m['t']<=e['t']<=m['end']
A=lambda W,r:[a for a in W['answer'] if a['of']==r['id'] and a['by']=='server']
L=lambda W,r:[a for a in W['log'] if a['of']==r['id'] and a['by']=='server']
am=lambda W,e:any(inm(e,m) for m in W['maintenance'])
ot=lambda r,l,d=200:0<=l['t']-r['t']<=d
R=lambda W:W['request']
fl=lambda W,r:[f for f in W['failure'] if f['of']==r['id']]
X=[
("For every maintenance X, during X, the server must not answer any request.",lambda W:not any(am(W,a) for r in R(W) for a in A(W,r))),
("The server must not answer any request with an answer X such that X happens during any maintenance.",lambda W:not any(am(W,a) for r in R(W) for a in A(W,r))),
("No answer by the server may happen during any maintenance.",lambda W:not any(am(W,a) for r in R(W) for a in A(W,r))),
("The server must not answer any request that arrives during any maintenance.",lambda W:not any(am(W,r) and A(W,r) for r in R(W))),
("The server must not answer any request X such that X arrives during any maintenance.",lambda W:not any(am(W,r) and A(W,r) for r in R(W))),
("The server must log every request exactly 1 time in total, within 200 ms after the request.",lambda W:all(len(L(W,r))==1 and ot(r,L(W,r)[0]) for r in R(W))),
("The server must log every request exactly 2 times in total, each log during a maintenance.",lambda W:all(len(L(W,r))==2 and all(am(W,l) for l in L(W,r)) for r in R(W))),
("There is a maintenance during which the server must answer at least 2 requests.",lambda W:any(sum(any(inm(a,m) for a in A(W,r)) for r in R(W))>=2 for m in W['maintenance'])),
("There is a maintenance X such that during X, the server must answer at least 2 requests.",lambda W:any(sum(any(inm(a,m) for a in A(W,r)) for r in R(W))>=2 for m in W['maintenance'])),
("There is a maintenance X such that the server must answer at least 2 requests that arrive during X.",lambda W:any(sum(inm(r,m) and bool(A(W,r)) for r in R(W))>=2 for m in W['maintenance'])),
("The server must answer at least 2 requests, each request arriving during a maintenance.",lambda W:sum(am(W,r) and bool(A(W,r)) for r in R(W))>=2),
("The server must answer every request X such that X arrives outside every maintenance within 200 ms after the request.",lambda W:all(am(W,r) or any(ot(r,a) for a in A(W,r)) for r in R(W))),
("The server must answer every request with an answer X such that X happens outside every maintenance.",lambda W:all(any(not am(W,a) for a in A(W,r)) for r in R(W))),
("When a request fails, within 10 s after the failure, the server must log the request.",lambda W:all(any(ot(f,l,10000) for l in L(W,r)) for r in R(W) for f in fl(W,r))),
("The server must log every request that has a token during a maintenance.",lambda W:all(any(am(W,l) for l in L(W,r)) for r in R(W) if any(a==r['id'] and any(b==t['id'] for t in W['token']) for a,b in W['has']))),
("When a request fails, the server must not log the request during any maintenance.",lambda W:not any(am(W,l) for r in R(W) if fl(W,r) for l in L(W,r))),
("When a request fails, the server must not log any request that arrives within 10 s after the failure.",lambda W:not any(ot(f,q,10000) and L(W,q) for r in R(W) for f in fl(W,r) for q in R(W))),
("Every log must come after an answer of the same request.",lambda W:all(any(a["t"]<l["t"] and a["of"]==l["of"] for a in W["answer"]) for l in W["log"])),
("Every log must come after an answer by the same server.",lambda W:all(any(a["t"]<l["t"] and a["by"]==l["by"] for a in W["answer"]) for l in W["log"])),
("Every log must come after the end of a maintenance.",lambda W:all(any(m["end"]<l["t"] for m in W["maintenance"]) for l in W["log"])),
("Every log must come after the start of a maintenance.",lambda W:all(any(m["t"]<l["t"] for m in W["maintenance"]) for l in W["log"])),
("Every log must come after an answer.",lambda W:all(any(a["t"]<l["t"] for a in W["answer"]) for l in W["log"])),
("When a request fails, during the 10 s after the failure, the server must not log the request.",lambda W:not any(ot(f,l,10000) for r in R(W) for f in fl(W,r) for l in L(W,r))),
("There is a maintenance X such that the server must not answer any request that arrives within 200 ms after the end of X.",lambda W:any(not any(0<=r['t']-m['end']<=200 and A(W,r) for r in R(W)) for m in W['maintenance'])),
("There is a maintenance X such that the server must not answer any request that arrives within 200 ms after the start of X.",lambda W:any(not any(ot(m,r) and A(W,r) for r in R(W)) for m in W['maintenance'])),
("During every maintenance, the server must log every request with a log X such that X happens within 100 ms after the start of the maintenance.",lambda W:all(any(inm(l,m) and ot(m,l,100) for l in L(W,r)) for m in W['maintenance'] for r in R(W))),
]
S=[
"The server must answer every request within 200 ms after the request.",
"During every maintenance, the server must not answer any request.",
"The server must answer every request that arrives outside every maintenance within 200 ms after the request.",
"Every answer must be at least 20 ms after the request of the answer.",
"Every answer must be at most 200 ms after the request of the answer.",
"When a request fails, the sender of the request must retry the request within 10 s after the failure, exactly 3 times in that period.",
"When a request fails, the sender of the request must retry the request at least 1 time within 10 s after the failure.",
"When a request fails, the server must not answer the request within 200 ms after the failure.",
"Every 2 retries of the same request must be at least 6 s apart.",
"Every deploy must be approved by an admin.",
"There is an admin X such that X must approve every deploy.",
"Every deploy must be approved by at least 2 admins.",
"Every deploy must be approved by every admin.",
"At least 2 admins must approve a deploy.",
"Exactly 1 admin must approve no deploy.",
"At most 1 deploy must be approved by an admin.",
"Every service has exactly 1 owner.",
"Every service that has a token has exactly 1 owner.",
"Every service has every token.",
"Every token must be covered by exactly 1 span.",
"No client may retry any request within 6 s after the request.",
"During every maintenance, no server may answer any request.",
"The server must log no request.",
"The server must log every request at most 1 time.",
"The server must log every request within 200 ms after the request, exactly 1 time in that period.",
"The server must log every request within 200 ms after the request, exactly 1 time in that period.",
"Every client must retry every request at most 2 times.",
"The server must answer every request within 200 ms after the request, each answer during a maintenance.",
"The server must answer at least 2 requests, each answer during a maintenance.",
"The server must log every request that has a token.",
"There is a token X such that the server must log every request that has X.",
"There is a request X such that the server must not answer X.",
"The server must log a request within 200 ms after the request.",
]
if __name__=='__main__':
    import lang
    from core import *
    used=set(); 
    for i,g in enumerate(lang.G):
        def w(f,i=i):
            def h(*a): used.add(i); return f(*a)
            return h
        lang.G[i]=(g[0],g[1],w(g[2]))
    lang.rebuild()
    for s in S+[x for x,_ in X]:
        try: print(pretty(lang.compile_(s)))
        except Exception as e: print('!!',s,type(e).__name__,e)
    print('sentences',len(S)+len(X),'rules used',len(used),'of',len(lang.G))
    for i,g in enumerate(lang.G):
        if i not in used: print('unused:',g[0],'->',' '.join(g[1]))
