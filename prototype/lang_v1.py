from core import *
# ================= lexicon (the "world file") =================
LEX=dict(
 unique={'server'},
 nouns={ # noun -> kind ; who controls it
  'server':'thing','client':'thing','admin':'thing','service':'thing','owner':'thing','token':'thing','span':'thing',
  'request':'event','deploy':'event','maintenance':'state'},
 verbs={ # base:(3sg,participle,event noun,subject role,object role)
  'answer':('answers','answered','answer','by','of'),
  'retry':('retries','retried','retry','by','of'),
  'approve':('approves','approved','approval','by','of'),
  'log':('logs','logged','log','by','of'),
  'fail':('fails',None,'failure','of',None)},
 rels={'has':'owned','covers':'covers'},           # stative 3sg -> relation
 passrel={'covered':'covers'},                       # stative participle
 funs={'sender':'client'},
 control={'request':'env','deploy':'env','maintenance':'env','failure':'env','answer':'sys','retry':'sys','approval':'sys','log':'sys'})
PLUR={'retries':'retry','answers':'answer','requests':'request','admins':'admin','clients':'client','owners':'owner','spans':'span','tokens':'token','approvals':'approval','servers':'server'}
EVN={v[2] for v in LEX['verbs'].values()}
MULTI=['There is','such that','at most','at least','must not','of the same','Every 2']
UN={'ms':1,'s':1000,'min':60000}
def lexer(s):
    s=s.strip(); assert s.endswith('.'); s=s[:-1]+' .'
    s=s.replace(',',' ,')
    for m in MULTI: s=re.sub(r'\b'+m+r'\b',m.replace(' ','_'),s,flags=re.I)
    out=[]
    for w in s.split():
        l=w.lower() if w[:1].isupper() and len(w)>1 or w=='A' and not out else w
        cat=None
        KW={'every':'every','a':'a','an':'a','any':'any','no':'no','the':'the','must':'must','must_not':'mustnot','may':'may','be':'be','by':'by','of':'of',
            'exactly':'cmp','at_most':'cmp','at_least':'cmp','times':'times','time':'times','within':'within','after':'after','during':'during','outside':'outside','when':'when',
            ',':',','.':'.','there_is':'thereis','such_that':'suchthat','that':'that','apart':'apart','every_2':'every2','of_the_same':'ofsame'}
        cats=[]
        if l in KW: cats.append((KW[l],{'exactly':'=','at_most':'<=','at_least':'>='}.get(l,l)))
        if re.fullmatch(r'\d+',l): cats.append(('num',int(l)))
        if l in UN: cats.append(('unit',UN[l]))
        if re.fullmatch(r'[A-Z]',w) and not(w=='A' and not out): cats=[('label',w)]
        for b,(v3,pp,n,_,_o) in LEX['verbs'].items():
            tr='vt' if _o else 'vi'
            if l==b: cats.append((tr,b))
            if l==v3 and l!=b: cats.append((tr+'3',b))
            if l==pp: cats.append(('vpp',b))
        if l in LEX['rels']: cats.append(('rel3',LEX['rels'][l]))
        if l in LEX['passrel']: cats.append(('relpp',LEX['passrel'][l]))
        if l in LEX['funs']: cats.append(('fun',l))
        if l in LEX['nouns']: cats.append(('n',l))
        if l in EVN: cats.append(('n',l))
        if l in PLUR: cats.append(('npl',PLUR[l]))
        if not cats: raise Err("'%s' is not in the language or the world file"%w)
        out.append((w,cats))
    # a word that is both verb and noun: noun iff a determiner, 'of_the_same' or cmp+num precedes (one-token lookbehind)
    res=[];prev=None
    for w,cats in out:
        if len(cats)>1:
            nounish=prev in('every','a','any','no','the','num','ofsame','every2')
            cats=[c for c in cats if (c[0] in('n','npl'))==nounish]
        if prev=='num' and cats[0][0] in('n','npl') and res[-2][0]=='cmp':
            if (res[-1][1]==1)!=(cats[0][0]=='n'): raise Err('number agreement: %s %s'%(res[-1][1],w))
            cats=[('n',cats[0][1])]
        if prev=='num' and cats[0][0]=='times' and (res[-1][1]==1)!=(w.lower()=='time'): raise Err('number agreement: %s %s'%(res[-1][1],w))
        if len(cats)!=1: raise Err('lexical ambiguity: %s %s'%(w,cats))
        res.append(cats[0]);prev=cats[0][0]
    return res
# ================= semantics =================
def quant(kind,noun,R=None):
    def body(P):
        x=fresh('x')
        px=app(P,V(x))
        if R is not None: px=('imp' if kind=='all' else 'and',app(R,V(x)),px)
        return ('q',kind,x,noun,px)
    return lam(ET,lambda P:body(P),'P')
def no(noun): 
    return lam(ET,lambda P:('not',app(quant('ex',noun),P)),'P')
def ent(t): return lam(ET,lambda P:app(P,t),'P')
def role(r,NP): # theta-lift: NP -> VP modifier
    return lam(Q,lambda W:lam(ET,lambda f:app(NP,lam(E,lambda x:app(W,lam(E,lambda e:('and',('eq',('fun',r,e),x),app(f,e)),'e')))),'f'),'V')
def verb(b):
    def g(f):
        e=fresh('e'); return ('q','ex',e,LEX['verbs'][b][2],app(f,V(e)))
    return lam(ET,g,'f')
NOT=lambda:lam(Q,lambda W:lam(ET,lambda f:('not',app(W,f)),'f'),'V')
def within(d,x): return lam(Q,lambda W:lam(ET,lambda f:app(W,lam(E,lambda e:('and',('win',0,d,e,x),app(f,e)),'e')),'f'),'V')
def during(NP): return lam(Q,lambda W:lam(ET,lambda f:app(NP,lam(E,lambda m:app(W,lam(E,lambda e:('and',('in',e,m),app(f,e)),'e')),'m')),'f'),'V')
def times(op,n):
    def g(W,f):
        x=fresh('e'); return ('q',(op,n),x,'event',app(W,lam(E,lambda e:('and',('eq',e,V(x)),app(f,e)),'e')))
    return lam(Q,lambda W:lam(ET,lambda f:g(W,f),'f'),'V')
CLOSE=lambda:lam(E,lambda e:('top',),'e')
def advs(ads,W):
    for a in reversed(ads): W=app(a,W)
    return W
R3=lambda b:LEX['verbs'][b][3]; RO=lambda b:LEX['verbs'][b][4]
def whenc(noun,b,obj=None):
    def g(p):
        x=fresh('x');e=fresh('e')
        c=('eq',('fun',R3(b),V(e)),V(x))
        return ('q','all',x,noun,('q','all',e,LEX['verbs'][b][2],('imp',c,p)))
    return lam(T,g,'p')
# ================= grammar: (lhs, rhs, semantics) =================
G=[
 ('S',['C','.'],lambda c,_:c),
 ('C',['M'],lambda m:m),
 ('C',['when','a','n','vi3',',','M'],lambda w,a,n,b,c,m:app(whenc(n,b),m)),
 ('C',['thereis','a','n','label','suchthat','M'],lambda w,a,n,l,s,m:('q','ex',fresh(l),n,m)),
 ('C',['every2','npl','ofsame','n','must','be','cmp','DUR','apart'],
   lambda a,n,s,o,mu,b,c,d,ap:('q','all',(x:=fresh('x')),n,('q','all',(y:=fresh('x')),n,('imp',('and',('neq',V(x),V(y)),('eq',('fun','of',V(x)),('fun','of',V(y)))),('apart',d,V(x),V(y)))))),
 # positive: subject universal or definite -> any object; numeral subject -> no 'every' object
 ('M',['SU','must','VP'],lambda s,_,vp:app(s,vp)),
 ('M',['SN','must','VPn'],lambda s,_,vp:app(s,vp)),
 ('M',['D','mustnot','VPany'],lambda s,_,vp:('app',('app',role('by',s),('app',NOT(),vp)),CLOSE())),
 ('M',['no','n','may','VPany'],lambda _,n,m,vp:app(role('by',no(n)),vp,CLOSE())),
 ('M',['SU','rel3','O'],lambda s,r,o:('RELSUBJ',s,r,o)),
 ('SU',['every','NR'],lambda _,n:quant('all',*n)),
 ('SU',['D'],lambda d:d),
 ('SN',['NUM'],lambda n:n),
 ('NUM',['cmp','num','NR'],lambda c,k,n:quant((c,k),*n)),
 ('NR',['n'],lambda n:(n,)),
 ('NR',['n','that','rel3','OI'],lambda n,_,r,o:(n,lam(E,lambda x:app(o,lam(E,lambda y:('rel',r,x,y)))))),
 ('NR',['n','outside','every','n'],lambda n,_,__,m:(n,lam(E,lambda x:('q','all',(y:=fresh('x')),m,('not',('in',x,V(y))))))),
 ('VP',['be','cmp','DUR','after','the','n','of','the','n'],
   lambda b,c,d,af,t,r,o,t2,n2:('VPs',lam(E,lambda x:('win',*{'>=':(d,None),'<=':(0,d),'=':(d,d)}[c],x,('fun','of',('ref',n2)))))),
 ('OI',['a','n'],lambda _,n:quant('ex',n)),
 ('OI',['D'],lambda d:d),
 ('D',['the','n'],lambda _,n:ent(('ref',n))),
 ('D',['label'],lambda l:ent(('lab',l))),
 ('D',['the','fun','of','the','n'],lambda a,f,b,c,n:ent(('fun',f,('ref',n)))),
 ('O',['every','NR'],lambda _,n:quant('all',*n)),
 ('O',['ON'],lambda o:o),
 ('ON',['a','NR'],lambda _,n:quant('ex',*n)),
 ('ON',['no','n'],lambda _,n:no(n)),
 ('ON',['NUM'],lambda n:n),
 ('ON',['D'],lambda d:d),
 # VP = verb + object + adverbs, returned as a function of the subject (needs its role)
 ('VP',['vt','O','AS'],lambda b,o,a:('VPt',R3(b),app(role(RO(b),o),advs(a,verb(b))))),
 ('VP',['be','vpp','by','O','AS'],lambda _,b,__,o,a:('VPt',RO(b),app(role(R3(b),o),advs(a,verb(b))))),
 ('VP',['be','relpp','by','O'],lambda _,r,__,o:('VPr',r,o)),
 ('VPn',['vt','ON','AS'],lambda b,o,a:('VPt',R3(b),app(role(RO(b),o),advs(a,verb(b))))),
 ('VPn',['be','vpp','by','ON','AS'],lambda _,b,__,o,a:('VPt',RO(b),app(role(R3(b),o),advs(a,verb(b))))),
 ('VPany',['vt','NA','ASN'],lambda b,o,a:app(role(RO(b),o),advs(a,verb(b)))),
 ('NA',['any','n'],lambda _,n:quant('ex',n)),
 ('NA',['D'],lambda d:d),
 ('AS',[],lambda:[]),
 ('AS',['A','AS'],lambda a,r:[a]+r),
 ('A',['TW'],lambda a:a),
 ('A',['cmp','num','times'],lambda c,n,_:times(c,n)),
 ('A',['during','a','n'],lambda _,__,n:during(quant('ex',n))),
 ('TW',['within','DUR','after','D'],lambda _,d,__,x:within(d,x[3][2])),
 ('ASN',[],lambda:[]),
 ('ASN',['AN','ASN'],lambda a,r:[a]+r),
 ('AN',['TW'],lambda a:a),
 ('AN',['during','any','n'],lambda _,__,n:during(quant('ex',n))),
 ('DUR',['num','unit'],lambda n,u:n*u),
]
def app_subj(s,vp):
    if vp[0]=='VPt': return app(role(vp[1],s),vp[2],CLOSE())
    if vp[0]=='VPs': return app(s,vp[1])
    if vp[0]=='VPr': return app(s,lam(E,lambda x:app(vp[2],lam(E,lambda y:('rel',vp[1],y,x)))))
# patch the M rules
G=[(l,r,(lambda s,_,vp:app_subj(s,vp)) if l=='M' and r in(['SU','must','VP'],['SN','must','VPn']) else
        (lambda s,r_,o:app(s,lam(E,lambda x:app(o,lam(E,lambda y:('rel',r_,x,y)))))) if r==['SU','rel3','O'] else f) for l,r,f in G]
NT={l for l,_,_ in G}
# ================= LR(1) construction: no conflict => grammar unambiguous for every length =================
def lr1():
    first={n:set() for n in NT}; nul=set(); ch=True
    while ch:
        ch=False
        for l,r,_ in G:
            alln=True
            for s in r:
                f=first[s] if s in NT else {s}
                if not f<=first[l]: first[l]|=f; ch=True
                if s not in nul: alln=False;break
            if alln and l not in nul: nul.add(l);ch=True
    def fst(seq,la):
        o=set()
        for s in seq:
            o|=first[s] if s in NT else {s}
            if s not in nul: return o
        return o|{la}
    def clos(I):
        I=set(I);st=list(I)
        while st:
            (i,d,la)=st.pop(); r=G[i][1]
            if d<len(r) and r[d] in NT:
                for b in fst(r[d+1:],la):
                    for j,(l,_,_) in enumerate(G):
                        if l==r[d] and (j,0,b) not in I: I.add((j,0,b));st.append((j,0,b))
        return frozenset(I)
    s0=clos([(0,0,'$')]);states={s0:0};todo=[s0];act={};goto={};conf=[]
    while todo:
        I=todo.pop();n=states[I];mv={}
        for(i,d,la)in I:
            r=G[i][1]
            if d<len(r): mv.setdefault(r[d],[]).append((i,d+1,la))
            else:
                if act.get((n,la),('r',i))!=('r',i): conf.append((n,la,act[(n,la)],('r',i)))
                act[(n,la)]=('r',i)
        for s,k in mv.items():
            J=clos(k)
            if J not in states: states[J]=len(states);todo.append(J)
            if s in NT: goto[(n,s)]=states[J]
            else:
                if (n,s) in act and act[(n,s)]!=('s',states[J]): conf.append((n,s,act[(n,s)],'shift'))
                act[(n,s)]=('s',states[J])
    return act,goto,conf,len(states)
ACT,GOTO,CONF,NST=lr1()
assert not CONF,CONF
def parse(s):
    toks=lexer(s)+[('$',None)];st=[0];vals=[];i=0
    while True:
        a=ACT.get((st[-1],toks[i][0]))
        if a is None:
            exp=sorted(k[1] for k in ACT if k[0]==st[-1])
            raise Err("unexpected %r (%s); allowed here: %s"%(toks[i][1],toks[i][0],', '.join(exp)))
        if a[0]=='s': st.append(a[1]);vals.append(toks[i][1]);i+=1
        else:
            l,r,f=G[a[1]];n=len(r);args=vals[len(vals)-n:] if n else []
            if n: del st[-n:];del vals[-n:]
            v=f(*args)
            if a[1]==0: return v
            st.append(GOTO[(st[-1],l)]);vals.append(v)
def typeof2(t): # neq shares eq's typing
    def z(u): return ('eq',)+u[1:] if isinstance(u,tuple) and u and u[0]=='neq' else u
    def w(u): return tuple(w(c) for c in z(u)) if isinstance(u,tuple) else u
    return typeof(w(t))
def compile_(s,trace=False):
    raw=parse(s); assert typeof2(raw)=='t'
    n=nf(raw); f=resolve(fixcount(n),LEX)
    seen=set();prev=None;toks=lexer(s)
    for i,(c,val) in enumerate(toks):   # an antecedent must come earlier in the sentence
        if c=='n':
            if prev=='the' and val not in seen and not(i+1<len(toks) and toks[i+1][0]=='of') and val not in LEX['unique']: raise Err("'the %s' comes before the %s is introduced"%(val,val))
            if prev!='the': seen.add(val)
        if c=='vi3': seen.add(LEX['verbs'][val][2])
        prev=c
    if s.startswith('When') and not has(f[4][4][2],('win','in')): raise Err('a When-claim needs a time phrase')
    return f
def has(t,ks): return isinstance(t,tuple) and (t and t[0] in ks or any(has(c,ks) for c in t))
