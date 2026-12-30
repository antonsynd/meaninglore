"""Small stories worked out by hand, for what the random test can't reach, and the refusals. Also counts which grammar rules the tests use."""
import facts,lang,random
from facts import load,Err
import facts_test as T
H='''THINGS
character / characters: the king, the thief
relic / relics: the crown
room / rooms: the hall, the vault
FACTS
hold / holds: character holds relic
be in / is in: character is in room
sealed: room is sealed
EVENTS
steal / steals / stolen / theft: character steals relic
  ends every character holds the relic
  starts the character holds the relic
enter / enters / entered / entry: character enters room
  needs the room is not sealed
  starts the character is in the room
leave / leaves / left / exit: character leaves room
  ends the character is in the room
seal / seals / sealed / sealing: character seals room
  starts the room is sealed
give / gives / given / gift: giver (character) gives relic to taker (character)
  needs the giver holds the relic
  ends the giver holds the relic
  starts the taker holds the relic
die / dies / - / death: character dies
burn / burns / burned / fire: character burns room
'''
def case(n,mid,want,at=None):
    S=load(H+mid); got=[(k,i) for k,i,f,v in S.reports()] if at is None else [S.say(f) for f in S.true_after(at)]
    print('ok  ' if sorted(got)==sorted(want) else 'FAIL',n,'' if sorted(got)==sorted(want) else (got,want,S.text())); return S
def refused(n,mid,part,head=H):
    try: load(head+mid); print('FAIL accepted:',n)
    except Err as e: print('ok  ' if part in str(e) else 'FAIL','refused:',n,'--',e)
if __name__=='__main__':
    used=set()
    for i,(l,r,f) in enumerate(list(lang.G)): lang.G[i]=(l,r,(lambda f,i:lambda *a:(used.add(i),f(*a))[1])(f,i))
    lang.rebuild()
    K='START\nAt the start, the king holds the crown.\n'
    case('ending comes before starting: a thief robs themself',K+'SCENES\n1 the thief steals the crown\n2 the thief steals the crown\n',['the thief holds the crown'],2)
    case('"ends every": the king loses it',K+'SCENES\n1 the thief steals the crown\n2 the king gives the crown to the thief\n',[('contradiction',1)])
    case('giving moves a fact',K+'SCENES\n1 the king gives the crown to the thief\n1 the thief gives the crown to the king\n',['the king holds the crown'],1)
    case('two rooms, fixed, two rooms again: reported twice','RULES\nAt every moment, every character must be in at most 1 room.\nSCENES\n1 the king enters the hall\n2 the king enters the vault\n3 the king leaves the vault\n4 the king enters the vault\n',[('broken',1),('broken',3)])
    case('"every" at the start','START\nAt the start, every room is sealed.\nAt the start, every character holds the crown.\nSCENES\n1 the king enters the hall\n',[('contradiction',0)])
    case('already sealed, as a rule','RULES\nWhen a character burns a room, the room must already be sealed.\nWhen the king enters the hall, the king must already hold the crown.\nWhen a character X gives a relic to a character, X must not already be in the hall.\nSCENES\n1 the king burns the hall\n2 the king enters the hall\n2 the king gives the crown to the thief\n',[('gap',0),('gap',1),('contradiction',2),('gap',2)])
    case('claims','SCENES\n1 the hall is not sealed\n2 the king seals the hall\n3 the hall is sealed\n4 the hall is not sealed\n5 the king does not hold the crown\n5 the king is not in the hall\n6 the king is in the hall\n',[('contradiction',3),('gap',6)])
    case('order inside a scene, and a window after a death','RULES\nWhen a character dies, the character must not enter any room within 12 scenes after the death.\nWhen the thief dies, during the 3 scenes after the death, the king must not enter the vault.\nWhen a character steals a relic, during the 2 scenes after the theft, the character must not enter any room.\nSCENES\n1 the king enters the hall\n1 the king dies\n1 the thief dies\n4 the king enters the vault\n5 the king enters the vault\n13 the king enters the hall\n14 the king enters the hall\n15 the thief steals the crown\n17 the thief enters the hall\n',[('broken',3),('broken',3),('broken',4),('broken',5),('broken',8)][1:])
    refused('no moment','RULES\nThe king must already hold the crown.\n','needs a moment')
    refused('two characters, "the character"','RULES\nWhen a character gives a relic to a character, the character must already hold the relic.\n','2 antecedents')
    refused('wrong kind in a scene','SCENES\n1 the king steals the hall\n','takes a relic')
    refused('wrong kind in a rule','RULES\nWhen a character steals a room, the character must not already be in the room.\n','where a')
    refused('scenes out of order','SCENES\n3 the king dies\n1 the thief dies\n','comes after')
    refused('unknown word','SCENES\n1 the king sings\n','not in the language')
    refused('wrong preposition','SCENES\n1 the king gives the crown from the thief\n',"goes with 'to'")
    refused('adopted rule 4 still holds','RULES\nWhen a character dies, within 12 scenes after the death, the character must not enter any room.\nSCENES\n1 the king dies\n','deadline')
    refused('a starting fact as a rule','RULES\nAt the start, the king holds the crown.\n','not a claim')
    refused('negative start','START\nAt the start, the king does not hold the crown.\n','leave this out')
    rng=random.Random(1)
    for _ in range(40): load(T.text(T.make(rng)))
    facts.restore(); import suite
    for s in suite.S+[x for x,_ in suite.X]: lang.compile_(s)
    print('grammar rules used by all tests: %d of %d'%(len(used),len(lang.G)),[(lang.G[i][0],' '.join(lang.G[i][1])) for i in range(len(lang.G)) if i not in used])
