"""Read a story file (words, starting facts, rules, scenes) and report gaps, contradictions and broken rules.
    python3 facts.py riddle.story            all reports
    python3 facts.py riddle.story --at 6     what is true at the end of scene 6
A fact starts when an event starts it and holds until an event ends it. Events in one scene happen in the order listed."""
import re,sys,copy
import lang,log
from lang import Err,compile_,has
CLEAN={k:copy.deepcopy(v) for k,v in lang.LEX.items()}
BASE=dict(PLUR=dict(lang.PLUR),EVN=set(lang.EVN),KWX=dict(lang.KWX),UN=dict(lang.UN),MULTI=list(lang.MULTI))
def restore():
    lang.LEX.clear(); lang.LEX.update(copy.deepcopy(CLEAN))
    for k,v in BASE.items():
        o=getattr(lang,k); o.clear(); (o.extend if isinstance(o,list) else o.update)(v)
    log.LEX=lang.LEX
class Story:
    def __init__(s,text):
        s.kind={};s.members={};s.facts={};s.verbs={};s.start=[];s.rules=[];s.lines=[];s.unit='scene'
        for k in('nouns','verbs','rels','passrel','funs','control','roles'): lang.LEX[k].clear()
        lang.LEX['unique'].clear();lang.PLUR.clear();lang.EVN.clear()
        for k in('facts','factbase','factneg','prep'): lang.LEX[k].clear()
        lang.LEX['adj'].clear()
        sec=None;buf='';ev=None
        for no,raw in enumerate(text.split('\n'),1):
            ln=raw.split('#')[0].rstrip()
            if not ln.strip(): continue
            try:
                if re.fullmatch('[A-Z]+',ln.strip()):
                    if buf: raise Err('the rule before this has no full stop')
                    sec=ln.strip()
                    if sec in('SCENES','STEPS','DAYS'):
                        s.unit=sec[:-1].lower(); lang.UN[s.unit]=lang.UN[s.unit+'s']=1; lang.MULTI.insert(0,'in '+s.unit); lang.KWX['in_'+s.unit]='inscene'
                        s.compile_rules()
                    elif sec not in('THINGS','FACTS','EVENTS','START','RULES'): raise Err('unknown section '+sec)
                    continue
                x=ln.strip()
                if sec=='THINGS': s.thing(x)
                elif sec=='FACTS': s.fact(x)
                elif sec=='EVENTS':
                    m=re.match(r'(needs|starts|ends)\s+(.*)',x)
                    if m: s.effect(ev,m[1],m[2])
                    else: ev=s.event(x)
                elif sec=='START': s.start+=[(no,)+f for f in s.ground(lang.parse(x),no,'START')]
                elif sec=='RULES':
                    buf=(buf+' '+x).strip()
                    if buf.endswith('.'): s.rules.append([buf,no,None]);buf=''
                elif sec in('SCENES','STEPS','DAYS'): s.line(x)
                else: raise Err('put a section name such as THINGS first')
            except Err as e:
                if hasattr(e,'placed'): raise
                raise Err('line %d: %s'%(no,e)) from None
        if s.rules and s.rules[0][2] is None: s.compile_rules()
        s.run()
    # --- the word list
    def new(s,w):
        if w in lang.LEX['nouns'] or w in lang.EVN: raise Err("'%s' is already in the word list"%w)
    def thing(s,x):
        m=re.fullmatch(r'(\w+) / (\w+): (.*)',x)
        if not m: raise Err("write a kind of thing as 'clue / clues: the riddle, the letter'")
        k,pl,ms=m.groups(); s.new(k); lang.LEX['nouns'][k]='thing'; lang.PLUR[pl]=k; s.members[k]=[]
        for t in filter(None,(a.strip() for a in ms.split(','))):
            n=re.fullmatch(r'the (\w+)',t)
            if not n: raise Err("name a thing as 'the' and one word, not '%s'"%t)
            s.new(n[1]); lang.LEX['nouns'][n[1]]='thing'; lang.LEX['unique'].add(n[1]); s.kind[n[1]]=k; s.members[k].append(n[1])
    def k(s,w):
        if w not in s.members: raise Err("'%s' is not a kind in THINGS"%w)
        return w
    def fact(s,x):
        m=re.fullmatch(r'([\w ]+?) / ([\w ]+?): (\w+) ([\w ]+) (\w+)',x)
        if m and m[2]==m[4]:
            base,v3=m[1].replace(' ','_'),m[2].replace(' ','_'); name=v3
            for w,o in((m[1],base),(m[2],v3)):
                if ' ' in w: lang.MULTI.insert(0,w)
            if name in s.facts: raise Err("the fact '%s' is given twice"%m[2])
            lang.LEX['facts'][v3]=name; lang.LEX['factbase'][base]=name; neg='does not '+m[1]
            if m[1].startswith('be '): neg='is not '+m[1][3:]; lang.MULTI.insert(0,neg); lang.LEX['factneg'][neg.replace(' ','_')]=name
            s.facts[name]=dict(k=(s.k(m[3]),s.k(m[5])),v3=m[2],neg=neg); return
        m=re.fullmatch(r'(\w+): (\w+) is (\w+)',x)
        if m and m[1]==m[3]: lang.LEX['adj'].add(m[1]); s.facts[m[1]]=dict(k=(s.k(m[2]),),adj=m[1]); return
        raise Err("write a fact as 'know / knows: character knows clue' or 'locked: account is locked'")
    def event(s,x):
        m=re.fullmatch(r'(\w+) / (\w+) / (\w+|-) / (\w+): (.*)',x)
        if not m: raise Err("write an event as 'tell / tells / told / telling: teller (character) tells clue to listener (character)'")
        b,v3,pp,n,fr=m.groups(); P=r'(\w+)(?: \((\w+)\))?'
        f=re.fullmatch(P+' '+v3+'(?: '+P+'(?: (to|from) '+P+')?)?',fr)
        if not f: raise Err("after the colon, say who does what: '... %s ...'"%v3)
        s.new(n); g=f.groups(); part=[(g[i],s.k(g[i+1] or g[i])) for i in(0,2,5) if g[i]]
        if g[4]: lang.LEX['prep'][b]=g[4]
        if len({p for p,_ in part})<len(part): raise Err('give each participant its own name, like teller (character)')
        roles=['of'] if len(part)==1 else ['by','of','to'][:len(part)]
        lang.LEX['verbs'][b]=(v3,None if pp=='-' else pp,n,'by' if len(part)>1 else 'of','of' if len(part)>1 else None); lang.EVN.add(n)
        lang.LEX['roles'][n]={r:(k,) for (_,k),r in zip(part,roles)}
        s.verbs[b]=dict(noun=n,v3=v3,part={p:r for (p,_),r in zip(part,roles)},kinds={r:k for (_,k),r in zip(part,roles)},needs=[],starts=[],ends=[]); return s.verbs[b]
    def effect(s,ev,what,ph):
        if ev is None: raise Err("'%s' has to come under an event"%what)
        f=None
        for name,d in s.facts.items():
            A=r'(the|every) (\w+)'
            if 'adj' in d: m=re.fullmatch(A+r' is( not)? '+name,ph); neg=m and m[3]; args=m and [(m[1],m[2])]
            else:
                m=re.fullmatch(A+' '+d['v3']+' the '+r'(\w+)',ph); n=re.fullmatch(A+' '+d['neg']+r' the (\w+)',ph) if not m else None
                neg=bool(n); m=m or n; args=m and [(m[1],m[2]),('the',m[3])]
            if m: f=(name,bool(neg),args); break
        if not f: raise Err("'%s' uses no fact from FACTS"%ph)
        name,neg,args=f
        if neg and what!='needs': raise Err("write 'ends' in place of '%s ... not'"%what)
        out=[]
        for (q,w),k in zip(args,s.facts[name]['k']):
            if q=='every':
                if what=='needs' or s.k(w)!=k: raise Err("'every %s' doesn't fit here"%w)
                out.append(('EVERY',w)); continue
            kk=ev['kinds'][ev['part'][w]] if w in ev['part'] else s.kind.get(w)
            if kk is None: raise Err("'the %s' is not part of this event, or in THINGS"%w)
            if kk!=k: raise Err("'%s' takes a %s, and the %s is a %s"%(name.replace('_',' '),k,w,kk))
            out.append(('ROLE',ev['part'][w]) if w in ev['part'] else ('NAME',w))
        ev[what].append((name,tuple(out),not neg))
    # --- lines that describe
    def ref(s,t,want):
        r=t
        if isinstance(t,tuple) and t[0]=='EVERY':
            if t[1]!=want: raise Err('this takes a %s, not a %s'%(want,t[1]))
            return s.members[want]
        r=t[3][2]
        if r[0]!='ref' or r[1] not in s.kind: raise Err("name a thing from THINGS here")
        if s.kind[r[1]]!=want: raise Err('this takes a %s, and the %s is a %s'%(want,r[1],s.kind[r[1]]))
        return [r[1]]
    def ground(s,raw,no,tag):
        if raw[0]!=tag: raise Err("write a starting fact as 'At the start, the baker knows the riddle.'")
        v,name,*args=raw[-1]
        if tag=='START' and not v: raise Err('a fact is false until something starts it, so leave this out')
        opts=[s.ref(a,k) for a,k in zip(args,s.facts[name]['k'])]; out=[()]
        for o in opts: out=[a+(b,) for a in out for b in o]
        return [(name,a,v) for a in out]
    def line(s,x):
        m=re.fullmatch(r'(\d+)\s+(.+?)\.?',x)
        if not m: raise Err("start the line with its %s number: '4  the baker finds the riddle'"%s.unit)
        raw=lang.parse('In %s %s, %s.'%(s.unit,m[1],m[2])); n=int(m[1])
        if s.lines and n<s.lines[-1]['t']: raise Err('%s %d comes after %s %d'%(s.unit,n,s.unit,s.lines[-1]['t']))
        if raw[0]=='SAYS': s.lines.append(dict(t=n,says=s.ground(raw,0,'SAYS'),text=m[2])); return
        _,_,b,args=raw; V=s.verbs[b]
        if set(args)!=set(V['kinds']): raise Err("'%s' takes %s"%(b,' and '.join(k for k in V['kinds'].values())))
        s.lines.append(dict(t=n,b=b,text=m[2],**{r:s.ref(a,V['kinds'][r])[0] for r,a in args.items()}))
    # --- rules
    def compile_rules(s):
        for r in s.rules:
            if r[2] is None:
                try: r[2]=compile_(r[0]); s.sortcheck(r[2],{})
                except Err as e: e2=Err('line %d: %s'%(r[1],e)); e2.placed=True; raise e2 from None
    def sortcheck(s,t,env):
        if not isinstance(t,tuple) or not t: return
        if t[0]=='q': return s.sortcheck(t[4],{**env,t[2]:t[3]})
        K=lambda u:env.get(u[1]) if u[0]=='v' else s.kind.get(u[1]) if u[0]=='name' else s.role(K(u[2]),u[1])
        if t[0]=='eq' and K(t[1])!=K(t[2]) and 'event' not in(K(t[1]),K(t[2])): raise Err('this rule puts a %s where a %s belongs'%(K(t[2]),K(t[1])))
        if t[0]=='holds':
            for u,k in zip(t[2:-1],s.facts[t[1]]['k']):
                if K(u)!=k: raise Err("'%s' takes a %s, not a %s"%(t[1].replace('_',' '),k,K(u)))
        for c in t[1:]: s.sortcheck(c,env)
    def role(s,noun,r):
        for v in s.verbs.values():
            if v['noun']==noun: return v['kinds'].get(r)
    # --- the story, step by step
    def run(s):
        s.hist={}                                  # fact -> [(line index or -1, True/False)], changes only
        put=lambda f,i,v:s.hist.setdefault(f,[]).append((i,v)) if s.now(f)!=v else None
        for _,name,a,v in s.start: put((name,a),-1,True)
        for i,l in enumerate(s.lines):
            if 'b' not in l: continue
            for what,v in(('ends',False),('starts',True)):
                for f in s.fill(s.verbs[l['b']][what],l): put(f[:2],i,v)
        W={'@':{}}
        for k,ms in s.members.items(): W[k]=[dict(id=m) for m in ms]
        for v in s.verbs.values(): W[v['noun']]=[]
        for i,l in enumerate(s.lines):
            if 'b' in l: W[s.verbs[l['b']]['noun']].append(dict(id='e%d'%i,t=l['t'],seq=i,**{r:l[r] for r in('by','of','to') if r in l}))
        W['moment']=[dict(id='m%d'%i,t=0 if i<0 else s.lines[i]['t'],seq=i+.5) for i in range(-1,len(s.lines))]
        W['@']={o['id']:o for so,os in W.items() if so!='@' for o in os}
        W['!holds']=lambda f,a,p:s.holds((f,a),p); s.W=W
    def now(s,f): h=s.hist.get(f); return bool(h and h[-1][1])
    def holds(s,f,p): h=[v for i,v in s.hist.get(f,[]) if i<p]; return bool(h and h[-1])
    def fill(s,L,l):
        for name,args,v in L:
            out=[()]
            for k,w in args: out=[a+(b,) for a in out for b in (s.members[w] if k=='EVERY' else [l[w]] if k=='ROLE' else [w])]
            for a in out: yield name,a,v
    # --- reports
    def need(s,f,v,i): # is fact f (or its opposite) so just before line i?
        if s.holds(f,i)==v: return None
        if not v: return 'contradiction'
        return 'contradiction' if any(x for j,x in s.hist.get(f,[]) if j<i) else 'gap'
    def fails(s,t,g,sat=False): # bindings that break t (or, with sat, that make it true)
        E=lambda u:log.ev(u,s.W,g)
        if not sat:
            if t[0]=='q' and t[1]=='all':
                for o in s.W[t[3]]: yield from s.fails(t[4],{**g,t[2]:o})
            elif t[0]=='imp':
                if E(t[1]): yield from s.fails(t[2],g)
            elif t[0]=='not': yield from s.fails(t[1],g,True)
            elif not E(t): yield g,t,True
        else:
            if t[0]=='q' and t[1]=='ex':
                for o in s.W[t[3]]: yield from s.fails(t[4],{**g,t[2]:o},True)
            elif E(t): yield g,t,False
    def reports(s):
        R={}
        def add(kind,i,src,f,v=True,g=None): R.setdefault((kind,i,f,v),[]).append(src)
        for i,l in enumerate(s.lines):
            if 'b' in l:
                for name,a,v in s.fill(s.verbs[l['b']]['needs'],l):
                    k=s.need((name,a),v,i)
                    if k: add(k,i,'need',(name,a),v)
            else:
                for name,a,v in l['says']:
                    k=s.need((name,a),v,i)
                    if k: add(k,i,'claim',(name,a),v)
        for n,(txt,no,f) in enumerate(s.rules,1):
            if f[0]=='q' and f[3]=='moment':
                before=set()
                for m in s.W['moment']:
                    bad={}
                    for g,t,v in s.fails(f[4],{f[2]:m}): bad[tuple(o['id'] for k,o in g.items() if k!=f[2])]=(g,t)
                    for b in set(bad)-before: add('broken',int(m['seq']-.5),n,(s.holdname(f),b+(None,)))
                    before=set(bad)
                continue
            for g,t,v in s.fails(f,{}):
                ev=[o for o in g.values() if 'seq' in o and o['id'][0]=='e' and o['id'][1:].isdigit()]
                i=max((o['seq'] for o in ev),default=-1)
                if t[0]=='holds':
                    a=tuple(log.term(u,s.W,g)['id'] for u in t[2:-1]); add(s.need((t[1],a),v,log.term(t[-1],s.W,g)['seq']),log.term(t[-1],s.W,g)['seq'],n,(t[1],a),v)
                else: add('broken',i,n,None)
        return R
    def holdname(s,t): return t[1] if t[0]=='holds' else next((x for x in (s.holdname(c) for c in t if isinstance(c,tuple) and c) if x),None)
    def say(s,f,v=True):
        d=s.facts[f[0]];a=['the '+x for x in f[1] if x]
        if 'adj' in d: return '%s is %s%s'%(a[0],'' if v else 'not ',d['adj'])
        return '%s %s %s'%(a[0],d['v3'] if v else d['neg'],a[1])
    def at(s,i): return 'the start' if i<0 else '%s %d'%(s.unit,s.lines[i]['t'])
    def text(s):
        out=[]
        for (kind,i,f,v),src in sorted(s.reports().items(),key=lambda x:(x[0][1],x[0][0],repr(x[0][2]))):
            src=sorted(set(src),key=str); L=s.lines[i] if i>=0 else None
            why=' and '.join('rule %d'%q if isinstance(q,int) else "the word '%s'"%L['b'] if q=='need' else 'your line' for q in src)
            if kind=='broken' and f:
                P=[a for (n,a),h in s.hist.items() if n==f[0] and a[0]==f[1][0] and s.holds((n,a),i+.5)]
                m='%s, by %s: %s'%(s.at(i),why,' and '.join(s.say((f[0],a)) for a in sorted(P)))
            elif kind=='broken': m='%s, by %s: %s'%(s.at(i),why,L['text'] if L else s.rules[src[0]-1][0])
            else:
                h=s.hist.get(f,[]); lab='%s says' if src==['claim'] else '%s needs'
                m='%s, %s: %s %s "%s"'%(s.at(i),L['text'],why,'says' if src==['claim'] else 'needs',s.say(f,v))
                if not v: j=[k for k,x in h if k<i and x][-1]; m+=', but "%s" has been true since %s'%(s.say(f),s.at(j))
                elif kind=='contradiction': j=[k for k,x in h if k<i and not x][-1]; m+=', which ended in %s'%s.at(j)
                else:
                    j=[k for k,x in h if k>=i and x]; m+=', which is first true from %s'%s.at(j[0]) if j else ', and nothing makes it true'
            out.append('%-13s  %s'%({'broken':'BROKEN RULE'}.get(kind,kind.upper()),m))
        return out
    def true_after(s,n): # facts true at the end of scene n
        p=max([i for i,l in enumerate(s.lines) if l['t']<=n],default=-1)+.5
        return sorted(f for f in s.hist if s.holds(f,p))
def load(text): restore(); return Story(text)
if __name__=='__main__':
    try:
        S=load(open(sys.argv[1]).read())
        if '--at' in sys.argv:
            n=int(sys.argv[sys.argv.index('--at')+1]); print('True at the end of %s %d:'%(S.unit,n))
            for f in S.true_after(n): print('  '+S.say(f))
        else: print('\n'.join(S.text()) or 'No gaps, contradictions or broken rules.')
    except Err as e: print('Refused:',e); sys.exit(1)
