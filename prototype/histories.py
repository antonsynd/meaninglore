"""Compare the prototype's verdicts with an independently written answer key on random histories."""
import sys,random,collections,time,json,os,tempfile
import lang, worlds, log
from suite import S as S0,X
S=S0+[s for s,_ in X]
def dense(rng):      # answers, logs and maintenance windows packed together, so close readings come apart
    W={so:[] for so in ('server','client','admin','service','owner','token','span','deploy','failure','retry','approval','has','covers')}
    W['server']=[{'id':'server'}];W['client']=[{'id':'c0'}]
    W['request']=[dict(id='r%d'%i,t=rng.choice([0,50,100,300,400,500]),sender='c0') for i in range(rng.randint(1,3))]
    W['maintenance']=[dict(id='m%d'%i,t=(a:=rng.randrange(0,700,50)),end=a+rng.choice([0,50,150])) for i in range(rng.randint(0,3))]
    for so in('answer','log'): W[so]=[dict(id=so+str(i),of=(r:=rng.choice(W['request']))['id'],t=r['t']+rng.choice([0,50,150,200,250,300]),by='server') for i in range(rng.randint(0,5))]
    return W
def adapt(W):
    A={k:v for k,v in W.items() if k not in('has','covers')}; A['#owned']=set(W['has']);A['#covers']=set(W['covers'])
    A['@']={o['id']:o for k,v in W.items() if k not in('has','covers') for o in v}; return A
def run(N,seed,F=None,verbose=True,z3n=0):
    from oracle import ORACLE
    KEY=[ORACLE[str(i+1)] for i in range(len(S0))]+[f for _,f in X]
    F=F or [lang.compile_(s) for s in S]
    res=[collections.Counter() for _ in S]; first={}
    rng=random.Random(seed)
    if z3n: import z3fixed
    for k in range(N):
        W=worlds.make(rng) if k%2==0 else dense(rng);A=adapt(W)
        for i,f in enumerate(F):
            want=bool(KEY[i](W))
            try: got=log.ev(f,A,{})
            except Exception as e: got='error '+type(e).__name__
            key=('agree' if got==want else 'differ' if isinstance(got,bool) else got); res[i][(key,want)]+=1
            if got!=want and i not in first: first[i]=(got,want,W)
            if k<z3n:
                try: zg=z3fixed.truth(f,W)
                except Exception as e: zg='error %s %s'%(type(e).__name__,e)
                res[i][('z3 agree' if zg==want else 'z3 differ' if isinstance(zg,bool) else 'z3 '+zg,)]+=1
                if zg!=want and ('z',i) not in first: first[('z',i)]=(zg,want,W)
    return res,first
if __name__=='__main__':
    N=int(sys.argv[1]);t=time.time();res,first=run(N,int(sys.argv[3]) if len(sys.argv)>3 else 1,z3n=int(sys.argv[2]) if len(sys.argv)>2 else 0)
    for i,s in enumerate(S):
        c=res[i];T=sum(v for k,v in c.items() if len(k)==2 and k[1]);bad={str(k):v for k,v in c.items() if k[0] not in('agree','z3 agree')}
        print('%2d true %4.1f%%  %s  %s'%(i+1,100*T/N,'ok ' if not bad else bad,s))
    print('comparisons',N*len(S),'seconds %.0f'%(time.time()-t))
    json.dump({str(k):v for k,v in first.items()},open(os.path.join(tempfile.gettempdir(),'first.json'),'w'),indent=1)
