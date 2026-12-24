"""Checks behind the draft's sort-hierarchy proposal. Not part of the prototype's parser."""
import z3, itertools
from lang import compile_, pretty
print('--- does the parser check what a verb applies to?')
for s in ["The server must answer every deploy within 200 ms after the deploy.","Every dog must be an animal."]:
    try: print(s,'=>',pretty(compile_(s)))
    except Exception as e: print(s,'=> REFUSED',e)
print('--- one domain, sorts as predicates')
U=z3.DeclareSort('Thing');P={n:z3.Function(n,U,z3.BoolSort()) for n in('dog','cat','animal','worker','service_dog')};x=z3.Const('x',U)
sub=lambda a,b:z3.ForAll(x,z3.Implies(P[a](x),P[b](x)));dis=lambda a,b:z3.ForAll(x,z3.Not(z3.And(P[a](x),P[b](x))));some=lambda *a:z3.Exists(x,z3.And([P[k](x) for k in a]))
def chk(*f): s=z3.Solver();s.add(*f);return str(s.check())
D=[sub('dog','animal'),sub('cat','animal')]
print('a dog that is a cat, nothing declared about overlap:',chk(*D,some('dog','cat')))
print('the same after "No dog is a cat":',chk(*D,dis('dog','cat'),some('dog','cat')))
SD=[sub('service_dog','dog'),sub('service_dog','worker')]
print('two parents:',chk(*D,*SD,some('service_dog')))
print('two parents, then "No dog is a worker":',chk(*D,*SD,dis('dog','worker'),some('service_dog')),'| without asking for one to exist:',chk(*D,*SD,dis('dog','worker')))
print('claim "Every dog is an animal" follows from its own declaration:',chk(*D,z3.Not(sub('dog','animal')))=='unsat')
print('--- "it": fits / cannot fit / might fit')
par={'dog':{'animal'},'cat':{'animal'},'service_dog':{'dog','worker'},'animal':set(),'worker':set()}
def up(s): return {s}.union(*[up(p) for p in par[s]]) if par[s] else {s}
def fit(s,want,disj):
    if want in up(s): return 'fits'
    return 'cannot' if any((a,b) in disj or (b,a) in disj for a in up(s) for b in up(want)) else 'might'
for disj in (set(),{('dog','cat')}):
    print('disjoint:',disj or 'none declared')
    for ants,want in ((('dog','cat'),'animal'),(('dog','cat'),'cat'),(('animal','cat'),'cat'),(('service_dog','cat'),'worker')):
        print('  earlier things',ants,'verb takes',want,'->',{a:fit(a,want,disj) for a in ants})
