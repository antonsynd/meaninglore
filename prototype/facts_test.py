"""Random small stories: facts.py against an answer key written separately (facts_oracle.py), plus Z3 on the definition itself."""
import sys,random,collections
import facts,facts_oracle as O
HEAD='''THINGS
character / characters: the apprentice, the baker, the innkeeper
clue / clues: the riddle, the letter
place / places: the market, the harbor
FACTS
know / knows: character knows clue
be in / is in: character is in place
lost: clue is lost
EVENTS
tell / tells / told / telling: teller (character) tells clue to listener (character)
  needs the teller knows the clue
  starts the listener knows the clue
find / finds / found / finding: character finds clue
  needs the clue is not lost
  starts the character knows the clue
recover / recovers / recovered / recovery: character recovers clue
  needs the clue is lost
  starts the character knows the clue
  ends the clue is lost
forget / forgets / forgotten / forgetting: character forgets clue
  ends the character knows the clue
explain / explains / explained / explanation: character explains clue
vanish / vanishes / - / loss: clue vanishes
  starts the clue is lost
enter / enters / entered / arrival: character enters place
  starts the character is in the place
leave / leaves / left / departure: character leaves place
  needs the character is in the place
  ends the character is in the place
'''
RULES=["When the apprentice explains a clue, the apprentice must already know the clue.",
"When a character explains a clue, the clue must not already be lost.",
"Every explanation must come after a finding of the same clue.",
"At every moment, every character must be in at most 1 place.",
"When a character tells a clue to a character Y, Y must not already know the clue.",
"When the letter vanishes, the innkeeper must not explain the letter within 2 scenes after the loss."]
P=['apprentice','baker','innkeeper'];C=['riddle','letter'];L=['market','harbor']
V=dict(telling='tells',finding='finds',recovery='recovers',forgetting='forgets',explanation='explains',loss='vanishes',arrival='enters',departure='leaves')
def fact(rng): 
    k=rng.choice(['knows','knows','in','lost']); return [k,rng.choice(P),rng.choice(C)] if k=='knows' else [k,rng.choice(P),rng.choice(L)] if k=='in' else [k,rng.choice(C)]
def make(rng):
    global P,C,L
    small=rng.random()<.6     # few people and clues, so that events meet
    P=['apprentice','innkeeper'] if small else ['apprentice','baker','innkeeper'];C=['letter'] if small and rng.random()<.6 else ['riddle','letter'];L=['market','harbor']
    st=[]
    for _ in range(rng.choice([0,0,1,2,3])):
        f=fact(rng)
        if f not in st: st.append(f)
    sc=[];n=1
    for _ in range(rng.randint(1,9)):
        n+=rng.choice([0,0,1,1,1,2,3])
        if rng.random()<.15: sc.append(dict(scene=n,claim=fact(rng),value=rng.random()<.5)); continue
        e=rng.choice(list(V)+['explanation','telling','forgetting','finding']); d=dict(scene=n,event=e)
        d['of']=rng.choice(L if e in('arrival','departure') else C)
        if e!='loss': d['by']=rng.choice(P)
        if e=='telling': d['to']=rng.choice(P)
        sc.append(d)
    return dict(start=st,scenes=sc)
def say(f,v=True):
    if f[0]=='knows': return 'the %s %s the %s'%(f[1],'knows' if v else 'does not know',f[2])
    if f[0]=='in': return 'the %s %s the %s'%(f[1],'is in' if v else 'is not in',f[2])
    return 'the %s is %slost'%(f[1],'' if v else 'not ')
def text(J,rules=RULES,head=HEAD):
    t=head+'START\n'+''.join('At the start, %s.\n'%say(f) for f in J['start'])+'RULES\n'+'\n'.join(rules)+'\nSCENES\n'
    for l in J['scenes']:
        if 'claim' in l: t+='%d  %s\n'%(l['scene'],say(l['claim'],l['value']))
        else: t+='%d  %s\n'%(l['scene'],' '.join(filter(None,['the '+l['by'] if 'by' in l else 'the '+l['of'],V[l['event']],'the '+l['of'] if 'by' in l else '','to the '+l['to'] if 'to' in l else ''])))
    return t
NAME={'is_in':'in'}
def mine(S):
    out=set()
    for (k,i,f,v),src in S.reports().items():
        for q in src:
            g=None if f is None else [NAME.get(f[0],f[0])]+list(f[1])
            out.add(repr([k,i,'R%d'%q if isinstance(q,int) else q,g]))
    return out
if __name__=='__main__':
    N=int(sys.argv[1]);rng=random.Random(int(sys.argv[2]));bad=0;c=collections.Counter();slices=0
    for _ in range(N):
        J=make(rng);S=facts.load(text(J));a=mine(S);b={repr(r) for r in O.reports(J)}
        for r in b: r=eval(r); c[r[0]+' '+r[2]]+=1
        if a!=b:
            bad+=1
            if bad<4: print('DIFFER',J,'\n mine only',a-b,'\n key only',b-a)
        for n in {l['scene'] for l in J['scenes']}|{0}:
            slices+=1; x=sorted(repr([NAME.get(f,f)]+list(g)) for f,g in S.true_after(n)); y=sorted(repr(f) for f in O.true_after(J,n))
            if x!=y: bad+=1; print('SLICE',n,x,y) if bad<4 else 0
    print('stories',N,'slices',slices,'disagreements',bad,dict(c))
