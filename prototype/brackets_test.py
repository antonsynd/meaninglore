"""Does brackets.py find every attachment ambiguity without regexes, and keep the accepted sentences as they were?
  python3 brackets_test.py            exits with 1 if a check fails. SHOW=1 lists the sentences the sweep disagrees about"""
import sys,os,random,itertools,collections,multiprocessing
import brackets as B, lang, log, worlds
from lang import LEX,Two,Err
from histories import dense,adapt
from suite import S,X,A,L,R,ot,am,fl
from labels_test import OLD,canon
bad=0
def ok(name,x,more=''):
    global bad; bad+=not x; print('ok  ' if x else 'FAIL',name,more)
rng=random.Random(5); H=[adapt(worlds.make(rng) if i%2 else dense(rng)) for i in range(3000)]
seen={}
def sig(f):                     # a formula's verdict on every history: two formulas that always agree count as one reading
    k=repr(canon(f))
    if k not in seen: seen[k]=tuple(bool(log.ev(f,W,{})) for W in H)
    return seen[k]
def new(s):                     # -> 'one' | 'many' | 'scope' | 'refused', readings
    try: rs,_=B.readings(s)
    except Err: return 'refused',[]
    return ('many' if len(rs)>1 else 'scope' if rs[0]['scope'] else 'refused' if rs[0]['also'] else 'one'),rs
def old(s):                     # the same for lang.py; its readings are the rewrites it offers
    try: return 'one',{'':lang.compile_(s)}
    except Two as e: return 'many',{k:lang.compile_(r) for k,r in e.rw.items()}
    except Err: return 'refused',{}

print('--- 1. the accepted sentences')
T=S+[s for s,_ in X]; same=[s for s in T if new(s)[0]=='one' and canon(B.compile_(s))==canon(lang.compile_(s))]
ok('keep their formula',len(same)==len(T),'%d of %d'%(len(same),len(T)))

print('--- 2. the sentences lang.py refuses for two readings')
MORE=["When a request fails, the server must not answer any request during any maintenance.","When a request fails, the server must log every request during a maintenance.",
 "When a request fails, the server must log at least 2 requests during a maintenance.","When a request fails, the server must log the request exactly 2 times during a maintenance.",
 "Every deploy must be approved by at least 2 admins during a maintenance.","The server must log no request during a maintenance.",
 "The server must not answer any request within 200 ms after the request during any maintenance.","Every request must be answered by the server within 200 ms after the request during a maintenance.",
 "There is a request X such that the server must log X exactly 1 time within 10 s after X.","There is a failure X such that the server must not answer any request within 10 s after X.",
 "There is a failure X such that the server must answer every request within 10 s after X."]
missed=[]
for s in OLD+MORE:
    k,rs=new(s); have={sig(r['formula']) for r in rs}
    if k not in('many','scope'): missed.append((s,'accepted'))
    for name,f in old(s)[1].items():
        if 'one' in name.split() or name.endswith(': one') or name.startswith('one '): continue      # one maintenance or several: scope, not brackets
        if sig(f) not in have: missed.append((s,name))
print('  ',len(OLD+MORE),'sentences')
ok('all are refused again',not[m for m in missed if m[1]=='accepted'])
ok('every reading found but one',[m for m in missed]==[("The server must log every request exactly 2 times during a maintenance.",'during -> request')],'(it is split by the count, so no bracket can hold it)')
ok('"after" a maintenance is still refused',new("There is a maintenance X such that the server must log X within 10 s after X.")[0]=='refused')

print('--- 3. two sentences that lang.py accepts')
s="When a request fails, the server must log every request that arrives during a maintenance within 10 s after the failure."
D=10000
def w3(kind):
    def f(W):
        M=W['maintenance']
        for r in R(W):
            for x in fl(W,r):
                inwin=lambda t:0<=t-x['t']<=D
                for q in R(W):
                    ms=[m for m in M if m['t']<=q['t']<=m['end']]
                    if kind=='log' and ms and not any(inwin(l['t']) for l in L(W,q)): return False
                    if kind=='arrive' and ms and inwin(q['t']) and not L(W,q): return False
                    if kind=='maintenance' and any(inwin(m['t']) and inwin(m['end']) for m in ms) and not L(W,q): return False
        return True
    return tuple(f(W) for W in H)
rs=B.readings(s)[0]; ok('three readings, each matching a check written by hand',{sig(r['formula']) for r in rs}=={w3(k) for k in('log','arrive','maintenance')} and len(rs)==3)
for r in rs: print('      ',r['text'])
notes=[]; f=B.compile_("Every deploy must be approved by an admin that has a token within 10 min after the deploy.",notes)
ok("'has' has no time, so one reading is left, with a note",notes==["the word list gives 'has' no time"] and canon(f)==canon(lang.compile_("Every deploy must be approved by an admin that has a token within 10 min after the deploy.")))

print('--- 4. sweep: every combination of a small set of parts')
TP=['during a maintenance','outside every maintenance','within 200 ms after the request','within 10 s after the failure']
def combos():
    for pre,(mod,det),rel,p1,p2,c in itertools.product(['','When a request fails, '],[('must','every'),('must','a'),('must','no'),('must','at least 2'),('must not','any')],
            ['',' that has a token',' that arrives during a maintenance',' that arrives outside every maintenance'],['']+TP,['']+TP,['',' exactly 1 time']):
        if p1==p2 or not p1 and p2 or not pre and 'failure' in p1+p2 or c and mod=='must not': continue
        s='%sThe server %s log %s request%s%s%s%s%s.'%(pre,mod,det,'s' if '2' in det else '',rel.replace('has','have').replace('arrives','arrive') if '2' in det else rel,p1 and ' '+p1,p2 and ' '+p2,c)
        if mod=='must not': s=s.replace('a maintenance','any maintenance')
        yield s.replace(', The',', the')
def one(s):
    k,rs=new(s); n=w=0; d=0
    for r in rs if k=='many' else []:
        if r['also'] and 'no brackets' in r['also']: continue
        n+=1; back=B.readings(r['text'])[0]; w+=not(len(back)==1 and canon(back[0]['formula'])==canon(r['formula']))
    if k=='many': d=len({sig(r['formula']) for r in rs})
    return s,(old(s)[0],k),n,w,d,len(rs)
out=collections.Counter(); ex=collections.defaultdict(list); texts=wrong=0; never=[]; some=0
with multiprocessing.get_context('fork').Pool() as pool:
    for s,k,n,w,d,m in pool.imap(one,list(combos()),chunksize=8):
        out[k]+=1; ex[k].append(s); texts+=n; wrong+=w
        if k[1]=='many': some+=d<m; never+=[(s,k[0])]*(d==1)
print('   lang.py -> brackets.py:',', '.join('%s -> %s %d'%(*k,v) for k,v in sorted(out.items())))
ok('nothing lang.py refuses for two readings is accepted',not ex['many','one'],ex['many','one'][:2] or '')
ok('every bracketing offered is accepted and gives its own reading',texts and not wrong,'%d bracketings'%texts)
many=sum(v for k,v in out.items() if k[1]=='many')
print('   of the %d refused for several readings, %d include two that never differ on %d histories, and in %d none of them ever differ'%(many,some,len(H),len(never)))
if os.environ.get('SHOW'):
    print('never differ',collections.Counter(k for _,k in never)); print(*['    '+x for x,_ in never[:40]],sep='\n')
    for k in(('one','many'),('refused','one'),('one','refused'),('many','refused'),('many','one'),('one','scope')): print(k,len(ex[k]));print(*['    '+x for x in ex[k][:6]],sep='\n')

print('--- 5. roles and tags')
def why(s):
    try: B.compile_(s)
    except Err as e: return str(e)
ok('a role takes only what the word list says',why("The server must answer every deploy within 200 ms after the deploy.")=='an answer is of a request, not of a deploy')
LEX['nouns'].update(dog='thing',man='thing',telescope='thing',kettle='thing',ghost='thing'); LEX['unique'].add('kettle')
LEX['verbs'].update(see=('sees','seen','sighting','by','of'),wash=('washes','washed','wash','by','of')); LEX['verbs']['poop']=('poops',None,'poop','by',None)
LEX['roles'].update(sighting={'by':('animal',),'of':('visible',),'with':('instrument',)},poop={'by':('animal',)}); LEX['roles']['wash']={'by':('animal',),'of':('visible',)}
lang.EVN|={'sighting','poop','wash'}
LEX['tags'].update(dog=('animal','visible'),man=('animal','visible','holder'),telescope=('instrument','visible'),kettle=('animal','visible'))
B.LOOSE.append(('VP',['vi'],lambda b:('VPt',B.R3(b),B.verb(b)))); B.RULES['VP'].append(len(B.LOOSE)-1)      # lang.py has no "must poop"
ok('poop takes an animal',why("Every dog must poop.") is None and why("Every telescope must poop.")=='a poop is by an animal, not by a telescope')
ok('one thing can have a tag of its own',why("The kettle must poop.") is None)
ok('no tag means it does not fit',why("Every ghost must poop.")=='a poop is by an animal, not by a ghost')
s="Every man must see a dog with a telescope."
rs,_=B.readings(s); ok('two readings while nothing says who can hold things',len(rs)==2); print(*['       '+r['text'] for r in rs],sep='\n')
LEX['sig']['owned']=(('holder',),None); notes=[]
ok('a tag leaves one, and the author is told',why(s) is None and (B.compile_(s,notes) and notes)==['a dog is not a holder'],notes)
s="Every dog must see a man with a telescope."; ok('no tag settles this one, so it is refused',len(B.readings(s)[0])==2)
ok('written brackets settle it',canon(B.compile_("Every dog must see [a man with a telescope]."))!=canon(B.compile_("Every dog must [see a man] with a telescope.")))
s="Every man must wash a dog with a telescope."
ok('when no reading is possible, the reason is given',why(s) in('a dog is not a holder',"the word list gives a wash no 'with'"),why(s))

print('--- 6. brackets as input')
s="The server must not answer any request during any maintenance."
ok('they can go anywhere a phrase does',canon(B.compile_("[[The server] must not [answer [any request]] [during any maintenance]]."))==canon(B.compile_("The server must not answer [any request] during any maintenance.")))
ok('a bracket that fits no phrase is refused',why("The server must [not answer any] request during any maintenance.") in("a bracket splits 'must not'",'the brackets fit no reading') and why("The server must answer [every request within] 200 ms after the request.")=='the brackets fit no reading')
ok('unbalanced brackets are refused',why("The server must [log every request.")=="'[' without ']'")
print('failed:',bad); sys.exit(bad>0)
