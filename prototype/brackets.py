"""Trial: find every bracketing of a sentence instead of refusing listed wordings with regexes.
A deliberately loose grammar gives every tree, types discard the impossible ones, trees with the same formula are merged, and
a sentence with more than one formula left is refused, with one bracketing per reading. The author can write those brackets.
Formulas, word list and most rules come from lang.py. Nothing here calls two(), the regex checks this is meant to replace.
  python3 brackets.py "The server must not answer any request during any maintenance."
"""
import sys
import lang
from lang import *
from labels_test import canon

class Drop(Err):
    """This reading is impossible. word=True: only because of the word list, so the author should be told."""
    def __init__(s,why,word=False): s.why=why;s.word=word;Err.__init__(s,why)
class Unclear(Err): pass         # a reader sees this reading, but it leaves something open: refuse the sentence, whatever else it could mean
LEX.setdefault('tags',{})                       # noun -> its tags: {'dog':('animal',)}. Flat: a tag doesn't imply another
LEX.setdefault('sig',{})                        # relation -> (what its subject must be, what its object must be)
LEX.setdefault('timeless',{'owned','covers'})   # relations with no time in them: a time phrase has nothing to fill
def fits(n,allowed): return n in allowed or any(t in allowed for t in LEX['tags'].get(n,()))
lasting=lambda n:LEX['nouns'].get(n)=='state'

# ================= pieces of meaning =================
def described(n,TP):            # "n TP" -> a property of n. A lasting thing has to fit from its start to its end
    if not timed(n): raise Drop('%s has no time'%an(n))
    if any(u==('ref',n) for u in nodes(TP)): raise Drop("'the %s' can't be part of its own description"%n)
    if not lasting(n): return TP
    x=V(fresh('x')); b=nf(app(TP,x)); ends=[('fun','start',x),('fun','end',x)]
    if has(b,('not',)): raise Drop("'outside' can't describe something that lasts")
    b=sub(b,lambda u:('and',*[tuple(z if c==x else c for c in u) for z in ends]) if u and u[0] in('in','win') and u[-2]==x else None)
    return ('lam',x[1],E,b)
def both(ts): return lam(E,lambda e:mk([app(t,e) for t in ts]))
def happens(n,h,ts):
    if h.startswith('arrive') and n!='request': raise Drop('only a request arrives')
    return described(n,both(ts))
def own(r,m):                   # "n with a m", "n that has a m"
    return lam(E,lambda x:app(quant('ex',m),lam(E,lambda y:('rel',r,x,y))))
def timeless(r):
    w=next((k for k,v in LEX['rels'].items() if v==r),r)
    raise Drop("the word list gives '%s' no time"%w,True)
MOVED=[]                        # "the failure during a maintenance": the phrase goes to where the failure was introduced
def the(n,ts):
    if lasting(n): raise Drop("say 'after the end of' or 'after the start of' the %s"%n)
    MOVED.append((n,described(n,both(ts)))); return ('ref',n)
def moved(t):
    for n,R in MOVED:
        bs=[u for u in nodes(t) if u[0]=='q' and u[3]==n]
        if len(bs)!=1: raise Drop("'the %s' has %s antecedents here"%(n,len(bs) or 'no'))
        u=bs[0]; r=nf(app(R,V(u[2])))
        t=sub(t,lambda v:(*v[:4],('imp' if v[1]=='all' else 'and',r,v[4])) if v==u else None)
    return t
# a verb phrase keeps its adverbs in a list until it is finished, so the object keeps scope over them. Adverbs:
# ('time',W) one time phrase; ('count',c,k); ('in',..) a count inside a time limit; ('total',..) a count of everything; ('each',n,W); ('obj',n,W)
def vp(b,passive,o): return ('VPO',b,passive,o[0],o[1],())
def plus(v,a):
    _,b,ps,o,on,ads=v; ev=LEX['verbs'][b][2]
    if a[0]=='each' and a[1]!=ev: raise Drop("the action here is '%s', not '%s'"%(ev,a[1]))
    if a[0]=='obj' and a[1]!=on: raise Drop("'each %s' must name the thing the action is done to"%a[1])
    if a[0]=='period' and not(ads and ads[-1][0]=='time' and ads[-1][3]=='within'): raise Drop("'in that period' needs a time limit just before it")
    if a[0]=='time' and ads and ads[-1][0]=='count' and ads[-1][1]!='>=': a=('total',intotal(ads[-1][1],ads[-1][2],a[2])); ads=ads[:-1]   # [[V count] TP]
    return ('VPO',b,ps,o,on,ads+(a,))
def swapped(v,tp,c):            # "within 200 ms exactly 1 time" heard as a count of everything
    return plus(v,('total',intotal(c[1],c[2],tp[2])))
def wh(a): return {'time':lambda:a[1],'count':lambda:times(a[1],a[2]),'period':lambda:times(a[1],a[2]),'total':lambda:a[1],'each':lambda:a[2],'obj':lambda:a[2],'with':lambda:a[1]}[a[0]]()
def framed(c,tp): return ('total',lam(Q,lambda W:lam(ET,lambda f:app(times(c[1],c[2]),app(tp[1],W),f),'f'),'V'))      # [count TP]: the count is inside the limit
def done(v):
    _,b,ps,o,_n,ads=v; mine,theirs=(R3(b),RO(b)) if not ps else (RO(b),R3(b))
    return ('VPt',mine,app(role(theirs,o),advs([wh(a) for a in ads],verb(b))))
def instrument(n): return lam(Q,lambda W:lam(ET,lambda f:app(quant('ex',n),lam(E,lambda x:app(W,lam(E,lambda e:('and',('eq',('fun','with',e),x),app(f,e)),'e')))),'f'),'V')

# ================= the loose grammar =================
GONE={'VP','VPn','VPany','AS','ASN','A','AN','TP','TN','TL','NN','NA','P','OI','NR'}
KEEP=[g for g in G if g[0] not in GONE or g[0] in('VP','VPn') and not(set(g[1])&{'AS'})]
L=[
 ('NR',['n'],lambda n:(n,)),('NN',['n'],lambda n:(n,)),
 ('OI',['a','n'],lambda _,n:quant('ex',n)),('OI',['D'],lambda d:d),
 ('P',['D'],lambda d:d[3][2]),('P',['the','edge','of','D'],lambda _,e,__,d:('fun',e,d[3][2])),
 ('VP',['VO'],done),('VPn',['VOn'],done),('VPany',['VOany'],lambda v:done(v)[2]),
 ('NA',['any','NN'],lambda _,n:quant('ex',*n)),('NA',['D'],lambda d:d),
 ('CNT',['cmp','num','times'],lambda c,k,_:('count',c,k)),
]
for x,(tp,nr,ob) in {'':('TP','NR','O'),'n':('TP','NR','ON'),'any':('TN','NN','NA')}.items():
    v='VO'+x
    L+=[(v,['vt',ob],lambda b,o:vp(b,False,o)),(v,['be','vpp','by',ob],lambda _,b,__,o:vp(b,True,o)),
        (v,[v,tp],lambda v,t:plus(v,('time',t[1],t[0],t[2]))),(v,[v,'CNT'],plus),
        (v,[v,'FR'+tp],plus),('FR'+tp,['CNT',tp],lambda c,t:framed(c,('time',t[1],t[0]))),
        (v,[v,tp,'CNT'],lambda v,t,c:swapped(v,('time',t[1],t[0]),c)),
        (v,[v,'with','a','n'],lambda v,_,__,n:plus(v,('with',instrument(n)))),
        (v,[v,'with','a','n','label','suchthat','label','HAP'+tp],lambda v,_,__,n,l,___,l2,h:same(l,l2) or plus(v,('each',n,onevent(bindlab(app(happens(n,*h),('lab',l)),l)))))]
for v in('VO','VOn'):
    L+=[(v,[v,',','cmp','num','times','inperiod'],lambda v,_,c,k,__,___:plus(v,('period',c,k))),
        (v,[v,',','each','n','TP'],lambda v,_,__,n,t:plus(v,('each',n,onevent(t[0])))),
        (v,[v,',','each','n','hapg','TP'],lambda v,_,__,n,h,t:plus(v,('obj',n,arriving(n,t[0])))),
        (v,[v,'cmp','num','times','intotal',',','TP'],lambda v,c,k,_,__,___,t:plus(v,('total',intotal(c,k,t[0])))),
        (v,[v,'cmp','num','times','intotal',',','each','n','TP'],lambda v,c,k,_,__,___,____,n,t:plus(v,('each',n,intotal(c,k,t[0]))))]
# a time phrase is (property of a time-bearing thing, verb-phrase modifier, first word)
def inside(n,R): return (lam(E,lambda e:app(quant('ex',n,R),lam(E,lambda m:('in',e,m),'m'))),during(quant('ex',n,R)),'during')
def plain(t,w): return (t,onevent(t),w)
def upto(d,p): return (withn(d,p),within(d,p),'within')
for tp,nr,det in(('TP','NR','a'),('TN','NN','any')):
    L+=[(tp,['during',det,'n'],lambda _,__,n:inside(n,None)),(tp,['during',det,'NT'+tp],lambda _,__,n:inside(*n)),
        (tp,['during','label'],lambda _,l:plain(lam(E,lambda e:('in',e,('lab',l))),'during')),
        (tp,['outside','every','n'],lambda _,__,n:plain(lam(E,lambda e:('not',app(inside(n,None)[0],e))),'outside')),
        (tp,['outside','every','NT'+tp],lambda _,__,n:plain(lam(E,lambda e:('not',app(inside(*n)[0],e))),'outside')),
        (tp,['within','DUR','after','P'],lambda _,d,__,p:upto(d,p)),
        (tp,['within','DUR','after','DT'+tp],lambda _,d,__,p:upto(d,p)),
        ('DT'+tp,['the','n',tp],lambda _,n,t:the(n,[t[0]])),('DT'+tp,['DT'+tp,tp],lambda p,t:the(p[1],[t[0]])),
        ('NT'+tp,['n',tp],lambda n,t:(n,described(n,t[0]))),('NT'+tp,['NT'+tp,tp],lambda a,t:(a[0],both([a[1],described(a[0],t[0])]))),
        ('HAP'+tp,['hap',tp],lambda h,t:(h,[t[0]])),('HAP'+tp,['HAP'+tp,tp],lambda h,t:(h[0],h[1]+[t[0]])),
        (nr,['NT'+tp],lambda n:n),
        (nr,['n','that','HAP'+tp],lambda n,_,h:(n,happens(n,*h))),
        (nr,['n','label','suchthat','label','HAP'+tp],lambda n,l,_,l2,h:same(l,l2) or (n,bindlab(app(happens(n,*h),('lab',l)),l))),
        (nr,['n','that','HAS'],lambda n,_,h:(n,h)),(nr,['n','that','HAST'+tp],lambda n,_,h:(n,h)),
        ('HAST'+tp,['HAS',tp],lambda h,t:timeless(h[3][1] if h[3][0]=='rel' else 'owned')),
        (nr,['n','with','a','n'],lambda n,_,__,m:(n,own('owned',m)))]
L+=[('ON',['no','NTTP'],lambda _,n:lam(ET,lambda P:('not',app(quant('ex',*n),P)),'P')),
    ('HAS',['rel3','OI'],lambda r,o:lam(E,lambda x:app(o,lam(E,lambda y:('rel',r,x,y)))))]
# lang.py takes a time phrase as a bare property in these two
FIX=[(l,r,(lambda f:lambda *a:f(*[z[0] if isinstance(z,tuple) and len(z)==3 and z[2] in('during','outside','within') else z for z in a]))(f)) if set(r)&{'TP','TN'} else (l,r,f) for l,r,f in KEEP]
LOOSE=FIX+L
RULES={}
for i,(l,r,_) in enumerate(LOOSE): RULES.setdefault(l,[]).append(i)

# ================= every tree =================
def trees(toks,spans=()):
    """All derivations. A tree is (rule, i, j, children) or a token. Written brackets must be constituents, so nothing may cross one."""
    memo={}; crosses=lambda i,j:any(a<i<b<j or i<a<j<b for a,b in spans)
    def sym(s,i,j):
        if s not in RULES: return [toks[i]] if j==i+1 and toks[i][0]==s else []
        if (s,i,j) not in memo:
            memo[s,i,j]=[]
            if not crosses(i,j): memo[s,i,j]=[(k,i,j,c) for k in RULES[s] for c in seq(LOOSE[k][1],i,j)]
        return memo[s,i,j]
    def seq(rhs,i,j):
        if len(rhs)==1: return [(t,) for t in sym(rhs[0],i,j)]
        out=[]
        for k in range(i+1,j-len(rhs)+2):
            a=sym(rhs[0],i,k)
            if a: out+=[(t,*r) for r in seq(rhs[1:],k,j) for t in a]
        return out
    return [t for t in sym('S',0,len(toks)) if set(spans)<=cover(t)]
leaf=lambda t:isinstance(t[0],str)
def walk(t):
    yield t
    if not leaf(t):
        for c in t[3]: yield from walk(c)
def cover(t): return {(u[1],u[2]) for u in walk(t) if not leaf(u)}
def build(t):                   # run the meaning rules bottom-up
    if leaf(t): return t[1]
    l,r,f=LOOSE[t[0]]; a=[build(c) for c in t[3]]
    if l.startswith('VO') and r[-1] in('O','ON','NA'): a[-1]=(a[-1],next((u[1] for u in walk(t[3][-1]) if leaf(u) and u[0]=='n'),None))
    return f(*a)

# ================= types =================
def roles(t,env={}):            # what does it, what it is about, and what a relation holds between
    s=lambda x:env.get(x[1]) if x[0]=='v' else x[1] if x[0]=='name' else LEX['funs'].get(x[1]) if x[0]=='fun' else None
    k=t[0]
    if k=='eq' and t[1][0]=='fun':
        ev,r,n=s(t[1][2]),t[1][1],s(t[2]); to=LEX['roles'].get(ev,{})
        if r not in to: raise Drop("the word list gives %s no '%s'"%(an(ev),r),True)
        if n and not fits(n,to[r]): raise Drop('%s is %s %s, not %s %s'%(an(ev),r,' or '.join(map(an,to[r])),r,an(n)),True)
    if k=='rel':
        for x,need in zip(t[2:],LEX['sig'].get(t[1],())):
            if need and s(x) and not fits(s(x),need): raise Drop('%s is not %s'%(an(s(x)),' or '.join(map(an,need))),True)
    if k in('win','after') and lasting(s(t[-1])): raise Unclear("say 'after the end of' or 'after the start of' %s"%an(s(t[-1])))
    if k=='q': env={**env,t[2]:t[3]}
    for c in t:
        if isinstance(c,tuple) and c and isinstance(c[0],str) and not(k=='q' and c is t[1]): roles(c,env)
def order(toks):                # "the N" needs an earlier N
    seen=set(LEX['unique'])
    for (p,_),(c,v),(q,_) in zip([('','')]+toks,toks,toks[1:]+[('','')]):
        if c=='n' and p=='the' and v not in seen and q!='of': raise Err("'the %s' comes before the %s is introduced"%(v,v))
        if c=='n' and p!='the': seen.add(v)
        if c in('vi3','vt3'): seen.add(LEX['verbs'][v][2])
def scope(t):                   # one maintenance or several: brackets don't say, so this stays its own check
    for m in walk(t):
        if leaf(m) or LOOSE[m[0]][0]!='M': continue
        def go(u):
            if leaf(u): return False
            r=LOOSE[u[0]][1]
            return r[:2]==['during','a'] or 'each' not in r and any(go(c) for c in u[3])
        if go(m) and any(leaf(u) and u[0]=='cmp' for u in walk(m)): return True
    return False
def within_not(t):
    return any(not leaf(u) and LOOSE[u[0]][0]=='C' and 'within' in LOOSE[u[0]][1] and not leaf(u[3][-1]) and set(LOOSE[u[3][-1][0]][1])&{'mustnot','no'} for u in walk(t))
def meaning(t,toks):
    """tree -> (formula, what is still missing). Raises Drop for an impossible reading"""
    MOVED.clear(); raw=build(t)
    if raw[0] in('START','SAYS','EVENT'): raise Err('this line describes the story; it is not a claim to check')
    raw=closed(raw); assert typeof(raw)=='t'
    n=moved(strip(nf(raw))); n=fixcount(n)
    try: f=resolve(n,LEX)
    except Err as e: raise (Drop if 'has no ' in str(e) else Unclear)(str(e))      # nothing to refer to, or two things
    roles(f); sorts(f)
    if within_not(t): raise Unclear("'within' before 'must not' can sound like a deadline for stopping. Say 'during the ... after ...'")
    if toks[0][0]=='when':
        ev=next((LEX['verbs'][v][2] for c,v in toks if c in('vt','vpp')),None)
        try: deadline(consequent(f),ev)
        except NoTime as e: return f,str(e)      # a reader still sees this reading, so it counts
    return f,None

# ================= sentences =================
def read(s):
    """text with optional brackets -> (words, tokens, bracketed spans)"""
    s=' '.join(s.split()); bare=re.sub(r'[\[\]]','',s); bare=re.sub(r'\s+([,.])',r'\1',' '.join(bare.split())); bare=bare[:1].upper()+bare[1:]
    toks=lexer(bare); x=bare[:-1]+' .'; x=x.replace(',',' ,')
    for m in MULTI: x=re.sub(r'\b'+m+r'\b',m.replace(' ','_'),x,flags=re.I)
    words=[w.replace('_',' ') for w in x.split()]; at={0:0};n=0
    for i,w in enumerate(words): n+=len(w.replace(' ',''));at[n]=i+1
    st=[];spans=[];n=0
    for c in s:
        if c=='[': st.append(n)
        elif c==']':
            if not st: raise Err("']' without '['")
            a=st.pop()
            if a not in at or n not in at: raise Err('a bracket splits %r'%next(w for w in words if ' ' in w))
            spans.append((at[a],at[n]))
        elif c!=' ': n+=1
    if st: raise Err("'[' without ']'")
    return words,toks,[p for p in spans if p[1]>p[0]+1]
def write(words,spans):
    out=[]
    for i,w in enumerate(words): out.append('['*sum(a==i for a,b in spans)+w+']'*sum(b==i+1 for a,b in spans))
    s=re.sub(r' (\]*[,.])',r'\1',' '.join(out)); return re.sub(r'^\[*[a-z]',lambda m:m[0].upper(),s)
class Many(Err):
    def __init__(s,rs): s.readings=rs; Err.__init__(s,'%d readings'%len(rs)+''.join('\n     %s%s'%(r['text'],'  (%s)'%r['also'] if r['also'] else '') for r in rs))
class Scope(Err): pass
def readings(s):
    """-> (readings left, readings dropped). Each reading: formula, trees, text (with the fewest brackets that single it out)"""
    words,toks,spans=read(s)
    labs=[v for c,v in toks if c=='label']
    for l in set(labs):
        if labs.count(l)<2: raise Err('the label %s is never used'%l)
        if [v for (p,_),(c,v) in zip(toks,toks[1:]) if c=='label' and p in('n','npl')].count(l)>1: raise Err('the label %s is given twice'%l)
    ts=trees(toks,spans)
    if not ts:
        if spans and trees(toks): raise Err('the brackets fit no reading')
        lang.parse(' '.join(re.sub(r'[\[\]]','',s).split())); raise Err('no reading')      # lang.py's message says what was unexpected
    order(toks); keep={};drop=[]
    for t in ts:
        try: f,miss=meaning(t,toks)
        except Unclear: raise
        except Drop as e: drop.append((e,t))
        except Err as e: drop.append((Drop(str(e)),t))
        else: keep.setdefault(repr(canon(f)),dict(formula=f,trees=[],also=miss,scope=False)); keep[repr(canon(f))]['trees'].append(t); keep[repr(canon(f))]['scope']|=scope(t)
    rs=list(keep.values())
    if not rs: raise max((e for e,_ in drop),key=lambda e:e.word)      # the word list's reason says more
    allt=[(k,cover(t)) for k,r in enumerate(rs) for t in r['trees']]
    for k,r in enumerate(rs):
        cs=sorted({p for t in r['trees'] for p in cover(t) if p[1]>p[0]+1},key=lambda p:p[1]-p[0])
        only=lambda ps:{j for j,c in allt if set(ps)<=c}=={k}
        got=next((ps for m in(0,1,2,3) for ps in itertools.combinations(cs,m) if only(ps)),None)
        r['text']=write(words,spans+[p for p in got if p not in spans]) if got is not None else None
        if got is None: r['text']=write(words,spans); r['also']="no brackets say this: the count covers everything. Say 'in total'"
    return rs,drop
def compile_(s,notes=None):
    rs,drop=readings(s)
    if len(rs)>1: raise Many(rs)
    r=rs[0]
    if r['scope']: raise Scope("'during a ...' beside a number can mean one or several, and brackets can't say which")
    if r['also']: raise NoTime(r['also'])
    if notes is not None: notes+=dict.fromkeys(e.why for e,_ in drop if e.word)
    return r['formula']
def tree(s):                    # every bracket of a sentence's one reading
    rs,_=readings(s); words,_,_=read(s)
    return [write(words,[p for p in cover(r['trees'][0]) if 1<p[1]-p[0]<len(words)-1]) for r in rs]
if __name__=='__main__':
    for s in sys.argv[1:]:
        print(s); notes=[]
        try: print('  one reading:',pretty(compile_(s,notes)),*['\n  another reading was dropped: '+n for n in notes]); print('  brackets:',tree(s)[0])
        except Err as e: print('  refused:',e)
