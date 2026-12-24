"""Meaninglore's grammar, with one meaning rule per grammar rule.
Version 2, Dec 24 2026: adopts labels and the four rules that refuse a wording with two readings (see two()).
Version 1 (48 rules) is kept in lang_v1.py. pin() at the end is a proposal, not adopted.
Version 3, Dec 24 2026: adds facts that last ("must already know"), "must come after a", "When a N V-s a N, ...", and the
sentences of a story file ("At the start, ...", "In scene 4, ..."). facts.py reads story files and checks them."""
import re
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
 facts={},factbase={},factneg={},prep={},adj=set(),          # facts that last: 3sg form -> name, base form -> name, adjectives

 control={'request':'env','deploy':'env','maintenance':'env','failure':'env','answer':'sys','retry':'sys','approval':'sys','log':'sys'})
PLUR={'retries':'retry','answers':'answer','requests':'request','admins':'admin','clients':'client','owners':'owner','spans':'span','tokens':'token','approvals':'approval','servers':'server'}
EVN={v[2] for v in LEX['verbs'].values()}
MULTI=['There is','such that','at most','at least','must not','of the same','by the same','at the start','at every moment','is not','does not','during which','in total','For every','in that period','during the','Every 2']
KWX={}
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
            ',':',','.':'.','there_is':'thereis','such_that':'suchthat','that':'that','apart':'apart','come':'come','already':'already','by_the_same':'bysame','is':'is','to':'to','from':'to','at_the_start':'atstart','at_every_moment':'moment','is_not':'isnot','does_not':'doesnot','such_that':'suchthat','during_which':'duringwhich','in_total':'intotal','for_every':'forevery','each':'each','arriving':'hapg','happening':'hapg','in_that_period':'inperiod','during_the':'duringthe','with':'with','arrive':'hap','arrives':'hap','happen':'hap','happens':'hap','every_2':'every2','of_the_same':'ofsame'}
        KW.update(KWX)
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
        if l in LEX['facts']: cats.append(('fl3',LEX['facts'][l]))
        if l in LEX['factbase']: cats.append(('fl',LEX['factbase'][l]))
        if l in LEX['factneg']: cats.append(('fl3neg',LEX['factneg'][l]))
        if l in LEX['adj']: cats.append(('adj',l))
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
        if {c[0] for c in cats}=={'adj','vpp'}:     # 'must already be locked', 'is locked' are the state; 'must be locked by' is the action
            st=prev in('is','isnot') or prev=='be' and len(res)>1 and res[-2][0]=='already'
            cats=[c for c in cats if (c[0]=='adj')==st]
        if len(cats)>1:
            nounish=prev in('each','every','a','any','no','the','num','ofsame','every2')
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
        e=fresh('e'); return ('q','ex',e,LEX['verbs'][b][2],('and',('ctx',V(e)),app(f,V(e))))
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

def sub(t,f):   # rewrite nodes
    if isinstance(t,tuple):
        r=f(t)
        if r is not None: return r
        return tuple(sub(c,f) for c in t)
    return t
def bindlab(p,L):               # p: a condition mentioning label L  ->  a property of the labelled thing
    return lam(E,lambda x:sub(p,lambda u:x if u==('lab',L) else None))
def same(a,b):
    if a!=b: raise Err("the label after 'such that' must be %s, not %s"%(a,b))
def front(TP,m):                # a fronted phrase fills the action's slot
    n=[0]
    def f(u):
        if u and u[0]=='ctx': n[0]+=1; return ('and',('ctx',u[1]),app(TP,u[1]))
    r=sub(m,f)
    if not n[0]: raise Err('a time phrase needs an action, and this claim has none')
    return r
def onevent(TP): return lam(Q,lambda W:lam(ET,lambda f:app(W,lam(E,lambda e:('and',app(TP,e),app(f,e)),'e')),'f'),'V')   # inside the action's own quantifier
def comp(A,B): return lam(Q,lambda W:app(A,app(B,W)),'V')
def intotal(c,n,TP): return lam(Q,lambda W:lam(ET,lambda f:('and',app(times(c,n),W,f),('not',app(W,lam(E,lambda e:('and',('not',app(TP,e)),app(f,e)),'e')))),'f'),'V')
IN=lambda q,n:lam(E,lambda e:('q',q,(m:=fresh('m')),n,('in',e,V(m))))
G=[g for g in G if g[:2]!=('NR',['n','outside','every','n']) and g[:2]!=('NA',['any','n'])]
G+=[
 # time phrases about a named thing or a named action: TP under every/a/number, TN under a negation
 ('TP',['during','a','n'],lambda _,__,n:IN('ex',n)),
 ('TP',['TL'],lambda t:t),
 ('TN',['during','any','n'],lambda _,__,n:IN('ex',n)),
 ('TN',['TL'],lambda t:t),
 ('TL',['during','label'],lambda _,l:lam(E,lambda e:('in',e,('lab',l)))),
 ('TL',['outside','every','n'],lambda _,__,n:lam(E,lambda e:('not',app(IN('ex',n),e)))),
 ('TL',['within','DUR','after','D'],lambda _,d,__,x:lam(E,lambda e:('win',0,d,e,x[3][2]))),
 # the thing: "request that arrives during ...", "request X such that X arrives during ..."
 ('NR',['n','that','hap','TP'],lambda n,_,__,t:(n,t)),
 ('NR',['n','label','suchthat','label','hap','TP'],lambda n,l,_,l2,__,t:(same(l,l2),(n,bindlab(app(t,('lab',l)),l)))[1]),
 ('NA',['any','NN'],lambda _,n:quant('ex',*n)),
 ('NN',['n'],lambda n:(n,)),
 ('NN',['n','that','hap','TN'],lambda n,_,__,t:(n,t)),
 ('NN',['n','label','suchthat','label','hap','TN'],lambda n,l,_,l2,__,t:(same(l,l2),(n,bindlab(app(t,('lab',l)),l)))[1]),
 # the action: "with an answer X such that X happens during ...", ", each answer during ..."
 ('A',['with','a','n','label','suchthat','label','hap','TP'],lambda _,__,n,l,___,l2,____,t:(same(l,l2),onevent(bindlab(app(t,('lab',l)),l)))[1]),
 ('AN',['with','a','n','label','suchthat','label','hap','TN'],lambda _,__,n,l,___,l2,____,t:(same(l,l2),onevent(bindlab(app(t,('lab',l)),l)))[1]),
 ('A',[',','each','n','TP'],lambda _,__,n,t:onevent(t)),
 ('A',['cmp','num','times','intotal',',','TP'],lambda c,k,_,__,___,t:intotal(c,k,t)),
 ('A',[',','cmp','num','times','inperiod'],lambda _,c,k,__,___:times(c,k)),
 ('A',[',','each','n','hapg','TP'],lambda _,__,n,___,t:onevent(lam(E,lambda e:app(t,('fun','of',e))))),
 ('A',['cmp','num','times','intotal',',','each','n','TP'],lambda c,k,_,__,___,____,n,t:intotal(c,k,t)),
 ('C',['when','a','n','vi3',',','duringthe','DUR','after','D',',','M'],lambda w,a,n,b,c,_,d,__,x,c2,m:app(whenc(n,b),front(lam(E,lambda e:('win',0,d,e,x[3][2])),m))),
 ('M',['no','n','by','D','may','hap','TN'],lambda _,n,__,d,___,____,t:('not',('q','ex',(e:=fresh('e')),n,('and',('eq',('fun','by',V(e)),d[3][2]),app(t,V(e)))))),
 # in front: always the action
 ('C',['during','every','n',',','M'],lambda _,__,n,c,m:('q','all',(x:=fresh('x')),n,front(lam(E,lambda e:('in',e,V(x))),m))),
 ('C',['thereis','a','n','duringwhich','M'],lambda _,__,n,w,m:('q','ex',(x:=fresh('x')),n,front(lam(E,lambda e:('in',e,V(x))),m))),
 ('C',['thereis','a','n','label','suchthat','during','label',',','M'],lambda _,__,n,l,___,____,l2,c,m:(same(l,l2),('q','ex',fresh(l),n,front(lam(E,lambda e:('in',e,('lab',l2))),m)))[1]),
 ('C',['forevery','n','label',',','during','label',',','M'],lambda _,n,l,__,___,l2,c,m:(same(l,l2),('q','all',fresh(l),n,front(lam(E,lambda e:('in',e,('lab',l2))),m)))[1]),
 ('C',['when','a','n','vi3',',','within','DUR','after','D',',','M'],lambda w,a,n,b,c,_,d,__,x,c2,m:app(whenc(n,b),front(lam(E,lambda e:('win',0,d,e,x[3][2])),m))),
]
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
# --- facts that last. NOW is the moment of the event the claim is about; a claim that leaves it open is refused
NOW=V('NOW_0')
def wn(np):                      # subject or object of a "when" clause: "a N" ranges over every N, "the N" is one thing
    return np
def whent(b,parts):              # parts: [(role, np)] in order
    def g(p):
        e=fresh('e'); conds=[]; binders=[]
        for r,np in parts:
            if np[0]=='EACH': x=np[1]; binders.append((x,np[2])); conds.append(('eq',('fun',r,V(e)),V(x)))
            else: conds.append(('eq',('fun',r,V(e)),np[3][2]))
        q=subst(p,'NOW_0',V(e)); t=conds[-1]
        for c in reversed(conds[:-1]): t=('and',c,t)
        body=('q','all',e,LEX['verbs'][b][2],('imp',t,q))
        for x,n in reversed(binders): body=('q','all',x,n,body)
        return body
    return g
def prep(b,t):
    if LEX['prep'].get(b)!=t: raise Err("'%s' goes with '%s', not '%s'"%(b,LEX['prep'].get(b),t) if b in LEX['prep'] else "'%s' takes no '%s ...'"%(b,t))
    return b
aft=lambda x,y:('after',x,y)
state=lambda f,o:('VPs',lam(E,lambda x:app(o,lam(E,lambda y:('holds',f,x,y,NOW)))) if o else lam(E,lambda x:('holds',f,x,NOW)))
notstate=lambda d,f,o:('not',app_subj(d,state(f,o)))
def moment(n,vp):
    m=fresh('m'); return ('q','all',m,'moment',subst(app_subj(quant('all',n),vp),'NOW_0',V(m)))
G+=[
 ('WN',['a','n'],lambda _,n:('EACH',fresh('x'),n)),
 ('WN',['a','n','label'],lambda _,n,l:('EACH',fresh(l),n)),
 ('WN',['D'],lambda d:d),
 ('WHEN',['when','WN','vt3','WN',','],lambda _,x,b,y,c:whent(b,[(R3(b),x),(RO(b),y)])),
 ('WHEN',['when','WN','vt3','WN','to','WN',','],lambda _,x,b,y,t,z,c:whent(prep(b,t),[(R3(b),x),(RO(b),y),('to',z)])),
 ('WHEN',['when','D','vi3',','],lambda _,x,b,c:whent(b,[(R3(b),x)])),
 ('C',['WHEN','M'],lambda w,m:w(m)),
 ('C',['WHEN','duringthe','DUR','after','D',',','M'],lambda w,_,d,__,x,c2,m:w(front(lam(E,lambda e:('win',0,d,e,x[3][2])),m))),
 ('VP',['come','after','a','n'],lambda _,__,a,n:('VPs',lam(E,lambda x:('q','ex',(y:=fresh('x')),n,aft(x,V(y)))))),
 ('VP',['come','after','a','n','ofsame','n'],lambda _,__,a,n,s,m:('VPs',lam(E,lambda x:('q','ex',(y:=fresh('x')),n,('and',aft(x,V(y)),('eq',('fun','of',x),('fun','of',V(y)))))))),
 ('VP',['come','after','a','n','bysame','n'],lambda _,__,a,n,s,m:('VPs',lam(E,lambda x:('q','ex',(y:=fresh('x')),n,('and',aft(x,V(y)),('eq',('fun','by',x),('fun','by',V(y)))))))),
 ('VP',['already','fl','D'],lambda _,f,o:state(f,o)),
 ('VP',['already','be','adj'],lambda _,__,f:state(f,None)),
 ('M',['D','mustnot','already','fl','D'],lambda d,_,__,f,o:notstate(d,f,o)),
 ('M',['D','mustnot','already','be','adj'],lambda d,_,__,___,f:notstate(d,f,None)),
 ('C',['moment',',','every','n','must','fl','ON'],lambda _,c,e,n,m,f,o:moment(n,state(f,o))),
 # lines of a story file: these describe, they don't claim
 ('C',['atstart',',','FACT'],lambda _,c,f:('START',f)),
 ('C',['inscene','num',',','FACT'],lambda _,k,c,f:('SAYS',k,f)),
 ('C',['inscene','num',',','D','vt3','D'],lambda _,k,c,x,b,y:('EVENT',k,b,{R3(b):x,RO(b):y})),
 ('C',['inscene','num',',','D','vt3','D','to','D'],lambda _,k,c,x,b,y,t,z:('EVENT',k,prep(b,t),{R3(b):x,RO(b):y,'to':z})),
 ('C',['inscene','num',',','D','vi3'],lambda _,k,c,x,b:('EVENT',k,b,{R3(b):x})),
 ('FACT',['D','fl3','D'],lambda x,f,y:(True,f,x,y)),
 ('FACT',['D','is','adj'],lambda x,_,f:(True,f,x)),
 ('FACT',['every','n','fl3','D'],lambda _,n,f,y:(True,f,('EVERY',n),y)),
 ('FACT',['every','n','is','adj'],lambda _,n,__,f:(True,f,('EVERY',n))),
 ('FACT',['D','doesnot','fl','D'],lambda x,_,f,y:(False,f,x,y)),
 ('FACT',['D','fl3neg','D'],lambda x,f,y:(False,f,x,y)),
 ('FACT',['D','isnot','adj'],lambda x,_,f:(False,f,x)),
]
def rebuild():
    global NT,ACT,GOTO,CONF,NST
    NT={l for l,_,_ in G}
    ACT,GOTO,CONF,NST=lr1()
    assert not CONF,CONF
rebuild()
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
def typeof2(t):
    def z(u): return ('eq',u[1],u[1]) if isinstance(u,tuple) and u and u[0]=='ctx' else ('eq',)+u[1:] if isinstance(u,tuple) and u and u[0]=='neq' else u
    def w(u): return tuple(w(c) for c in z(u)) if isinstance(u,tuple) else u
    return typeof(w(t))
def strip(t):   # unused slots disappear
    if not isinstance(t,tuple): return t
    if t and t[0]=='ctx': return ('top',)
    t=tuple(strip(c) for c in t)
    if t and t[0]=='and':
        if t[1]==('top',): return t[2]
        if t[2]==('top',): return t[1]
    return t
def closed(t):
    if 'NOW_0' in repr(t): raise Err('a fact needs a moment: "When ..., ... must already ..."')
    return t
def consequent(f):   # what a When-claim says about each event
    while f[0]=='q' and f[1]=='all': f=f[4]
    return f[2] if f[0]=='imp' else f
def compile0(s,trace=False):
    raw=parse(s)
    if raw[0] in('START','SAYS','EVENT'): raise Err('this line describes the story; it is not a claim to check')
    raw=closed(raw); assert typeof2(raw)=='t'
    n=strip(nf(raw)); f=resolve(fixcount(n),LEX)
    seen=set();prev=None;toks=lexer(s)
    for i,(c,val) in enumerate(toks):   # an antecedent must come earlier in the sentence
        if c=='n':
            if prev=='the' and val not in seen and not(i+1<len(toks) and toks[i+1][0]=='of') and val not in LEX['unique']: raise Err("'the %s' comes before the %s is introduced"%(val,val))
            if prev!='the': seen.add(val)
        if c in('vi3','vt3'): seen.add(LEX['verbs'][val][2])
        prev=c
    if s.startswith('When') and not has(consequent(f),('win','in','holds')): raise Err('a When-claim needs a time phrase, or "must already ..."')
    return f
def has(t,ks): return isinstance(t,tuple) and (t and t[0] in ks or any(has(c,ks) for c in t))

# ================= wordings with two readings: refused, with one rewrite per reading =================
PLUR['logs']='log'
# ---------------- the two-reading patterns, refused with rewrites
timed=lambda n:LEX['nouns'].get(n,'thing')!='thing' or n in EVN
ARR={'request':'arrive'}
hapw=lambda n,pl=False:ARR.get(n,'happen')+('' if pl else 's')
sing=lambda w:PLUR.get(w,w)
class Two(Err):
    def __init__(s,why,rw): s.why=why;s.rw=rw;Err.__init__(s,why+''.join('\n     %s: %s'%(k,v) for k,v in rw.items()))
def an(w): return ('an ' if w[0] in 'aeiou' else 'a ')+w
low=lambda s:s[0].lower()+s[1:]
C_=r'(?:at least|at most|exactly) \d+'
def two(s):
    b=s.strip()[:-1]; num=bool(re.search(r'(at least|at most|exactly) (?!1 )\d+ (?!times?\b|m?s\b)',b,re.I))
    W=r'(?P<sub>.+?) (?P<mod>must not|must|may) (?P<v>\w+) (?P<det>any|every|an?|'+C_+r') (?P<n>\w+)'
    m=re.fullmatch(r'(?P<pre>When [^,]+, )?'+W+r' (?P<tp>(?P<p>during|outside|within)( (?P<q>any|every|an?|\d+ \w+ after the)) (?P<m>\w+))(?P<rest>.*)',b)
    if m:   # 1. a time phrase straight after a noun that has a time of its own
        g=m.groupdict();n=sing(g['n']);pre=g['pre'] or ''
        if timed(n) and not(g['p']=='within' and (g['m']==n or not pre)):
            pl=g['det'][-1].isdigit() and not g['det'].endswith(' 1')
            head='%s %s %s %s %s'%(g['sub'],g['mod'],g['v'],g['det'],g['n']); ev=LEX['verbs'][g['v']][2]; rest=g['rest']; M=g['m']
            neg=g['mod']!='must'; ing=ARR.get(n,'happen').rstrip('e')+'ing'
            noun='%s%s that %s %s%s.'%(pre,head,hapw(n,pl),g['tp'],rest)
            if g['p']=='during' and num and not neg:
                raise Two("'%s' can describe the %s or the %s, and can mean one %s or several."%(g['tp'],n,ev,M),{
                 'during -> %s, %s: any'%(ev,M):'%s, each %s during %s%s.'%(head,ev,an(M),rest),
                 'during -> %s, %s: one'%(ev,M):'There is %s during which %s%s.'%(an(M),low(head),rest),
                 'during -> %s, %s: any'%(n,M):'%s, each %s %s during %s%s.'%(head,n,ing,an(M),rest),
                 'during -> %s, %s: one'%(n,M):'There is %s X such that %s that %s during X%s.'%(an(M),low(head),hapw(n,pl),rest)})
            if g['p']=='during': a='During every %s, %s%s.'%(M,low(head),rest) if neg else '%s, each %s during %s%s.'%(head,ev,an(M),rest)
            elif g['p']=='within': a='%s%s, %s%s.'%(pre,'during the '+g['tp'][7:] if neg else g['tp'],low(head),rest)
            else: a='%s with %s X such that X happens %s%s.'%(head,an(ev),g['tp'],rest)
            raise Two("'%s' can describe the %s or the %s."%(g['tp'],n,ev),{'%s -> %s'%(g['p'],ev):a,'%s -> %s'%(g['p'],n):noun})
    # 2. a count beside a time limit, in either order
    m=re.fullmatch(r'(?P<h>.+?) (?P<tp>within \d+ \w+ after the \w+) (?P<c>(?:at least|at most|exactly) \d+ times?)',b) or re.fullmatch(r'(?P<h>.+?) (?P<c>(?:at most|exactly) \d+ times?) (?P<tp>within \d+ \w+ after the \w+)',b)
    if m: raise Two("the count can cover only the time limit, or everything.",
        {'count -> in the time limit':'%s %s, %s in that period.'%(m['h'],m['tp'],m['c']),'count -> all':'%s %s in total, %s.'%(m['h'],m['c'],m['tp'])})
    # 3. two time phrases in a row, the first ending in a noun with a time
    m=re.fullmatch(r'(?P<h>.+ (?P<n>\w+) within \d+ \w+ after the (?P=n)) during (?P<m>an? \w+)',b)
    if m:
        ev=LEX['verbs'][re.search(r'must (\w+)',b)[1]][2]; h=m['h']; w=re.search(r' within .*',h)[0]
        raise Two("'during %s' can describe the %s or the %s."%(m['m'],m['n'],ev),
          {'during -> '+ev:'%s, each %s during %s.'%(h,ev,m['m']),'during -> '+m['n']:'%s that %s during %s%s.'%(h[:-len(w)],hapw(m['n']),m['m'],w)})
    # 4. a count with "during a": one period or several
    m=re.fullmatch(r'(?P<h>(?P<sub>.+?) must (?P<v>\w+) .*?) during (?P<m>an? \w+)',b)
    if m and re.search(C_,m['h'],re.I) and ', each ' not in b and not b.startswith('There is'):
        ev=LEX['verbs'][m['v']][2]; c=re.search(r' (at least|at most|exactly) (\d+) times?$',m['h']); mm=m['m']; M=mm.split()[1]
        r=re.search(r' (\w+)( [A-Z] such that [A-Z]| that) (arrive|happen)s?$',m['h'])
        w=re.search(r' with an? \w+ [A-Z] such that [A-Z] happens$',m['h'])
        if c:
            h=m['h'][:c.start()]
            rw={'one %s'%M:'There is %s during which %s.'%(mm,low(m['h'])),'every %s in some %s'%(ev,M):'%s in total, each %s during %s.'%(m['h'],ev,mm)}
            o=re.search(r'every (\w+)$',h)
            if o and timed(o[1]): rw['during -> '+o[1]]='%s that %s during %s%s.'%(h,hapw(o[1]),mm,c[0])
        elif w: h=m['h'][:w.start()]; rw={'any':'%s, each %s during %s.'%(h,ev,mm),'one':'There is %s during which %s.'%(mm,low(h))}
        elif r:
            n=sing(r[1]); h=m['h'][:r.start()]+' '+r[1]
            rw={'any':'%s, each %s %s during %s.'%(h,n,r[3].rstrip('e')+'ing',mm),'one':'There is %s X such that %s that %s during X.'%(mm,low(h),r[3])}
        else: rw={'any':'%s, each %s during %s.'%(m['h'],ev,mm),'one':'There is %s during which %s.'%(mm,low(m['h']))}
        raise Two("'during %s' can mean one %s or several."%(mm,M),rw)
    # 5. "within" in front of a prohibition can be heard as a deadline for stopping
    m=re.fullmatch(r'(When [^,]+, )within (.+?), (.+ must not .+|no .+)',b)
    if m: raise Err("'within' before 'must not' can sound like a deadline for stopping. Write: %sduring the %s, %s."%m.groups())
    if 'in that period' in b and not re.search(r'within \d+ \w+ after [^,]+, '+C_+' times? in that period',b): raise Err("'in that period' needs a time limit just before it")
def compile_(s):
    labs=re.findall(r'(?<![.\w])([A-Z])(?=[ ,.])',re.sub(r'^A ','a ',s))
    toks=s.replace(',',' ,').split()
    bind=[t for p,t in zip(toks,toks[1:]) if re.fullmatch(r'[A-Z],?\.?',t) and sing(p.lower()) in set(LEX['nouns'])|EVN]
    for l in set(labs):
        if labs.count(l)<2: raise Err('the label %s is never used'%l)
        if bind.count(l)>1: raise Err('the label %s is given twice'%l)
    two(s)
    if re.search(r'times?, each',s): raise Err("'each' after a count of times could limit the count or add to it: say 'in total'")
    for a,b in zip(toks,toks[1:]):
        if b.rstrip('s')=='arrive' and sing(a) not in('that','request') and not re.fullmatch('[A-Z]',a): raise Err('only a request arrives')
    m=re.search(r'must(?: not)? (\w+) ',s)
    for x in re.findall(r'(?:with an?|, each) (\w+)(?! arriving| happening)\b',s):
        if m and m[1] in LEX['verbs'] and LEX['verbs'][m[1]][2]!=x: raise Err("the action here is '%s', not '%s'"%(LEX['verbs'][m[1]][2],x))
    m=re.search(r', each (\w+) (?:arriving|happening)',s); o=re.search(r'must \w+ (?:every|an?|(?:at least|at most|exactly) \d+) (\w+)',s)
    if m and (not o or sing(o[1])!=m[1]): raise Err("'each %s' must name the thing the action is done to"%m[1])
    return compile0(s)
def pin(s,pins):
    '''PROPOSED: settle a refused sentence from outside, one pin per open choice. Each pin names its choice by content.'''
    try: compile_(s)
    except Two as e:
        hit=[(k,r) for k,r in e.rw.items() if all(p in [x.strip() for x in k.split(',')] for p in pins)]
        if not hit: raise Err('the pin %s fits none of the open choices: %s'%(pins,' | '.join(e.rw)))
        if len(hit)>1: raise Err('still open: '+' | '.join(k for k,_ in hit))
        return compile_(hit[0][1])
    raise Err('nothing to pin: the sentence has one reading')
