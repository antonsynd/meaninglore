"""Runs behind the "101" intro page. Uses an unmodified copy of ../prototype (path in argv[1]); only the word list is swapped.
Usage: python3 story.py ../prototype > results.txt   (needs z3-solver)"""
import sys, json; sys.path.insert(0,sys.argv[1])
import lang, check, log, z3
from lang import LEX, PLUR, EVN, UN, compile_, pretty, Err
from log import cex, world
# ---- extra vocabulary: story, club. Grammar and meaning rules are untouched.
LEX['nouns'].update(character='thing',town='thing',ruler='thing',guard='thing',gate='thing',officer='thing',scene='thing',
                    secret='event',change='event',expense='event')
LEX['verbs'].update({
 'visit':('visits','visited','visit','by','of'),'reveal':('reveals','revealed','revelation','by','of'),
 'mention':('mentions','mentioned','mention','by','of'),'explain':('explains','explained','explanation','by','of'),
 'watch':('watches','watched','watch','by','of'),'die':('dies',None,'death','of',None)})
EVN.update(v[2] for v in LEX['verbs'].values())
PLUR.update(officers='officer',secrets='secret',guards='guard',towns='town',characters='character',rulers='ruler',revelations='revelation',mentions='mention')
UN.update(scene=1,scenes=1)
LEX['control'].update(secret='env',death='env',change='env',visit='sys',revelation='sys',mention='sys')
UN_NOUN=LEX['nouns'].pop('scene')   # "scene" is a unit of time here; "chapter" stands for the thing that explains a change
LEX['nouns']['chapter']='thing'
def run(s,W=None):
    try: f=compile_(s)
    except (Err,AssertionError,TypeError) as e: return 'REFUSED: %s'%e
    return pretty(f) if W is None else ('holds' if (r:=cex(f,W)) is None else 'breaks at %s'%r)
def say(t): print('\n== '+t)
DEAD="When a character dies, the character must not visit any town within 12 scenes after the death."
PAY="Every secret must be revealed by a character."
KNOW="Every mention must be at least 1 scene after the revelation of the mention."
def story(death=5,mention=6,letter=None):
    ev=[('character','Oren',{}),('character','Mira',{}),('character','Vale',{}),('town','Saltmere',{}),
     ('secret','lamp',dict(t=1)),('visit','v1',dict(t=2,by='Oren',of='Saltmere')),('secret','letter',dict(t=3)),
     ('death','d1',dict(t=death,of='Oren')),('mention','m1',dict(t=mention,by='Mira',of='r1')),
     ('revelation','r1',dict(t=8,by='Vale',of='lamp')),('visit','v2',dict(t=10,by='Oren',of='Saltmere'))]
    if letter: ev.append(('revelation','r2',dict(t=letter,by='Mira',of='letter')))
    return world(ev)
if __name__=='__main__':
    say('story rules, compiled'); [print(s,'\n   ',run(s)) for s in (DEAD,PAY,KNOW)]
    say('story as written'); [print(run(s,story()),'|',s) for s in (DEAD,PAY,KNOW)]
    say('story repaired: death in 11, mention in 9, letter opened in 12'); [print(run(s,story(11,9,12)),'|',s) for s in (DEAD,PAY,KNOW)]
    F=[compile_(s) for s in (DEAD,PAY,KNOW)]
    tab={'dead':[0 if cex(F[0],story(death=d)) is None else 1 for d in range(1,13)],
         'know':[0 if cex(F[2],story(mention=m)) is None else 1 for m in range(1,13)],
         'pay':[0 if cex(F[1],story(letter=l)) is None else 1 for l in (None,12)]}
    # verdicts must not depend on the other settings, or the page's three tables would be wrong
    bad=0
    for d in range(1,13):
        for m in range(1,13):
            for l in (None,12):
                W=story(d,m,l); v=[int(cex(f,W) is not None) for f in F]
                bad+= v!=[tab['dead'][d-1],tab['pay'][1 if l else 0],tab['know'][m-1]]
    say('all 288 settings of the page controls; 1 = breaks'); print(json.dumps(tab),'mismatches',bad)
    say('two readings')
    G=world([('guard','Ana',{}),('guard','Bo',{}),('gate','north',{}),('gate','south',{}),('watch','w1',dict(t=1,by='Ana',of='north')),('watch','w2',dict(t=1,by='Bo',of='south'))])
    for s in ("A guard must watch every gate.","Every gate must be watched by a guard.","There is a guard X such that X must watch every gate."): print(s,'\n   ',run(s),'\n    Ana north, Bo south:',run(s,G))
    say('one sentence shape, three subjects')
    R=world([('server','server',{}),('request','r1',dict(t=0)),('request','r2',dict(t=5)),('answer','a1',dict(t=3,by='server',of='r1'))])
    C=world([('officer','Ana',{}),('officer','Bo',{}),('expense','tent',dict(t=0)),('expense','banner',dict(t=1)),('approval','p1',dict(t=2,by='Ana',of='tent')),('approval','p2',dict(t=2,by='Bo',of='tent')),('approval','p3',dict(t=3,by='Ana',of='banner'))])
    for s,W in ((PAY,story()),("Every request must be answered by the server.",R),("Every expense must be approved by at least 2 officers.",C)): print(run(s,W),'|',s)
    say('false alarm: rule passes to an heir in scene 7, but "has" is timeless')
    T=world([('town','Saltmere',{}),('ruler','queen',{}),('ruler','heir',{})],owned=[('Saltmere','queen'),('Saltmere','heir')])
    print(run("Every town has exactly 1 ruler."),'|',run("Every town has exactly 1 ruler.",T))
    say('missed hole: Vale tells Mira in scene 8; Tomas, who was not there, uses it in scene 9')
    K=story(); K['mention'][0].update(t=9,by='Tomas'); print(run(KNOW,K))
    say('change with a recorded cause')
    H=world([('chapter','ch2',{}),('change','bridge gone',dict(t=4)),('change','mill rebuilt',dict(t=9)),('explanation','x1',dict(t=4,by='ch2',of='bridge gone'))])
    s="Every change must be explained by a chapter."; print(run(s),'|',run(s,H))
    X=world([('chapter','ch2',{}),('change','bridge gone',dict(t=4)),('explanation','x1',dict(t=9,by='ch2',of='bridge gone'))])
    print('explained by something recorded five scenes later:',run(s,X))
    say('passes for nothing: a story with no secrets'); print(run(PAY,world([])))
    say('letter of the rule: dead Oren writes a letter instead of visiting'); D=story(); D['visit']=D['visit'][:1]; print(run(DEAD,D))
    say('refused or accepted?')
    for s in ["Oren must not visit any town within 12 scenes after the death.","No character may visit any town after the death.",
      "When a character dies, the character must not visit any town after the death.","When a character dies, the character must not visit any town.",
      "No character may mention any secret before the revelation.","Every town must be ruled by a ruler because the queen dies.","Mira knows the secret.",
      "Every character must know the secret.","Secrets are revealed.","Secrets must be revealed by a character.","The character must reveal every secret.",
      "Every secret should be revealed by a character.","Every secret must be revealed soon.","Every town must be visited by a character in scene 7.",
      "When a character dies, it must not visit any town within 12 scenes after the death.","Every character must visit every secret.",
      "Every request must be answered by the server quickly.","No secret may be revealed by a character.","A character must reveal every secret.",
      "Every town had exactly 1 ruler."]: print(s,'\n   ',run(s))
    # ---- solver
    class W2(check.World):
        def __init__(s,sizes,tag):
            super().__init__(sizes,tag)
            for so in('character',):
                for o in s.obj.get(so,[]): s.wf['env'].append(o['p'])
    check.World=W2
    check.ROLE.update(secret={},revelation={'by':'character','of':'secret'})
    say('software: N retries in 10 s, G s apart. 1 = one failure is a trap')
    out={}
    for n in range(1,5):
        a="When a request fails, the sender of the request must retry the request within 10 s after the failure, exactly %d time%s in that period."%(n,'' if n==1 else 's')
        for g in range(1,11):
            r=check.analyse([a,"Every 2 retries of the same request must be at least %d s apart."%g],dict(client=1,request=1,failure=1,retry=5))
            out.setdefault(n,[]).append({'sat':1,'unsat':0}[r['trap']]); assert r['plain']=='sat'
            if (n,g)==(3,6): print(r)
            assert out[n][-1]==int((n-1)*g>10),(n,g)
    print(json.dumps(out),'plain consistency passes in all 40')
    say('the same search on two story rules')
    a="Every secret must be revealed by a character within 3 scenes after the secret."; b="No character may reveal any secret within 5 scenes after the secret."
    print(run(a),'\n',run(b)); print(check.analyse([a,b],dict(character=2,secret=1,revelation=2)))
    b2=b.replace('5','2'); print('with 2 scenes:',check.analyse([a,b2],dict(character=2,secret=1,revelation=2)))
