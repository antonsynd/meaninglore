"""Plant one error at a time in the story checker: does the comparison with the separate key notice?"""
import re,sys,random
import facts_test as T, facts_oracle as O
src=open('facts.py').read(); lsrc=open('log.py').read()
M=[('ends are ignored',"for what,v in(('ends',False),('starts',True)):","for what,v in(('starts',True),):"),
('starts come before ends',"(('ends',False),('starts',True))","(('starts',True),('ends',False))"),
('starting facts are ignored',"for _,name,a,v in s.start:","for _,name,a,v in []:"),
('a need is judged after its own event',"h=[v for i,v in s.hist.get(f,[]) if i<p]; return","h=[v for i,v in s.hist.get(f,[]) if i<=p]; return"),
('a failed event has no effects',"if 'b' not in l: continue","if 'b' not in l or any((s.now((n,a)))!=v for n,a,v in s.fill(s.verbs[l['b']]['needs'],l)): continue"),
('claims change the facts',"if 'b' not in l: continue","\n            if 'b' not in l:\n                for f in l['says']: put(f[:2],i,f[2])\n                continue"),
('gap and contradiction swapped',"return 'contradiction' if any(x for j,x","return 'contradiction' if not any(x for j,x"),
('gap looks at the whole story',"if j<i) else 'gap'",") else 'gap'"),
('"not already" is ignored',"if s.holds(f,i)==v: return None","if s.holds(f,i)==v or not v: return None"),
('two places allowed for one moment',"before=set(bad)","before|=set(bad)"),
('needs in the word list are skipped',"for name,a,v in s.fill(s.verbs[l['b']]['needs'],l):","for name,a,v in []:"),
('query stops before the scene ends',"if l['t']<=n]","if l['t']<n]")]
ML=[('order inside a scene is ignored by "within"',"return T(t[3])['seq']>=T(t[4])['seq']","return True"),
('"after" compares scene numbers only',"return pos(T(t[1]))>pos(T(t[2]))","return T(t[1])['t']>T(t[2])['t']"),
('window one scene short',"d<=t[2])","d<=t[2]-1)")]
import facts,log
def trial(mod,n=1500):
    rng=random.Random(3);d=0
    for _ in range(n):
        J=T.make(rng);S=mod['load'](T.text(J)); T.facts=mod
        d+=T.mine(S)!={repr(r) for r in O.reports(J)} or any(sorted(repr([T.NAME.get(f,f)]+list(g)) for f,g in S.true_after(k))!=sorted(repr(f) for f in O.true_after(J,k)) for k in {l['scene'] for l in J['scenes']})
    return d
def build(a,b):
    assert a in src,a; ns={'__name__':'m'}; exec(compile(src.replace(a,b,1),'facts-mutant','exec'),ns); return ns
print('no error planted:',trial(build("def load","def load")))
import facts_cases as FC
K='START\nAt the start, the king holds the crown.\n'
HAND=[(K+'SCENES\n1 the thief steals the crown\n2 the thief steals the crown\n',2),('RULES\nAt every moment, every character must be in at most 1 room.\nSCENES\n1 the king enters the hall\n2 the king enters the vault\n3 the king leaves the vault\n4 the king enters the vault\n',4)]
def hand(mod):   # the two hand-worked stories for what the random ones can't reach
    n=0
    for h,at in HAND:
        S=mod['load'](FC.H+h); G=facts.load(FC.H+h); w=(G.true_after(at),sorted(map(repr,G.reports()))); S=mod['load'](FC.H+h); n+=(S.true_after(at),sorted(map(repr,S.reports())))!=w
    return n
for n,a,b in M: d=trial(build(a,b))+hand(build(a,b)); print('CAUGHT' if d else 'MISSED',n,d)
ev0=log.ev
for n,a,b in ML:
    assert a in lsrc,a; ns={'__name__':'log'}; exec(compile(lsrc.replace(a,b,1),'log-mutant','exec'),ns); log.ev=ns['ev']; d=trial(build("def load","def load")); log.ev=ev0; print('CAUGHT' if d else 'MISSED',n,d)
